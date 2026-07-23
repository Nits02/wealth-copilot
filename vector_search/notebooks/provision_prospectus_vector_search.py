# Databricks notebook source
# MAGIC %md
# MAGIC # WC-04: AI Pipeline — Mosaic AI Vector Search (Prospectuses)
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
dbutils.widgets.text("warehouse_id", "4e6d9aa33e2d3195")
dbutils.widgets.dropdown("sync_mode", "TRIGGERED", ["TRIGGERED", "CONTINUOUS"])

# COMMAND ----------
# ─── Fully-inline provisioner — no local module imports, no SDK model constructors ───
#
# Every API call goes through the SDK's internal HTTP client (_api.do()), which
# accepts plain Python dicts. This is version-agnostic and survives any SDK
# mismatch between the local dev environment and the Databricks job runtime.

import json
import logging
import time

from databricks.sdk import WorkspaceClient

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("wc04")

# ── Config from widgets ─────────────────────────────────────────────────────────
catalog         = dbutils.widgets.get("catalog")
schema          = dbutils.widgets.get("schema")
endpoint_name   = dbutils.widgets.get("endpoint_name")
embedding_model = dbutils.widgets.get("embedding_model")
sync_mode       = dbutils.widgets.get("sync_mode")   # "TRIGGERED" | "CONTINUOUS"

try:
    warehouse_id = spark.conf.get("spark.databricks.sql.warehouse.id")
except Exception:
    warehouse_id = dbutils.widgets.get("warehouse_id")

source_table    = f"{catalog}.{schema}.silver_prospectus_chunks"
index_fqn       = f"{catalog}.{schema}.prospectus_vector_index"
primary_key     = "chunk_id"
embed_column    = "chunk_text"
columns_to_sync = [
    "chunk_id", "document_id", "fund_symbol", "fund_name",
    "share_class", "chunk_text", "ingested_at",
]

w   = WorkspaceClient()
# Raw HTTP client — accepts plain dicts, bypasses all SDK model constructors
api = w.vector_search_endpoints._api

log.info("Config: catalog=%s schema=%s endpoint=%s index=%s", catalog, schema, endpoint_name, index_fqn)

# COMMAND ----------
# ── Step 1: Enable Change Data Feed on the Silver source table ──────────────────

log.info("Enabling CDF on %s", source_table)
cdf_sql = f"ALTER TABLE {source_table} SET TBLPROPERTIES (delta.enableChangeDataFeed = true)"

if warehouse_id:
    resp = w.statement_execution.execute_statement(
        warehouse_id=warehouse_id,
        statement=cdf_sql,
        wait_timeout="50s",
    )
    state = getattr(getattr(resp, "status", None), "state", None) or str(getattr(resp, "status", "unknown"))
    log.info("CDF statement state: %s", state)
else:
    log.warning("warehouse_id not set — skipping CDF. Run manually: %s", cdf_sql)

# COMMAND ----------
# ── Step 2: Create Vector Search endpoint (idempotent) ──────────────────────────

log.info("Checking Vector Search endpoint: %s", endpoint_name)

endpoint_created = False
try:
    ep = api.do("GET", f"/api/2.0/vector-search/endpoints/{endpoint_name}")
    log.info("Endpoint already exists: %s (state=%s)", endpoint_name, ep.get("endpoint_status", {}).get("state"))
except Exception:
    log.info("Creating endpoint %s ...", endpoint_name)
    api.do("POST", "/api/2.0/vector-search/endpoints", body={
        "name": endpoint_name,
        "endpoint_type": "STANDARD",
    })
    endpoint_created = True

# Wait for endpoint to reach ONLINE
if endpoint_created:
    deadline = time.time() + 1800
    while time.time() < deadline:
        ep = api.do("GET", f"/api/2.0/vector-search/endpoints/{endpoint_name}")
        state = ep.get("endpoint_status", {}).get("state", "UNKNOWN")
        log.info("Endpoint %s state: %s", endpoint_name, state)
        if state == "ONLINE":
            break
        time.sleep(30)
    else:
        raise TimeoutError(f"Endpoint {endpoint_name!r} did not reach ONLINE within 30 min")

log.info("Endpoint ready: %s", endpoint_name)

# COMMAND ----------
# ── Step 3: Create Delta Sync index (idempotent) ────────────────────────────────

log.info("Checking Vector Search index: %s", index_fqn)

index_created = False
try:
    idx = api.do("GET", f"/api/2.0/vector-search/indexes/{index_fqn}")
    log.info("Index already exists: %s (status=%s)", index_fqn, idx.get("status", {}).get("detailed_state"))
except Exception:
    log.info("Creating Delta Sync index %s → %s (embed=%s)", index_fqn, source_table, embedding_model)
    api.do("POST", "/api/2.0/vector-search/indexes", body={
        "name":          index_fqn,
        "endpoint_name": endpoint_name,
        "primary_key":   primary_key,
        "index_type":    "DELTA_SYNC",
        "delta_sync_index_spec": {
            "source_table":  source_table,
            "pipeline_type": sync_mode,
            "embedding_source_columns": [
                {
                    "name": embed_column,
                    "embedding_model_endpoint_name": embedding_model,
                }
            ],
            "columns_to_sync": columns_to_sync,
        },
    })
    index_created = True
    log.info("Index creation submitted: %s", index_fqn)

# COMMAND ----------
# ── Step 4: Trigger initial sync for TRIGGERED mode ────────────────────────────

if index_created and sync_mode == "TRIGGERED":
    log.info("Triggering initial sync for %s", index_fqn)
    try:
        api.do("POST", f"/api/2.0/vector-search/indexes/{index_fqn}/sync")
        log.info("Sync triggered.")
    except Exception as ex:
        log.warning("Sync trigger failed (index may not be ready yet): %s", ex)

# COMMAND ----------
# ── Summary ─────────────────────────────────────────────────────────────────────

idx_status = api.do("GET", f"/api/2.0/vector-search/indexes/{index_fqn}")
print(json.dumps({
    "endpoint":     endpoint_name,
    "index":        index_fqn,
    "source_table": source_table,
    "index_status": idx_status.get("status", {}),
}, indent=2))
