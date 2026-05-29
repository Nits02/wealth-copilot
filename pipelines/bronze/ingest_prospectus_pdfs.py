# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze — Unstructured prospectus PDFs
# MAGIC WealthCopilot_Spec.md §3: raw PDFs before Silver chunking.

# COMMAND ----------

# Store PDF binaries or parsed text in bronze; Silver performs chunking + cleansing.
from pyspark.sql import functions as F
from pyspark.sql import SparkSession

dbutils.widgets.text("catalog", "main")
dbutils.widgets.text("schema", "wealth_copilot_poc")

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
target_table = f"{catalog}.{schema}.bronze_prospectus_documents"

spark = SparkSession.builder.getOrCreate()

# volume_path = f"/Volumes/{catalog}/{schema}/prospectuses/"
# pdf_df = spark.read.format("binaryFile").load(volume_path)

pdf_df = spark.createDataFrame(
    [{"document_id": "prospectus-001", "file_name": "sample.pdf", "raw_bytes": None}],
).withColumn("ingested_at", F.current_timestamp())

pdf_df.write.format("delta").mode("append").saveAsTable(target_table)
