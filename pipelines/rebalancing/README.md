# Portfolio rebalancing — Step 1 (medallion drift pipeline)

PySpark + Databricks SDK module that seeds investment management firm–style dummy portfolios and simulates allocation drift for the agentic rebalancing engine.

## Model portfolio

| Sleeve | Target weight |
|--------|----------------|
| Equity (`EJ-IDX-EQ`) | **65%** |
| Fixed income (`EJ-IDX-FI`) | **35%** |

After the simulated market shock, equity rises to **~70%** (+**5 percentage points**), triggering `portfolio_drift_status.is_alert = true` when threshold is 5%.

## Run

```bash
uv run python -m pipelines.rebalancing.run_pipeline \
  --catalog main \
  --schema wealth_copilot_poc \
  --num-clients 25 \
  --drift-pp 5.0
```

On Databricks, open `notebooks/run_portfolio_drift_pipeline.py` and set `REPO_ROOT` to your Repos path.

## Module map

| File | Role |
|------|------|
| `config.py` | UC names, 65/35 targets, drift parameters |
| `unity_catalog.py` | SDK schema creation / validation |
| `medallion_pipeline.py` | Bronze → Silver → Gold PySpark transforms |
| `run_pipeline.py` | CLI orchestration |
| `ddl/medallion_tables.sql` | Reference DDL |
