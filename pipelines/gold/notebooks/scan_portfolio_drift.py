# Databricks notebook source
# MAGIC %md
# MAGIC # WC-06: Monitoring — Portfolio Drift Scan
# MAGIC
# MAGIC Scans `portfolio_drift_status` for threshold breaches and updates the `is_alert` flag.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema", "wealth_copilot_poc")

catalog = dbutils.widgets.get("catalog")
schema  = dbutils.widgets.get("schema")

print(f"Scanning drift for: {catalog}.{schema}.portfolio_drift_status")

# COMMAND ----------

spark.sql(f"""
MERGE INTO {catalog}.{schema}.portfolio_drift_status AS target
USING (
  SELECT
    client_id,
    portfolio_id,
    drift_pct,
    drift_threshold_pct,
    drift_pct > drift_threshold_pct AS is_alert,
    current_timestamp() AS checked_at
  FROM {catalog}.{schema}.portfolio_drift_status
  WHERE checked_at >= current_date()
) AS source
ON target.client_id = source.client_id
   AND target.portfolio_id = source.portfolio_id
WHEN MATCHED THEN UPDATE SET
  target.drift_pct       = source.drift_pct,
  target.is_alert        = source.is_alert,
  target.checked_at      = source.checked_at
""")

print("Drift scan merge complete.")

# COMMAND ----------

# Report any breaches
alerts = spark.sql(f"""
  SELECT client_id, portfolio_id, drift_pct, drift_threshold_pct, checked_at
  FROM {catalog}.{schema}.portfolio_drift_status
  WHERE is_alert = true
  ORDER BY drift_pct DESC
""")

breach_count = alerts.count()
print(f"Active drift breaches: {breach_count}")
if breach_count > 0:
    display(alerts)
