# Databricks notebook source
# MAGIC %md
# MAGIC # Step 2 — Mosaic AI Vector Search (mutual fund prospectuses)
# MAGIC
# MAGIC Creates:
# MAGIC 1. Vector Search **endpoint** (`wealth-copilot-vs-endpoint`)
# MAGIC 2. Delta Sync **index** `prospectus_vector_index` on `silver_prospectus_chunks`
# MAGIC
# MAGIC **Prerequisites**
# MAGIC - Run `pipelines/silver/chunk_prospectus_documents` first
# MAGIC - Embedding model endpoint available (default: `databricks-gte-large-en`)

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema", "wealth_copilot_poc")
dbutils.widgets.text("endpoint_name", "wealth-copilot-vs-endpoint")
dbutils.widgets.text("embedding_model", "databricks-gte-large-en")
dbutils.widgets.text("warehouse_id", "6bbd40e99a6f394c")
dbutils.widgets.dropdown("sync_mode", "TRIGGERED", ["TRIGGERED", "CONTINUOUS"])

# COMMAND ----------

import sys

REPO_ROOT = "/Workspace/Repos/nitesh.sharma@live.com/wealth-copilot"
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from databricks.sdk import WorkspaceClient

from vector_search.config import SyncMode, VectorSearchConfig
from vector_search.prospectus_vector_search import ProspectusVectorSearchProvisioner

# COMMAND ----------

try:
    warehouse_id = spark.conf.get("spark.databricks.sql.warehouse.id")
except Exception:
    warehouse_id = dbutils.widgets.get("warehouse_id")

config = VectorSearchConfig(
    catalog=dbutils.widgets.get("catalog"),
    schema=dbutils.widgets.get("schema"),
    endpoint_name=dbutils.widgets.get("endpoint_name"),
    embedding_model_endpoint=dbutils.widgets.get("embedding_model"),
    sync_mode=SyncMode(dbutils.widgets.get("sync_mode")),
    sql_warehouse_id=warehouse_id,
)

provisioner = ProspectusVectorSearchProvisioner(WorkspaceClient(), config)
result = provisioner.provision()
print(result)

# COMMAND ----------

# Optional: wait for first sync to complete
provisioner.wait_for_index_online(timeout_seconds=1800)

# COMMAND ----------

# Smoke test — retrieval for Knowledge Agent
hits = provisioner.sample_query("What are the fund fees and risks?")
display(hits)
