"""
Pipeline configuration for Edward Jones portfolio drift simulation.

Inject via environment variables or CLI flags:
  UNITY_CATALOG_NAME=workspace
  UNITY_SCHEMA_NAME=wealth_copilot_poc
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class PipelineConfig:
    """Unity Catalog coordinates and Edward Jones POC parameters."""

    # Unity Catalog three-level namespace (WealthCopilot_Spec.md §2)
    catalog: str = "workspace"
    schema: str = "wealth_copilot_poc"

    # Edward Jones model portfolio — 65% equity / 35% fixed income target
    target_equity_pct: float = 65.0
    target_fixed_income_pct: float = 35.0
    model_portfolio_id: str = "EJ-MODEL-6535"
    firm_name: str = "Edward Jones"

    # Simulated market drift: equity allocation moves +5 percentage points vs target
    simulated_equity_drift_pp: float = 5.0

    # Gold alert threshold (matches portfolio_drift_status.drift_threshold_pct)
    drift_threshold_pct: float = 5.0

    # Dummy client count for POC
    num_clients: int = 25
    base_aum_usd: float = 500_000.0

    # Delta write mode for idempotent re-runs
    bronze_write_mode: str = "overwrite"
    silver_write_mode: str = "overwrite"
    gold_write_mode: str = "overwrite"

    @property
    def qualified_schema(self) -> str:
        return f"{self.catalog}.{self.schema}"

    def table(self, name: str) -> str:
        """Fully qualified Unity Catalog table name."""
        return f"{self.qualified_schema}.{name}"

    # Medallion table names (governed under wealth_copilot_poc)
    bronze_tables: tuple[str, ...] = field(
        default=(
            "bronze_ej_crm_feed",
            "bronze_ej_position_feed",
            "bronze_ej_market_shock_feed",
        )
    )
    silver_tables: tuple[str, ...] = field(
        default=(
            "silver_ej_holdings",
            "silver_ej_allocation_snapshots",
        )
    )
    gold_tables: tuple[str, ...] = field(
        default=(
            "gold_ej_portfolio_summary",
            "client_risk_profiles",
            "portfolio_drift_status",
            "approved_instrument_catalog",
        )
    )

    @classmethod
    def from_env(cls) -> PipelineConfig:
        """Load configuration from environment / .env (via dotenv in caller)."""
        return cls(
            catalog=os.getenv("UNITY_CATALOG_NAME", "workspace"),
            schema=os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc"),
            num_clients=int(os.getenv("EJ_NUM_CLIENTS", "25")),
            simulated_equity_drift_pp=float(os.getenv("EJ_SIMULATED_DRIFT_PP", "5.0")),
        )
