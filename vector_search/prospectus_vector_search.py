"""
Step 2 — Mosaic AI Vector Search for mutual fund prospectus embeddings.

Uses the Databricks SDK (``WorkspaceClient``) to:
  1. Enable Change Data Feed on the Silver Delta source table (required for Delta Sync).
  2. Create a Vector Search **endpoint** (if missing).
  3. Create a **Delta Sync** index with **managed embeddings** from ``chunk_text``.
  4. Trigger an initial **sync** when using ``TRIGGERED`` pipeline mode.

Silver source table: ``{catalog}.{schema}.silver_prospectus_chunks``

Authentication
--------------
* ``databricks auth login --host https://YOUR_WORKSPACE.cloud.databricks.com``
* Or ``DATABRICKS_HOST`` + ``DATABRICKS_TOKEN`` in environment / ``.env``
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.vectorsearch import (
    DeltaSyncVectorIndexSpecRequest,
    EmbeddingSourceColumn,
    EndpointType,
    PipelineType,
    VectorIndexType,
)

from vector_search.config import SyncMode, VectorSearchConfig

logger = logging.getLogger(__name__)


@dataclass
class ProvisionResult:
    """Handles returned from :meth:`ProspectusVectorSearchProvisioner.provision`."""

    endpoint_name: str
    index_fqn: str
    source_table_fqn: str
    endpoint_created: bool
    index_created: bool
    sync_triggered: bool
    cdf_enabled: bool


class ProspectusVectorSearchProvisioner:
    """
    Provisions Mosaic AI Vector Search infrastructure for the Knowledge Agent.

    Example::

        from databricks.sdk import WorkspaceClient
        from vector_search.config import VectorSearchConfig
        from vector_search.prospectus_vector_search import ProspectusVectorSearchProvisioner

        cfg = VectorSearchConfig.from_env()
        provisioner = ProspectusVectorSearchProvisioner(WorkspaceClient(), cfg)
        result = provisioner.provision()
    """

    def __init__(self, workspace: WorkspaceClient, config: VectorSearchConfig) -> None:
        self.workspace = workspace
        self.config = config

    # -------------------------------------------------------------------------
    # Public orchestration
    # -------------------------------------------------------------------------

    def provision(
        self,
        *,
        skip_cdf: bool = False,
        skip_sync: bool = False,
        wait_for_endpoint: bool = True,
    ) -> ProvisionResult:
        """
        Full Step 2 provisioning sequence.

        Run **after** the Silver prospectus chunking pipeline has populated
        ``silver_prospectus_chunks``.
        """
        cfg = self.config
        endpoint_created = False
        index_created = False
        cdf_enabled = False

        if not skip_cdf:
            cdf_enabled = self.enable_silver_change_data_feed()

        endpoint_created = self.ensure_vector_search_endpoint(wait=wait_for_endpoint)
        index_created = self.ensure_prospectus_index()

        sync_triggered = False
        if not skip_sync and cfg.sync_mode == SyncMode.TRIGGERED:
            sync_triggered = self.trigger_index_sync()

        return ProvisionResult(
            endpoint_name=cfg.endpoint_name,
            index_fqn=cfg.index_fqn,
            source_table_fqn=cfg.source_table_fqn,
            endpoint_created=endpoint_created,
            index_created=index_created,
            sync_triggered=sync_triggered,
            cdf_enabled=cdf_enabled,
        )

    # -------------------------------------------------------------------------
    # Silver table prerequisites
    # -------------------------------------------------------------------------

    def enable_silver_change_data_feed(self) -> bool:
        """
        Enable Delta Change Data Feed on the Silver source table.

        Required for Delta Sync indexes to detect row-level changes.
        """
        table = self.config.source_table_fqn
        sql = f"ALTER TABLE {table} SET TBLPROPERTIES (delta.enableChangeDataFeed = true)"

        warehouse_id = self.config.sql_warehouse_id
        if not warehouse_id:
            logger.warning(
                "DATABRICKS_WAREHOUSE_ID not set — skipping CDF enable via SQL. "
                "Run manually: %s",
                sql,
            )
            return False

        logger.info("Enabling Change Data Feed on %s", table)
        response = self.workspace.statement_execution.execute_statement(
            warehouse_id=warehouse_id,
            statement=sql,
            wait_timeout="50s",
        )
        status = getattr(response.status, "state", None) or str(response.status)
        logger.info("CDF statement status: %s", status)
        return True

    def verify_silver_table_exists(self) -> None:
        """Raise if the Silver prospectus table is missing."""
        try:
            # UC tables API — confirms governance + existence
            self.workspace.tables.get(full_name=self.config.source_table_fqn)
            logger.info("Silver source table exists: %s", self.config.source_table_fqn)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                f"Silver table {self.config.source_table_fqn} not found. "
                "Run pipelines/silver/chunk_prospectus_documents.py first."
            ) from exc

    # -------------------------------------------------------------------------
    # Vector Search endpoint
    # -------------------------------------------------------------------------

    def ensure_vector_search_endpoint(self, *, wait: bool = True) -> bool:
        """
        Create Mosaic AI Vector Search endpoint if it does not exist.

        Returns True when a new endpoint was created.
        """
        name = self.config.endpoint_name
        endpoint_type = EndpointType[self.config.endpoint_type]

        try:
            existing = self.workspace.vector_search_endpoints.get_endpoint(name)
            logger.info(
                "Vector Search endpoint already exists: %s (type=%s)",
                name,
                existing.endpoint_type,
            )
            return False
        except Exception:  # noqa: BLE001 — not found → create
            pass

        logger.info("Creating Vector Search endpoint: %s (%s)", name, endpoint_type.value)
        if wait:
            self.workspace.vector_search_endpoints.create_endpoint_and_wait(
                name=name,
                endpoint_type=endpoint_type,
            )
        else:
            self.workspace.vector_search_endpoints.create_endpoint(
                name=name,
                endpoint_type=endpoint_type,
            )
        logger.info("Vector Search endpoint ready: %s", name)
        return True

    # -------------------------------------------------------------------------
    # Delta Sync index (managed embeddings)
    # -------------------------------------------------------------------------

    def ensure_prospectus_index(self) -> bool:
        """
        Create ``prospectus_vector_index`` Delta Sync index with managed embeddings.

        Databricks computes embeddings from ``chunk_text`` using the configured
        embedding model endpoint and keeps the index aligned with Silver data.
        """
        cfg = self.config

        try:
            self.workspace.vector_search_indexes.get_index(cfg.index_fqn)
            logger.info("Vector index already exists: %s", cfg.index_fqn)
            return False
        except Exception:  # noqa: BLE001
            pass

        self.verify_silver_table_exists()

        pipeline_type = (
            PipelineType.CONTINUOUS
            if cfg.sync_mode == SyncMode.CONTINUOUS
            else PipelineType.TRIGGERED
        )

        delta_spec = DeltaSyncVectorIndexSpecRequest(
            source_table=cfg.source_table_fqn,
            pipeline_type=pipeline_type,
            embedding_source_columns=[
                self._build_embedding_source_column(),
            ],
            columns_to_sync=list(cfg.columns_to_sync),
        )

        logger.info(
            "Creating Delta Sync index %s → source %s (embed=%s)",
            cfg.index_fqn,
            cfg.source_table_fqn,
            cfg.embedding_model_endpoint,
        )

        index = self.workspace.vector_search_indexes.create_index(
            name=cfg.index_fqn,
            endpoint_name=cfg.endpoint_name,
            primary_key=cfg.primary_key,
            index_type=VectorIndexType.DELTA_SYNC,
            delta_sync_index_spec=delta_spec,
        )

        logger.info(
            "Vector index created: %s (status=%s)",
            cfg.index_fqn,
            getattr(index.status, "detailed_state", index.status),
        )
        return True

    def _build_embedding_source_column(self) -> EmbeddingSourceColumn:
        """Build an EmbeddingSourceColumn compatible with the installed SDK version."""
        cfg = self.config
        field_names = getattr(EmbeddingSourceColumn, "__dataclass_fields__", {})

        kwargs = {"name": cfg.embedding_source_column}
        if "embedding_model_endpoint_name" in field_names:
            kwargs["embedding_model_endpoint_name"] = cfg.embedding_model_endpoint
        elif "embedding_model_endpoint" in field_names:
            kwargs["embedding_model_endpoint"] = cfg.embedding_model_endpoint
        else:
            kwargs["model_endpoint_name_for_query"] = cfg.embedding_model_endpoint

        return EmbeddingSourceColumn(**kwargs)

    # -------------------------------------------------------------------------
    # Sync & query helpers
    # -------------------------------------------------------------------------

    def trigger_index_sync(self) -> bool:
        """Trigger manual sync for TRIGGERED pipeline mode after Silver updates."""
        cfg = self.config
        logger.info("Triggering index sync for %s", cfg.index_fqn)
        try:
            self.workspace.vector_search_indexes.sync_index(cfg.index_fqn)
            logger.info("Sync started for %s", cfg.index_fqn)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("Index sync failed (%s)", exc)
            return False

    def wait_for_index_online(
        self,
        *,
        timeout_seconds: int = 1800,
        poll_interval_seconds: int = 30,
    ) -> dict[str, Any]:
        """Poll index status until ONLINE or timeout (useful after first sync)."""
        cfg = self.config
        deadline = time.time() + timeout_seconds
        last_status: dict[str, Any] = {}

        while time.time() < deadline:
            index = self.workspace.vector_search_indexes.get_index(cfg.index_fqn)
            status = index.status
            detailed = getattr(status, "detailed_state", None) or str(status)
            ready = getattr(status, "ready", False)
            last_status = {"detailed_state": detailed, "message": getattr(status, "message", None)}
            logger.info("Index %s status: %s (ready=%s)", cfg.index_fqn, detailed, ready)

            if ready or (detailed and "ONLINE" in str(detailed).upper()):
                return last_status

            time.sleep(poll_interval_seconds)

        raise TimeoutError(
            f"Index {cfg.index_fqn} not ONLINE after {timeout_seconds}s: {last_status}"
        )

    def sample_query(self, query_text: str, *, num_results: int = 3) -> dict[str, Any]:
        """
        Run a similarity search against the prospectus index (smoke test).

        Requires the index to be ONLINE and the embedding model endpoint available.
        """
        cfg = self.config
        response = self.workspace.vector_search_indexes.query_index(
            index_name=cfg.index_fqn,
            query_text=query_text,
            columns=list(cfg.columns_to_sync),
            num_results=num_results,
        )
        return response.as_dict() if hasattr(response, "as_dict") else dict(response)
