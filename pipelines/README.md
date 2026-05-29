# Medallion pipelines (WealthCopilot_Spec.md §3)

| Layer | Path | Outputs |
|-------|------|---------|
| **Rebalancing (Step 1)** | [`rebalancing/`](rebalancing/) | Edward Jones 65/35 drift simulation → Bronze/Silver/Gold |
| Bronze | `bronze/` | Raw market JSON, prospectus PDFs |
| Silver | `silver/` | `silver_historical_pricing`, `silver_prospectus_chunks` |
| Gold | `gold/` | `client_risk_profiles`, `portfolio_drift_status` |

Run notebooks on Databricks with widgets `catalog` + `schema` defaulting to `main` and `wealth_copilot_poc`.
