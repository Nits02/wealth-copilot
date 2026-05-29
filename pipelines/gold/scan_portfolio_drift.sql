-- Lakeflow Job SQL task: flag clients exceeding drift threshold
-- Parameters: catalog, schema (from job base_parameters)

MERGE INTO ${catalog}.${schema}.portfolio_drift_status AS target
USING (
  SELECT
    client_id,
    portfolio_id,
    drift_pct,
    drift_threshold_pct,
    drift_pct > drift_threshold_pct AS is_alert,
    current_timestamp() AS checked_at
  FROM ${catalog}.${schema}.portfolio_drift_status
  WHERE checked_at >= current_date()
) AS source
ON target.client_id = source.client_id AND target.portfolio_id = source.portfolio_id
WHEN MATCHED THEN UPDATE SET
  target.drift_pct = source.drift_pct,
  target.is_alert = source.is_alert,
  target.checked_at = source.checked_at;
