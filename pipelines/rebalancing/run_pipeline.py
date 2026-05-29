#!/usr/bin/env python3
"""
CLI entrypoint — Edward Jones portfolio drift medallion pipeline (Step 1).

Prerequisites
-------------
* Databricks cluster, serverless notebook, or ``databricks connect``
* Unity Catalog schema ``wealth_copilot_poc`` (or run infrastructure provisioner first)
* PySpark on classpath (``uv sync --extra cluster`` for local testing)

Run on Databricks
-----------------
    %pip install databricks-sdk  # if needed
    %run /Workspace/Repos/.../pipelines/rebalancing/notebooks/run_portfolio_drift_pipeline

Run locally via Databricks Connect / Spark
------------------------------------------
    export DATABRICKS_HOST=https://YOUR_WORKSPACE.cloud.databricks.com
    uv sync --extra cluster
    uv run python -m pipelines.rebalancing.run_pipeline --catalog main --schema wealth_copilot_poc
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

# Allow ``python -m pipelines.rebalancing.run_pipeline`` from repo root.
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from pipelines.rebalancing.config import PipelineConfig
from pipelines.rebalancing.medallion_pipeline import PortfolioDriftMedallionPipeline
from pipelines.rebalancing.unity_catalog import (
    ensure_catalog_accessible,
    ensure_schema,
    get_workspace_client,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass


def get_spark_session():
    """Obtain SparkSession (Databricks runtime provides one automatically)."""
    from pyspark.sql import SparkSession

    return SparkSession.builder.appName("ej-portfolio-drift-medallion").getOrCreate()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Edward Jones 65/35 portfolio drift — Bronze/Silver/Gold pipeline",
    )
    parser.add_argument("--catalog", default=os.getenv("UNITY_CATALOG_NAME", "main"))
    parser.add_argument("--schema", default=os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc"))
    parser.add_argument("--num-clients", type=int, default=int(os.getenv("EJ_NUM_CLIENTS", "25")))
    parser.add_argument(
        "--drift-pp",
        type=float,
        default=float(os.getenv("EJ_SIMULATED_DRIFT_PP", "5.0")),
        help="Simulated equity allocation drift in percentage points (default 5.0)",
    )
    parser.add_argument(
        "--skip-uc-setup",
        action="store_true",
        help="Skip Databricks SDK schema verification/creation",
    )
    parser.add_argument("--dry-run", action="store_true", help="Validate config only; do not write tables")
    return parser.parse_args()


def main() -> int:
    _load_dotenv()
    args = parse_args()

    config = PipelineConfig(
        catalog=args.catalog,
        schema=args.schema,
        num_clients=args.num_clients,
        simulated_equity_drift_pp=args.drift_pp,
    )

    logger.info(
        "Target UC namespace: %s | model %s (%.0f/%.0f) | drift +%.1f pp",
        config.qualified_schema,
        config.model_portfolio_id,
        config.target_equity_pct,
        config.target_fixed_income_pct,
        config.simulated_equity_drift_pp,
    )

    if not args.skip_uc_setup:
        workspace = get_workspace_client()
        ensure_catalog_accessible(workspace, config)
        ensure_schema(workspace, config)

    if args.dry_run:
        logger.info("Dry-run complete — no Spark writes performed.")
        return 0

    spark = get_spark_session()
    pipeline = PortfolioDriftMedallionPipeline(spark, config)
    written = pipeline.run()

    logger.info("Medallion pipeline finished. Tables written:")
    for layer, fqtn in written.items():
        logger.info("  %s", fqtn)

    # Sample drift alerts for operator visibility
    drift_table = config.table("portfolio_drift_status")
    spark.table(drift_table).filter("is_alert = true").show(5, truncate=False)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
