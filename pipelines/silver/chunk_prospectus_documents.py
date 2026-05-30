# Databricks notebook source
# MAGIC %md
# MAGIC # Silver — Chunked mutual fund prospectus text
# MAGIC
# MAGIC Output table ``silver_prospectus_chunks`` syncs to Mosaic AI Vector Search
# MAGIC index ``prospectus_vector_index`` (Step 2: ``vector_search/run_provision``).

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql import types as T

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema", "wealth_copilot_poc")
dbutils.widgets.text("chunk_size", "512")

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
chunk_size = int(dbutils.widgets.get("chunk_size"))

bronze = f"{catalog}.{schema}.bronze_prospectus_documents"
silver = f"{catalog}.{schema}.silver_prospectus_chunks"

# COMMAND ----------

# Edward Jones mutual fund prospectus metadata (replace with PDF parse output)
fund_rows = [
    ("prospectus-001", "EJ-LCAP", "Edward Jones Large Cap Index Fund", "Institutional"),
    ("prospectus-002", "EJ-IBOND", "Edward Jones Core Bond Fund", "Class A"),
    ("prospectus-003", "EJ-BAL65", "Edward Jones Balanced 65/35 Portfolio Fund", "Class C"),
]

fund_schema = T.StructType(
    [
        T.StructField("document_id", T.StringType()),
        T.StructField("fund_symbol", T.StringType()),
        T.StructField("fund_name", T.StringType()),
        T.StructField("share_class", T.StringType()),
    ]
)
fund_meta = spark.createDataFrame(fund_rows, fund_schema)

# COMMAND ----------

bronze_df = spark.table(bronze).join(fund_meta, "document_id", "left")

# Placeholder prospectus body — swap for ai_parse / OCR output in production
bronze_df = bronze_df.withColumn(
    "full_text",
    F.concat(
        F.lit("Mutual fund prospectus for "),
        F.col("fund_name"),
        F.lit(". Investment objectives, risks, fees, and performance history apply. "),
        F.lit("This document does not constitute personalized investment advice."),
    ),
)

chunked = (
    bronze_df.withColumn("chunk_id", F.expr("uuid()"))
    .withColumn("chunk_text", F.substring("full_text", 1, chunk_size))
    .withColumn("processed_at", F.current_timestamp())
    .select(
        "document_id",
        "chunk_id",
        "fund_symbol",
        "fund_name",
        "share_class",
        "chunk_text",
        "ingested_at",
        "processed_at",
    )
)

# COMMAND ----------

(
    chunked.write.format("delta")
    .mode("overwrite")
    .option("mergeSchema", "true")
    .saveAsTable(silver)
)

# Required for Delta Sync Vector Search index
spark.sql(
    f"ALTER TABLE {silver} SET TBLPROPERTIES (delta.enableChangeDataFeed = true)"
)

display(spark.table(silver).limit(10))
