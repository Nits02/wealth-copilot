# Databricks notebook source
# MAGIC %md
# MAGIC # WC-03d: Silver — Cleaned Historical Pricing
# MAGIC Reads bronze JSON market data; writes typed pricing history.

# COMMAND ----------

from pyspark.sql import functions as F

dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "wealth_copilot_poc")

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")

bronze = f"{catalog}.{schema}.bronze_market_data_json"
silver = f"{catalog}.{schema}.silver_historical_pricing"

df = spark.table(bronze)

cleaned = (
    df.select(
        F.col("symbol"),
        F.get_json_object(F.col("payload"), "$.close").cast("double").alias("close_price"),
        F.col("ingested_at"),
    )
    .filter(F.col("close_price").isNotNull())
    .withColumn("priced_at", F.col("ingested_at"))
)

cleaned.write.format("delta").mode("overwrite").option("mergeSchema", "true").saveAsTable(silver)
