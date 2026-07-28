#!/usr/bin/env python3
"""
CLI — Step 2: provision Vector Search endpoint + prospectus_vector_index.

Usage::

    # After Silver chunking pipeline
    export DATABRICKS_HOST=https://YOUR_WORKSPACE.cloud.databricks.com
    export DATABRICKS_WAREHOUSE_ID=<warehouse-id>
    uv run python -m vector_search.run_provision

    uv run python -m vector_search.run_provision --sync-mode CONTINUOUS --dry-run
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Provision Mosaic AI Vector Search for mutual fund prospectus chunks",
    )
    parser.add_argument("--catalog", default=os.getenv("UNITY_CATALOG_NAME", "workspace"))
    parser.add_argument("--schema", default=os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc"))
    parser.add_argument(
        "--endpoint-name",
        default=os.getenv("VECTOR_SEARCH_ENDPOINT", "wealth-copilot-vs-endpoint"),
    )
    parser.add_argument(
        "--embedding-model",
        default=os.getenv("VECTOR_SEARCH_EMBEDDING_MODEL", "databricks-gte-large-en"),
    )
    parser.add_argument(
        "--sync-mode",
        choices=["TRIGGERED", "CONTINUOUS"],
        default=os.getenv("VECTOR_SEARCH_SYNC_MODE", "TRIGGERED"),
    )
    parser.add_argument("--skip-cdf", action="store_true", help="Skip ALTER TABLE CDF enable")
    parser.add_argument("--skip-sync", action="store_true", help="Skip initial sync_index call")
    parser.add_argument("--wait-online", action="store_true", help="Poll until index is ONLINE")
    parser.add_argument("--query", default=None, help="Optional smoke-test query text")
    parser.add_argument("--dry-run", action="store_true", help="Print config only")
    return parser.parse_args()


def main() -> int:
    _load_dotenv()
    args = parse_args()

    from databricks.sdk import WorkspaceClient

    from vector_search.config import SyncMode, VectorSearchConfig
    from vector_search.prospectus_vector_search import ProspectusVectorSearchProvisioner

    config = VectorSearchConfig(
        catalog=args.catalog,
        schema=args.schema,
        endpoint_name=args.endpoint_name,
        embedding_model_endpoint=args.embedding_model,
        sync_mode=SyncMode(args.sync_mode),
        sql_warehouse_id=os.getenv("DATABRICKS_WAREHOUSE_ID"),
    )

    logger.info("Vector Search config: %s", json.dumps({
        "endpoint": config.endpoint_name,
        "index": config.index_fqn,
        "source": config.source_table_fqn,
        "embedding_model": config.embedding_model_endpoint,
        "sync_mode": config.sync_mode.value,
    }, indent=2))

    if args.dry_run:
        return 0

    workspace = WorkspaceClient()
    provisioner = ProspectusVectorSearchProvisioner(workspace, config)
    result = provisioner.provision(
        skip_cdf=args.skip_cdf,
        skip_sync=args.skip_sync,
    )

    logger.info("Provision result: %s", result)

    if args.wait_online:
        provisioner.wait_for_index_online()

    if args.query:
        hits = provisioner.sample_query(args.query)
        logger.info("Query results: %s", json.dumps(hits, indent=2, default=str))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
