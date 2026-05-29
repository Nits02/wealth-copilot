-- Optional DDL reference for Edward Jones rebalancing medallion tables.
-- The PySpark pipeline creates these via saveAsTable; use this for documentation or manual bootstrap.

-- Bronze
CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.bronze_ej_crm_feed (
  client_id STRING NOT NULL,
  payload_json STRING,
  ingested_at TIMESTAMP,
  source_system STRING,
  ingest_date DATE
) USING DELTA;

CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.bronze_ej_position_feed (
  client_id STRING NOT NULL,
  portfolio_id STRING NOT NULL,
  security_id STRING,
  asset_class STRING,
  market_value_usd DOUBLE,
  snapshot_phase STRING,
  ingested_at TIMESTAMP,
  source_system STRING
) USING DELTA;

CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.bronze_ej_market_shock_feed (
  payload_json STRING,
  ingested_at TIMESTAMP,
  source_system STRING
) USING DELTA;

-- Silver
CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.silver_ej_holdings (
  client_id STRING NOT NULL,
  portfolio_id STRING NOT NULL,
  security_id STRING,
  asset_class STRING,
  market_value_usd DOUBLE,
  weight_pct DOUBLE,
  snapshot_phase STRING,
  ingested_at TIMESTAMP,
  processed_at TIMESTAMP
) USING DELTA;

CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.silver_ej_allocation_snapshots (
  client_id STRING NOT NULL,
  portfolio_id STRING NOT NULL,
  snapshot_phase STRING,
  model_portfolio_id STRING,
  target_equity_pct DOUBLE,
  target_fixed_income_pct DOUBLE,
  equity_pct DOUBLE,
  fixed_income_pct DOUBLE,
  equity_drift_pp DOUBLE,
  processed_at TIMESTAMP
) USING DELTA;

-- Gold (extends spec tables)
CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.gold_ej_portfolio_summary (
  client_id STRING NOT NULL,
  portfolio_id STRING NOT NULL,
  model_portfolio_id STRING,
  firm_name STRING,
  target_equity_pct DOUBLE,
  target_fixed_income_pct DOUBLE,
  actual_equity_pct DOUBLE,
  actual_fixed_income_pct DOUBLE,
  equity_drift_pp DOUBLE,
  simulated_market_drift_pp DOUBLE,
  as_of_timestamp TIMESTAMP
) USING DELTA;
