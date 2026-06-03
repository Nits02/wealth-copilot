# Databricks notebook source
# MAGIC %md
# MAGIC # WC-03b: Bronze — Raw Market Data Ingest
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

# Placeholder schema for POC bootstrap — 25 market data records
df = spark.createDataFrame(
    [
        {"symbol": "AAPL", "payload": '{"close": 190.50, "volume": 54200000, "date": "2026-05-30"}'},
        {"symbol": "MSFT", "payload": '{"close": 425.80, "volume": 22100000, "date": "2026-05-30"}'},
        {"symbol": "GOOGL", "payload": '{"close": 178.25, "volume": 18700000, "date": "2026-05-30"}'},
        {"symbol": "AMZN", "payload": '{"close": 192.40, "volume": 42500000, "date": "2026-05-30"}'},
        {"symbol": "JPM", "payload": '{"close": 215.30, "volume": 8900000, "date": "2026-05-30"}'},
        {"symbol": "V", "payload": '{"close": 285.60, "volume": 6200000, "date": "2026-05-30"}'},
        {"symbol": "JNJ", "payload": '{"close": 158.70, "volume": 7100000, "date": "2026-05-30"}'},
        {"symbol": "PG", "payload": '{"close": 167.90, "volume": 5800000, "date": "2026-05-30"}'},
        {"symbol": "UNH", "payload": '{"close": 520.15, "volume": 3200000, "date": "2026-05-30"}'},
        {"symbol": "XOM", "payload": '{"close": 112.40, "volume": 14300000, "date": "2026-05-30"}'},
        {"symbol": "BRK.B", "payload": '{"close": 415.20, "volume": 2900000, "date": "2026-05-30"}'},
        {"symbol": "NVDA", "payload": '{"close": 135.80, "volume": 310000000, "date": "2026-05-30"}'},
        {"symbol": "META", "payload": '{"close": 510.30, "volume": 15600000, "date": "2026-05-30"}'},
        {"symbol": "LLY", "payload": '{"close": 885.50, "volume": 2700000, "date": "2026-05-30"}'},
        {"symbol": "AVGO", "payload": '{"close": 178.90, "volume": 12400000, "date": "2026-05-30"}'},
        {"symbol": "SPY", "payload": '{"close": 545.20, "volume": 68000000, "date": "2026-05-30"}'},
        {"symbol": "AGG", "payload": '{"close": 98.30, "volume": 5400000, "date": "2026-05-30"}'},
        {"symbol": "VTI", "payload": '{"close": 272.10, "volume": 3200000, "date": "2026-05-30"}'},
        {"symbol": "QQQ", "payload": '{"close": 480.60, "volume": 38000000, "date": "2026-05-30"}'},
        {"symbol": "IWM", "payload": '{"close": 212.40, "volume": 22100000, "date": "2026-05-30"}'},
        {"symbol": "EFA", "payload": '{"close": 78.90, "volume": 16500000, "date": "2026-05-30"}'},
        {"symbol": "EEM", "payload": '{"close": 42.30, "volume": 28700000, "date": "2026-05-30"}'},
        {"symbol": "TLT", "payload": '{"close": 92.50, "volume": 18200000, "date": "2026-05-30"}'},
        {"symbol": "GLD", "payload": '{"close": 225.80, "volume": 7300000, "date": "2026-05-30"}'},
        {"symbol": "VNQ", "payload": '{"close": 84.20, "volume": 4100000, "date": "2026-05-30"}'},
    ],
).withColumn("ingested_at", F.current_timestamp())

df.write.format("delta").mode("append").saveAsTable(target_table)
