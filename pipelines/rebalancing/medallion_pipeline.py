"""
PySpark medallion pipeline — Edward Jones dummy portfolios + per-client allocation drift.

Layers
------
Bronze  : Raw CRM JSON, position feeds, market shock events (as-ingested).
Silver  : Typed holdings and pre/post allocation snapshots.
Gold    : Portfolio summary, client_risk_profiles, portfolio_drift_status.

Designed to run on Databricks (``SparkSession.builder.getOrCreate()``).
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from pipelines.rebalancing.config import PipelineConfig

logger = logging.getLogger(__name__)

# Asset class constants for 65/35 Edward Jones model portfolio
ASSET_EQUITY = "EQUITY"
ASSET_FIXED_INCOME = "FIXED_INCOME"
EJ_EQUITY_TICKER = "EJ-IDX-EQ"
EJ_FI_TICKER = "EJ-IDX-FI"


class PortfolioDriftMedallionPipeline:
    """
    Orchestrates Bronze → Silver → Gold for simulated Edward Jones drift.

    Example (Databricks notebook or job)::

        from pipelines.rebalancing.config import PipelineConfig
        from pipelines.rebalancing.medallion_pipeline import PortfolioDriftMedallionPipeline

        cfg = PipelineConfig(catalog="workspace", schema="wealth_copilot_poc")
        pipeline = PortfolioDriftMedallionPipeline(spark, cfg)
        pipeline.run()
    """

    def __init__(self, spark: SparkSession, config: PipelineConfig) -> None:
        self.spark = spark
        self.config = config
        self._run_ts = datetime.now(timezone.utc)

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    def run(self) -> dict[str, str]:
        """Execute full medallion load; returns qualified table names written."""
        self._set_uc_namespace()
        written: dict[str, str] = {}

        bronze = self.build_bronze()
        for name, df in bronze.items():
            path = self.config.table(name)
            self._write_delta(df, path, self.config.bronze_write_mode)
            written[name] = path
            logger.info("Bronze → %s (%s rows)", path, df.count())

        silver = self.build_silver(bronze)
        for name, df in silver.items():
            path = self.config.table(name)
            self._write_delta(df, path, self.config.silver_write_mode)
            written[name] = path
            logger.info("Silver → %s (%s rows)", path, df.count())

        gold = self.build_gold(silver)
        for name, df in gold.items():
            path = self.config.table(name)
            self._write_delta(df, path, self.config.gold_write_mode)
            written[name] = path
            logger.info("Gold → %s (%s rows)", path, df.count())

        return written

    # -------------------------------------------------------------------------
    # Bronze — raw feeds (JSON-style payloads preserved)
    # -------------------------------------------------------------------------

    def build_bronze(self) -> dict[str, DataFrame]:
        """Simulate upstream CRM, custodian positions, and market shock announcements."""
        clients_df = self._bronze_crm_feed()
        positions_df = self._bronze_position_feed()
        market_df = self._bronze_market_shock_feed()
        return {
            "bronze_ej_crm_feed": clients_df,
            "bronze_ej_position_feed": positions_df,
            "bronze_ej_market_shock_feed": market_df,
        }

    def _bronze_crm_feed(self) -> DataFrame:
        """Edward Jones–style client master records (raw JSON envelope)."""
        n = self.config.num_clients
        rows = []
        for i in range(1, n + 1):
            client_id = f"EJ-{i:05d}"
            payload = {
                "client_id": client_id,
                "firm": self.config.firm_name,
                "advisor_id": f"FA-{1000 + (i % 50)}",
                "household": f"HH-{i:04d}",
                "risk_tolerance": ["Conservative", "Moderate", "Aggressive"][i % 3],
                "model_portfolio_id": self.config.model_portfolio_id,
                "target_allocation": {
                    "equity_pct": self.config.target_equity_pct,
                    "fixed_income_pct": self.config.target_fixed_income_pct,
                },
            }
            rows.append((client_id, payload))

        # Store nested payload as JSON string for realistic bronze “semi-structured” feed
        base = self.spark.createDataFrame(
            [(cid, str(pl), self._run_ts, "ej_crm_batch") for cid, pl in rows],
            ["client_id", "payload_json", "ingested_at", "source_system"],
        )
        return base.withColumn("ingest_date", F.to_date("ingested_at"))

    def _bronze_position_feed(self) -> DataFrame:
        """
        Custodian position export *before* market drift.

        Each client starts exactly on the 65/35 Edward Jones model mix.
        """
        n = self.config.num_clients
        rows = []
        for i in range(1, n + 1):
            client_id = f"EJ-{i:05d}"
            portfolio_id = f"PF-{client_id}"
            aum = self.config.base_aum_usd * (1.0 + (i % 7) * 0.05)
            eq_value = aum * (self.config.target_equity_pct / 100.0)
            fi_value = aum * (self.config.target_fixed_income_pct / 100.0)
            rows.append(
                (
                    client_id,
                    portfolio_id,
                    EJ_EQUITY_TICKER,
                    ASSET_EQUITY,
                    eq_value,
                    "PRE_DRIFT",
                )
            )
            rows.append(
                (
                    client_id,
                    portfolio_id,
                    EJ_FI_TICKER,
                    ASSET_FIXED_INCOME,
                    fi_value,
                    "PRE_DRIFT",
                )
            )

        return (
            self.spark.createDataFrame(
                rows,
                [
                    "client_id",
                    "portfolio_id",
                    "security_id",
                    "asset_class",
                    "market_value_usd",
                    "snapshot_phase",
                ],
            )
            .withColumn("ingested_at", F.lit(self._run_ts))
            .withColumn("source_system", F.lit("ej_custodian_sftp"))
        )

    def _bronze_market_shock_feed(self) -> DataFrame:
        """
        Simulated macro event causing ~5 percentage-point equity allocation drift.

        Equity sleeve appreciates; fixed income unchanged → 65/35 becomes ~70/30.
        """
        target_eq = self.config.target_equity_pct
        drift_pp = self.config.simulated_equity_drift_pp
        post_eq = target_eq + drift_pp
        post_fi = 100.0 - post_eq

        shock = {
            "event_id": f"SHOCK-{self._run_ts.strftime('%Y%m%d%H%M')}",
            "description": "Equity rally — simulated 5pp allocation drift vs EJ 65/35 model",
            "target_equity_pct": str(target_eq),
            "post_shock_equity_pct": str(post_eq),
            "post_shock_fixed_income_pct": str(post_fi),
            "drift_pp": str(drift_pp),
        }
        return self.spark.createDataFrame(
            [(str(shock), self._run_ts, "ej_market_data_vendor")],
            ["payload_json", "ingested_at", "source_system"],
        )

    # -------------------------------------------------------------------------
    # Silver — cleansed holdings + allocation snapshots
    # -------------------------------------------------------------------------

    def build_silver(self, bronze: dict[str, DataFrame]) -> dict[str, DataFrame]:
        """Normalize bronze feeds into typed holdings and allocation time series."""
        holdings = self._silver_holdings(bronze["bronze_ej_position_feed"])
        snapshots = self._silver_allocation_snapshots(holdings)
        return {
            "silver_ej_holdings": holdings,
            "silver_ej_allocation_snapshots": snapshots,
        }

    def _silver_holdings(self, positions: DataFrame) -> DataFrame:
        """Apply per-client market drift to equity values; recompute post-drift weights.

        Each client receives a deterministic drift factor so that ~12 of 25 clients
        exceed the 5 pp threshold — producing realistic alert/non-alert test cases.
        Total AUM per client is held constant; only the equity/FI split changes.
        """
        cfg = self.config

        # --- Per-client drift variation ---
        # Factor × base drift (5pp) → actual drift per client.
        # Factors > 1.0 produce drifts above threshold; < 1.0 stay below.
        _DRIFT_FACTORS = [
            0.33, 1.40, 0.50, 1.20, 0.80,   # EJ-00001..EJ-00005
            1.60, 0.40, 1.00, 0.60, 1.50,   # EJ-00006..EJ-00010
            0.20, 1.30, 0.70, 1.10, 0.90,   # EJ-00011..EJ-00015
            1.70, 0.35, 0.95, 1.45, 0.55,   # EJ-00016..EJ-00020
            1.25, 0.65, 1.55, 0.45, 1.35,   # EJ-00021..EJ-00025
        ]
        drift_rows = []
        for i in range(1, cfg.num_clients + 1):
            client_id = f"EJ-{i:05d}"
            factor = _DRIFT_FACTORS[(i - 1) % len(_DRIFT_FACTORS)]
            drift_pp = round(cfg.simulated_equity_drift_pp * factor, 2)
            drift_rows.append((client_id, float(drift_pp)))
        drift_df = self.spark.createDataFrame(drift_rows, ["client_id", "client_drift_pp"])

        # PRE_DRIFT rows stay as-is
        pre = positions.filter(F.col("snapshot_phase") == "PRE_DRIFT")

        total_pre = pre.groupBy("client_id", "portfolio_id").agg(
            F.sum("market_value_usd").alias("total_aum")
        )

        pre_labeled = (
            pre.join(total_pre, ["client_id", "portfolio_id"])
            .withColumn(
                "weight_pct",
                F.round(F.col("market_value_usd") / F.col("total_aum") * 100, 4),
            )
            .withColumn("snapshot_phase", F.lit("PRE_DRIFT"))
        )

        # POST_DRIFT: redistribute within constant total AUM using per-client drift.
        # Equity → target + drift;  Fixed income → target − drift.
        post = (
            pre_labeled.join(drift_df, "client_id")
            .withColumn(
                "market_value_usd",
                F.when(
                    F.col("asset_class") == ASSET_EQUITY,
                    F.col("total_aum")
                    * (F.lit(cfg.target_equity_pct) + F.col("client_drift_pp"))
                    / F.lit(100.0),
                ).otherwise(
                    F.col("total_aum")
                    * (F.lit(cfg.target_fixed_income_pct) - F.col("client_drift_pp"))
                    / F.lit(100.0),
                ),
            )
            .withColumn("snapshot_phase", F.lit("POST_DRIFT"))
            .drop("client_drift_pp")
        )

        post_totals = post.groupBy("client_id", "portfolio_id").agg(
            F.sum("market_value_usd").alias("total_aum")
        )
        post_labeled = (
            post.drop("total_aum", "weight_pct")
            .join(post_totals, ["client_id", "portfolio_id"])
            .withColumn(
                "weight_pct",
                F.round(F.col("market_value_usd") / F.col("total_aum") * 100, 4),
            )
        )

        return (
            pre_labeled.select(
                "client_id",
                "portfolio_id",
                "security_id",
                "asset_class",
                "market_value_usd",
                "weight_pct",
                "snapshot_phase",
                "ingested_at",
            )
            .unionByName(
                post_labeled.select(
                    "client_id",
                    "portfolio_id",
                    "security_id",
                    "asset_class",
                    "market_value_usd",
                    "weight_pct",
                    "snapshot_phase",
                    "ingested_at",
                )
            )
            .withColumn("processed_at", F.current_timestamp())
        )

    def _silver_allocation_snapshots(self, holdings: DataFrame) -> DataFrame:
        """Portfolio-level equity / FI weights per client and phase."""
        equity = (
            holdings.filter(F.col("asset_class") == ASSET_EQUITY)
            .groupBy("client_id", "portfolio_id", "snapshot_phase")
            .agg(F.first("weight_pct").alias("equity_pct"))
        )
        fi = (
            holdings.filter(F.col("asset_class") == ASSET_FIXED_INCOME)
            .groupBy("client_id", "portfolio_id", "snapshot_phase")
            .agg(F.first("weight_pct").alias("fixed_income_pct"))
        )
        return (
            equity.join(fi, ["client_id", "portfolio_id", "snapshot_phase"])
            .withColumn("model_portfolio_id", F.lit(self.config.model_portfolio_id))
            .withColumn("target_equity_pct", F.lit(self.config.target_equity_pct))
            .withColumn("target_fixed_income_pct", F.lit(self.config.target_fixed_income_pct))
            .withColumn(
                "equity_drift_pp",
                F.abs(F.col("equity_pct") - F.col("target_equity_pct")),
            )
            .withColumn("processed_at", F.current_timestamp())
        )

    # -------------------------------------------------------------------------
    # Gold — advisor-ready metrics + existing UC tables
    # -------------------------------------------------------------------------

    def build_gold(self, silver: dict[str, DataFrame]) -> dict[str, DataFrame]:
        """Curated gold tables including drift status for agent orchestration."""
        snapshots = silver["silver_ej_allocation_snapshots"]
        post = snapshots.filter(F.col("snapshot_phase") == "POST_DRIFT")

        summary = self._gold_portfolio_summary(post)
        risk_profiles = self._gold_client_risk_profiles()
        drift_status = self._gold_portfolio_drift_status(post)
        instruments = self._gold_approved_instrument_catalog()

        return {
            "gold_ej_portfolio_summary": summary,
            "client_risk_profiles": risk_profiles,
            "portfolio_drift_status": drift_status,
            "approved_instrument_catalog": instruments,
        }

    def _gold_portfolio_summary(self, post_alloc: DataFrame) -> DataFrame:
        """One row per Edward Jones portfolio with current vs target allocation."""
        return post_alloc.select(
            "client_id",
            "portfolio_id",
            "model_portfolio_id",
            F.lit(self.config.firm_name).alias("firm_name"),
            "target_equity_pct",
            "target_fixed_income_pct",
            F.col("equity_pct").alias("actual_equity_pct"),
            F.col("fixed_income_pct").alias("actual_fixed_income_pct"),
            "equity_drift_pp",
            F.col("equity_drift_pp").alias("simulated_market_drift_pp"),
            F.current_timestamp().alias("as_of_timestamp"),
        )

    def _gold_client_risk_profiles(self) -> DataFrame:
        """Populate ``client_risk_profiles`` with Edward Jones dummy clients."""
        n = self.config.num_clients
        rows = []
        today = date.today()
        for i in range(1, n + 1):
            client_id = f"EJ-{i:05d}"
            risk = ["Conservative", "Moderate", "Aggressive"][i % 3]
            max_eq = {  # illustrative guardrails
                "Conservative": 50.0,
                "Moderate": 65.0,
                "Aggressive": 80.0,
            }[risk]
            rows.append(
                (
                    client_id,
                    risk,
                    max_eq,
                    self.config.model_portfolio_id,
                    today,
                )
            )

        return self.spark.createDataFrame(
            rows,
            [
                "client_id",
                "risk_tolerance",
                "max_equity_pct",
                "model_portfolio_id",
                "as_of_date",
            ],
        ).withColumn("updated_at", F.current_timestamp())

    def _gold_portfolio_drift_status(self, post_alloc: DataFrame) -> DataFrame:
        """
        Write ``portfolio_drift_status`` for Lakeflow drift scan + Supervisor agent.

        ``drift_pct`` = absolute equity drift vs 65% target (expected ~5.0).
        ``is_alert`` = true when drift meets/exceeds threshold (default 5%).
        """
        cfg = self.config
        return post_alloc.select(
            "client_id",
            "portfolio_id",
            F.col("equity_drift_pp").alias("drift_pct"),
            F.lit(cfg.drift_threshold_pct).alias("drift_threshold_pct"),
            (F.col("equity_drift_pp") >= F.lit(cfg.drift_threshold_pct)).alias("is_alert"),
            F.current_timestamp().alias("checked_at"),
        )

    def _gold_approved_instrument_catalog(self) -> DataFrame:
        """
        Populate ``approved_instrument_catalog`` — firm-approved instruments
        with expense ratios and yield data for Wealth Co-Pilot queries.
        """
        today = date.today()
        # fmt: off
        rows = [
            ("EJ-LCAP",  "Edward Jones Large Cap Index Fund",               "MUTUAL_FUND", "EQUITY",       "Large Cap",          "Institutional", 0.04, 1.2,  "Moderate",  today, True),
            ("EJ-IBOND", "Edward Jones Core Bond Fund",                     "MUTUAL_FUND", "FIXED_INCOME", "Core Bond",          "Class A",       0.35, 4.2,  "Low",       today, True),
            ("EJ-BAL65", "Edward Jones Balanced 65/35 Portfolio Fund",      "MUTUAL_FUND", "BALANCED",     "Balanced",           "Class C",       0.55, 2.5,  "Moderate",  today, True),
            ("EJ-SMCAP", "Edward Jones Small Cap Growth Fund",              "MUTUAL_FUND", "EQUITY",       "Small Cap",          "Class A",       0.85, 0.5,  "High",      today, True),
            ("EJ-INTL",  "Edward Jones International Equity Fund",          "MUTUAL_FUND", "EQUITY",       "International",      "Institutional", 0.65, 2.1,  "Moderate",  today, True),
            ("EJ-EM",    "Edward Jones Emerging Markets Fund",              "MUTUAL_FUND", "EQUITY",       "Emerging Markets",   "Class A",       1.10, 1.8,  "Very High", today, True),
            ("EJ-HY",    "Edward Jones High Yield Bond Fund",               "MUTUAL_FUND", "FIXED_INCOME", "High Yield",         "Class B",       0.70, 7.5,  "High",      today, True),
            ("EJ-GOVT",  "Edward Jones Government Bond Fund",               "MUTUAL_FUND", "FIXED_INCOME", "Government",         "Institutional", 0.20, 3.8,  "Low",       today, True),
            ("EJ-REIT",  "Edward Jones Real Estate Index Fund",             "MUTUAL_FUND", "ALTERNATIVES", "Real Estate",        "Class A",       0.25, 3.9,  "Moderate",  today, True),
            ("EJ-TECH",  "Edward Jones Technology Sector Fund",             "MUTUAL_FUND", "EQUITY",       "Technology",         "Institutional", 0.45, 0.3,  "High",      today, True),
            ("EJ-HLTH",  "Edward Jones Healthcare Sector Fund",             "MUTUAL_FUND", "EQUITY",       "Healthcare",         "Class A",       0.60, 0.8,  "High",      today, True),
            ("EJ-DIVI",  "Edward Jones Dividend Income Fund",               "MUTUAL_FUND", "EQUITY",       "Dividend Income",    "Class C",       0.40, 3.5,  "Moderate",  today, True),
            ("EJ-MUNI",  "Edward Jones Municipal Bond Fund",                "MUTUAL_FUND", "FIXED_INCOME", "Municipal",          "Class A",       0.30, 3.2,  "Low",       today, True),
            ("EJ-MIDV",  "Edward Jones Mid Cap Value Fund",                 "MUTUAL_FUND", "EQUITY",       "Mid Cap",            "Institutional", 0.72, 1.5,  "Moderate",  today, True),
            ("EJ-TSM",   "Edward Jones Total Stock Market Fund",            "MUTUAL_FUND", "EQUITY",       "Total Market",       "Institutional", 0.03, 1.3,  "Moderate",  today, True),
            ("EJ-TIPS",  "Edward Jones Inflation Protected Securities Fund","MUTUAL_FUND", "FIXED_INCOME", "Inflation Protected","Class A",       0.15, 2.5,  "Low",       today, True),
            ("EJ-STB",   "Edward Jones Short Term Bond Fund",               "MUTUAL_FUND", "FIXED_INCOME", "Short Term",         "Class A",       0.25, 4.8,  "Low",       today, True),
            ("EJ-GLOB",  "Edward Jones Global Allocation Fund",             "MUTUAL_FUND", "BALANCED",     "Global Allocation",  "Class C",       0.80, 2.0,  "Moderate",  today, True),
            ("EJ-ENGY",  "Edward Jones Energy Sector Fund",                 "MUTUAL_FUND", "EQUITY",       "Energy",             "Class A",       0.55, 2.8,  "Very High", today, True),
            ("EJ-CONS",  "Edward Jones Conservative Income Fund",           "MUTUAL_FUND", "BALANCED",     "Conservative Income","Class A",       0.38, 3.5,  "Low",       today, True),
            ("EJ-AGGR",  "Edward Jones Aggressive Growth Fund",             "MUTUAL_FUND", "EQUITY",       "Aggressive Growth",  "Institutional", 0.95, 0.2,  "Very High", today, True),
            ("EJ-SP500", "Edward Jones S&P 500 Index Fund",                 "MUTUAL_FUND", "EQUITY",       "Large Cap Index",    "Institutional", 0.03, 1.4,  "Moderate",  today, True),
            ("EJ-ESG",   "Edward Jones ESG Sustainability Fund",            "MUTUAL_FUND", "EQUITY",       "ESG",                "Class A",       0.50, 1.0,  "Moderate",  today, True),
            ("EJ-MM",    "Edward Jones Money Market Fund",                  "MONEY_MARKET","CASH",         "Money Market",       "Institutional", 0.12, 4.8,  "Low",       today, True),
            ("EJ-TD35",  "Edward Jones Target Date 2035 Fund",              "MUTUAL_FUND", "BALANCED",     "Target Date",        "Class A",       0.48, 1.9,  "Moderate",  today, True),
        ]
        # fmt: on
        return self.spark.createDataFrame(
            rows,
            [
                "instrument_id",
                "instrument_name",
                "instrument_type",
                "asset_class",
                "sub_category",
                "share_class",
                "expense_ratio_pct",
                "current_yield_pct",
                "risk_rating",
                "approved_date",
                "is_active",
            ],
        ).withColumn("updated_at", F.current_timestamp())

    # -------------------------------------------------------------------------
    # Utilities
    # -------------------------------------------------------------------------

    def _set_uc_namespace(self) -> None:
        """Set Spark session catalog/schema for Unity Catalog writes."""
        self.spark.sql(f"USE CATALOG {self.config.catalog}")
        self.spark.sql(f"USE SCHEMA {self.config.schema}")

    def _write_delta(self, df: DataFrame, table_name: str, mode: str) -> None:
        """Persist DataFrame as a governed Delta table in Unity Catalog."""
        (
            df.write.format("delta")
            .mode(mode)
            .option("overwriteSchema", "true")
            .saveAsTable(table_name)
        )
