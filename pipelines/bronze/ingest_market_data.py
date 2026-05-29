# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze — Raw market data ingest
# MAGIC WealthCopilot_Spec.md §3: raw JSON dumps of market data.

# COMMAND ----------

# PySpark bronze ingest — run on Databricks cluster or serverless notebook task.
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# Inject via widget or job parameter: catalog=main, schema=wealth_copilot_poc
dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "wealth_copilot_poc")

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
target_table = f"{catalog}.{schema}.bronze_market_data_json"

spark = SparkSession.builder.getOrCreate()

# Example: read raw JSON from Unity Catalog volume or cloud storage path
# raw_path = f"/Volumes/{catalog}/{schema}/market_data/incoming/"
# df = spark.read.json(raw_path)

# Placeholder schema for POC bootstrap
df = spark.createDataFrame(
    [{"symbol": "AAPL", "payload": '{"close": 190.5}', "ingested_at": None}],
).withColumn("ingested_at", F.current_timestamp())

df.write.format("delta").mode("append").saveAsTable(target_table)
