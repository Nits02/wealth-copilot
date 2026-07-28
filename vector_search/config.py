"""
Configuration for Mosaic AI Vector Search — mutual fund prospectus index (Step 2).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum


class SyncMode(str, Enum):
    """Delta Sync pipeline mode for the prospectus index."""

    TRIGGERED = "TRIGGERED"
    CONTINUOUS = "CONTINUOUS"


@dataclass(frozen=True)
class VectorSearchConfig:
    """Unity Catalog + Vector Search resource names."""

    catalog: str = "workspace"
    schema: str = "wealth_copilot_poc"

    # Mosaic AI Vector Search endpoint (compute for ANN queries)
    endpoint_name: str = "wealth-copilot-vs-endpoint"
    endpoint_type: str = "STANDARD"  # or STORAGE_OPTIMIZED

    # Delta Sync index (WealthCopilot_Spec.md)
    index_name: str = "prospectus_vector_index"

    # Silver source — chunked mutual fund prospectuses
    silver_source_table: str = "silver_prospectus_chunks"
    primary_key: str = "chunk_id"
    embedding_source_column: str = "chunk_text"

    # Databricks-managed embedding model (Foundation Model API / serving endpoint)
    embedding_model_endpoint: str = "databricks-gte-large-en"

    # Metadata columns synced alongside embeddings for filtered retrieval
    columns_to_sync: tuple[str, ...] = (
        "chunk_id",
        "document_id",
        "fund_symbol",
        "fund_name",
        "share_class",
        "chunk_text",
        "ingested_at",
    )

    sync_mode: SyncMode = SyncMode.TRIGGERED

    # SQL warehouse ID — required to enable Delta CDF on source table via SDK
    sql_warehouse_id: str | None = None

    @property
    def source_table_fqn(self) -> str:
        return f"{self.catalog}.{self.schema}.{self.silver_source_table}"

    @property
    def index_fqn(self) -> str:
        return f"{self.catalog}.{self.schema}.{self.index_name}"

    @classmethod
    def from_env(cls) -> VectorSearchConfig:
        mode = os.getenv("VECTOR_SEARCH_SYNC_MODE", "TRIGGERED").upper()
        return cls(
            catalog=os.getenv("UNITY_CATALOG_NAME", "workspace"),
            schema=os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc"),
            endpoint_name=os.getenv("VECTOR_SEARCH_ENDPOINT", "wealth-copilot-vs-endpoint"),
            embedding_model_endpoint=os.getenv(
                "VECTOR_SEARCH_EMBEDDING_MODEL",
                "databricks-gte-large-en",
            ),
            sql_warehouse_id=os.getenv("DATABRICKS_WAREHOUSE_ID"),
            sync_mode=SyncMode(mode) if mode in ("TRIGGERED", "CONTINUOUS") else SyncMode.TRIGGERED,
        )
