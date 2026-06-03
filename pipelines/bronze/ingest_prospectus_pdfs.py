# Databricks notebook source
# MAGIC %md
# MAGIC # WC-03a: Bronze — Unstructured Prospectus PDFs
# MAGIC WealthCopilot_Spec.md §3: raw PDFs before Silver chunking.

# COMMAND ----------

# Store PDF binaries or parsed text in bronze; Silver performs chunking + cleansing.
from pyspark.sql import functions as F
from pyspark.sql import types as T
from pyspark.sql import SparkSession

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema", "wealth_copilot_poc")

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
target_table = f"{catalog}.{schema}.bronze_prospectus_documents"

spark = SparkSession.builder.getOrCreate()

# volume_path = f"/Volumes/{catalog}/{schema}/prospectuses/"
# pdf_df = spark.read.format("binaryFile").load(volume_path)

pdf_schema = T.StructType([
    T.StructField("document_id", T.StringType()),
    T.StructField("file_name", T.StringType()),
    T.StructField("raw_bytes", T.BinaryType()),
])

pdf_df = spark.createDataFrame(
    [
        ("prospectus-001", "ej_large_cap_index.pdf", None),
        ("prospectus-002", "ej_core_bond.pdf", None),
        ("prospectus-003", "ej_balanced_6535.pdf", None),
        ("prospectus-004", "ej_small_cap_growth.pdf", None),
        ("prospectus-005", "ej_intl_equity.pdf", None),
        ("prospectus-006", "ej_emerging_markets.pdf", None),
        ("prospectus-007", "ej_high_yield_bond.pdf", None),
        ("prospectus-008", "ej_govt_bond.pdf", None),
        ("prospectus-009", "ej_real_estate_index.pdf", None),
        ("prospectus-010", "ej_technology_sector.pdf", None),
        ("prospectus-011", "ej_healthcare_sector.pdf", None),
        ("prospectus-012", "ej_dividend_income.pdf", None),
        ("prospectus-013", "ej_municipal_bond.pdf", None),
        ("prospectus-014", "ej_mid_cap_value.pdf", None),
        ("prospectus-015", "ej_total_stock_market.pdf", None),
        ("prospectus-016", "ej_inflation_protected.pdf", None),
        ("prospectus-017", "ej_short_term_bond.pdf", None),
        ("prospectus-018", "ej_global_allocation.pdf", None),
        ("prospectus-019", "ej_energy_sector.pdf", None),
        ("prospectus-020", "ej_conservative_income.pdf", None),
        ("prospectus-021", "ej_aggressive_growth.pdf", None),
        ("prospectus-022", "ej_sp500_index.pdf", None),
        ("prospectus-023", "ej_esg_sustainability.pdf", None),
        ("prospectus-024", "ej_money_market.pdf", None),
        ("prospectus-025", "ej_target_date_2035.pdf", None),
    ],
    schema=pdf_schema,
).withColumn("ingested_at", F.current_timestamp())

pdf_df.write.format("delta").mode("append").saveAsTable(target_table)
