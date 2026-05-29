-- Gold: portfolio_drift_status (WealthCopilot_Spec.md §3)
-- Input to Lakeflow drift scan job (resources/jobs/portfolio_drift_scan.job.yml)

CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.portfolio_drift_status (
  client_id STRING NOT NULL,
  portfolio_id STRING NOT NULL,
  drift_pct DOUBLE COMMENT 'Absolute drift vs model portfolio (%)',
  drift_threshold_pct DOUBLE DEFAULT 5.0,
  is_alert BOOLEAN COMMENT 'True when drift exceeds threshold',
  checked_at TIMESTAMP DEFAULT current_timestamp()
)
USING DELTA
COMMENT 'Gold layer — portfolio drift metrics for orchestration';
