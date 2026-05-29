# Step 2 — Mosaic AI Vector Search (mutual fund prospectuses)

Databricks SDK module that provisions:

| Resource | Name |
|----------|------|
| **Endpoint** | `wealth-copilot-vs-endpoint` (configurable) |
| **Index** | `{catalog}.wealth_copilot_poc.prospectus_vector_index` |
| **Silver source** | `silver_prospectus_chunks` (`chunk_text` → managed embeddings) |

## Prerequisites

1. Run Silver chunking: `pipelines/silver/chunk_prospectus_documents.py`
2. Embedding model endpoint in workspace (e.g. `databricks-gte-large-en`)
3. `DATABRICKS_WAREHOUSE_ID` set (enables CDF on source table via SQL)

## Run

```bash
export DATABRICKS_HOST=https://YOUR_WORKSPACE.cloud.databricks.com
export DATABRICKS_WAREHOUSE_ID=<sql-warehouse-id>

uv run python -m vector_search.run_provision
uv run python -m vector_search.run_provision --wait-online --query "fund expense ratio"
```

## Module map

| File | Role |
|------|------|
| `config.py` | Endpoint, index, embedding model, sync mode |
| `prospectus_vector_search.py` | `ProspectusVectorSearchProvisioner` (SDK calls) |
| `run_provision.py` | CLI |
| `notebooks/provision_prospectus_vector_search.py` | Databricks notebook |

## Sync modes

| Mode | Behavior |
|------|----------|
| `TRIGGERED` | Run `sync_index()` after Silver updates (default) |
| `CONTINUOUS` | Auto-sync on Delta CDF changes (higher cost) |
