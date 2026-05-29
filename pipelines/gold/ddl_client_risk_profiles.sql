-- Gold: client_risk_profiles (WealthCopilot_Spec.md §3)
-- Run in Unity Catalog: {catalog}.wealth_copilot_poc

CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.client_risk_profiles (
  client_id STRING NOT NULL COMMENT 'Unique client identifier',
  risk_tolerance STRING COMMENT 'Conservative | Moderate | Aggressive',
  max_equity_pct DOUBLE COMMENT 'Maximum equity allocation percent',
  model_portfolio_id STRING COMMENT 'Target model portfolio',
  as_of_date DATE COMMENT 'Profile effective date',
  updated_at TIMESTAMP DEFAULT current_timestamp()
)
USING DELTA
COMMENT 'Gold layer — client risk attributes for the Wealth Co-Pilot';
