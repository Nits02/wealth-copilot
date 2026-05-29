"""
Unity Catalog helpers using the Databricks SDK.

Ensures the POC schema exists and optionally applies table DDL before Spark writes.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import BadRequest, ResourceAlreadyExists, ResourceConflict

if TYPE_CHECKING:
    from pipelines.rebalancing.config import PipelineConfig

logger = logging.getLogger(__name__)


def get_workspace_client(
    *,
    host: str | None = None,
    token: str | None = None,
) -> WorkspaceClient:
    """
    Build WorkspaceClient from explicit credentials or CLI auth chain.

    Set DATABRICKS_HOST + DATABRICKS_TOKEN locally, or run::
        databricks auth login --host https://YOUR_WORKSPACE.cloud.databricks.com
    """
    if host and token:
        return WorkspaceClient(host=host, token=token)
    return WorkspaceClient()


def ensure_schema(workspace: WorkspaceClient, config: PipelineConfig) -> None:
    """Create ``wealth_copilot_poc`` schema if missing (requires CREATE_SCHEMA on catalog)."""
    try:
        workspace.schemas.create(
            name=config.schema,
            catalog_name=config.catalog,
            comment=(
                f"{config.firm_name} Intelligent Wealth Co-Pilot POC — "
                "medallion tables for portfolio rebalancing."
            ),
        )
        logger.info("Created schema %s", config.qualified_schema)
    except (ResourceAlreadyExists, ResourceConflict, BadRequest):
        logger.info("Schema %s already exists", config.qualified_schema)


def ensure_catalog_accessible(workspace: WorkspaceClient, config: PipelineConfig) -> None:
    """Verify catalog exists and caller can read metadata."""
    workspace.catalogs.get(config.catalog)
    logger.info("Unity Catalog `%s` is accessible", config.catalog)
