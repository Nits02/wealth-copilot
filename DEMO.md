# 🚀 DEMO — Deployment & Demonstration Guide

Step-by-step terminal commands to deploy the **Intelligent Wealth Co-Pilot** to production on Databricks.

> **Prerequisites:** Databricks CLI installed, profile configured, Python 3.11+, `uv` package manager.  
> **Full Reference:** [README.md](README.md) · **Slides:** [DEMO_SLIDES.md](DEMO_SLIDES.md) · **Pre-flight:** [PRE_DEMO_CHECKLIST.md](PRE_DEMO_CHECKLIST.md)

---

## 0. Environment Setup

```bash
# Clone the repository
git clone https://github.com/Nits02/wealth-copilot.git
cd wealth-copilot

# Set Databricks CLI profile (used by all commands below)
export DATABRICKS_CONFIG_PROFILE="default"

# Install dependencies
uv sync --extra agent --extra eval

# Copy and edit environment variables
cp .env.example .env
# Edit .env with your workspace URL, catalog, schema, warehouse ID
```

---

## 1. Provision Unity Catalog & AI Gateway

```bash
# Dry run — preview what will be created
uv run python infrastructure/provision_unity_catalog_and_ai_governance.py --dry-run

# Execute provisioning (creates schema + Unity AI Gateway spend budget)
# Payload logging is applied to wealth-copilot-agent after WC-05 deploy
# (see §6 and agents/supervisor/deploy_agent.py step 5).
uv run python infrastructure/provision_unity_catalog_and_ai_governance.py --skip-endpoint
```

**What this creates:**
- Unity Catalog schema: `workspace.wealth_copilot_poc`
- Account budget tags: `project=wealth-copilot` (~$50/user alert)
- AI Gateway inference tables are configured on **`wealth-copilot-agent`** in §6 / WC-05

---

## 2. Run Medallion Pipeline (Portfolio Data)

```bash
# Run the full Bronze → Silver → Gold pipeline
uv sync --extra cluster
uv run python -m pipelines.rebalancing.run_pipeline \
  --catalog workspace --schema wealth_copilot_poc
```

**Tables created:** `bronze_ej_crm_feed`, `bronze_ej_position_feed`, `bronze_ej_market_shock_feed`, `silver_ej_holdings`, `silver_ej_allocation_snapshots`, `gold_ej_portfolio_summary`, `client_risk_profiles`, `portfolio_drift_status`, `approved_instrument_catalog`

**Data volumes:** 25 synthetic clients, 25 approved instruments with expense ratios & yields

---

## 3. Ingest Prospectus Documents & Provision Vector Search

```bash
# Step 3a: Ingest and chunk prospectus PDFs (Bronze → Silver)
# Ingests 25 mutual fund prospectuses spanning equity, bond, balanced, sector, and specialty funds
uv run python pipelines/bronze/ingest_prospectus_pdfs.py
uv run python pipelines/silver/chunk_prospectus_documents.py

# Step 3b: Ingest market data (25 stocks and ETFs)
uv run python pipelines/bronze/ingest_market_data.py

# Step 3c: Create Vector Search endpoint and sync the index
uv run python -m vector_search.run_provision --wait-online
```

**Endpoint:** `wealth-copilot-vs-endpoint`
**Index:** `workspace.wealth_copilot_poc.prospectus_vector_index` (25 rows indexed)

---

## 4. Deploy the Agent (Model Serving)

```bash
# Validate the Databricks Asset Bundle
databricks bundle validate

# Deploy — this triggers the deploy_agent.py notebook which:
#   1. Logs the agent as an MLflow model
#   2. Registers it in Unity Catalog
#   3. Creates the Model Serving endpoint
databricks bundle deploy -t dev
```

**Endpoint:** `wealth-copilot-agent`
**Model:** `workspace.wealth_copilot_poc.wealth_copilot_supervisor_agent`

---

## 5. Grant Permissions

### 5a. Service Principal UC Grants

Each endpoint deployment creates a new System Service Principal. Grant it access to Gold tables:

```bash
# Discover the new SP UUID
databricks serving-endpoints get wealth-copilot-agent -o json \
  | python3 -c "import sys,json; print(json.load(sys.stdin))"
# Or query via the agent's python_exec tool:
#   from databricks.sdk import WorkspaceClient
#   print(WorkspaceClient().current_user.me().user_name)
```

Run these SQL statements in a Databricks SQL editor or notebook:

```sql
-- Replace <service-principal-uuid> with the actual SP UUID
GRANT USE CATALOG ON CATALOG workspace TO `<service-principal-uuid>`;
GRANT USE SCHEMA ON SCHEMA workspace.wealth_copilot_poc TO `<service-principal-uuid>`;
GRANT SELECT ON SCHEMA workspace.wealth_copilot_poc TO `<service-principal-uuid>`;
```

### 5b. Endpoint Access for Users

```bash
# Grant CAN_QUERY to the users group so Databricks Apps can call the endpoint
TOKEN=$(databricks auth token --host https://dbc-e2a69527-11c2.cloud.databricks.com \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X PATCH \
  "https://dbc-e2a69527-11c2.cloud.databricks.com/api/2.0/serving-endpoints/wealth-copilot-agent/permissions" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"access_control_list": [{"group_name": "users", "permission_level": "CAN_QUERY"}]}'
```

---

## 6. Enable Payload Logging (AI Gateway)

Configure the serving endpoint to capture all LLM requests/responses and MCP tool interactions in Unity Catalog inference tables:

```bash
# Enable payload logging via AI Gateway API
TOKEN=$(databricks auth token --host https://dbc-e2a69527-11c2.cloud.databricks.com \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X PUT \
  "https://dbc-e2a69527-11c2.cloud.databricks.com/api/2.0/serving-endpoints/wealth-copilot-agent/ai-gateway" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "inference_table_config": {
      "enabled": true,
      "catalog_name": "workspace",
      "schema_name": "wealth_copilot_poc",
      "table_name_prefix": "wealth_copilot_gateway"
    }
  }'
```

**Or via Python SDK** (also in `agents/supervisor/deploy_agent.py` after serving create, and
`infrastructure/provision_unity_catalog_and_ai_governance.py` once the endpoint exists):

```python
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import (
    AiGatewayConfig,
    AiGatewayInferenceTableConfig,
)

w = WorkspaceClient()
w.serving_endpoints.put_ai_gateway(
    name="wealth-copilot-agent",
    ai_gateway=AiGatewayConfig(
        inference_table_config=AiGatewayInferenceTableConfig(
            enabled=True,
            catalog_name="workspace",
            schema_name="wealth_copilot_poc",
            table_name_prefix="wealth_copilot_gateway",
        ),
    ),
)
```

**Inference tables created:** `workspace.wealth_copilot_poc.wealth_copilot_gateway_*`

---

## 7. Deploy Databricks Apps

```bash
# Deploy the FastAPI backend
databricks apps create wealth-copilot-api --source-code-path apps/api
databricks apps deploy wealth-copilot-api

# Deploy the Streamlit frontend
databricks apps create wealth-copilot-ui --source-code-path apps/ui
databricks apps deploy wealth-copilot-ui
```

**URLs:**
- API: `https://wealth-copilot-api-7474648197140597.aws.databricksapps.com`
- UI: `https://wealth-copilot-ui-7474648197140597.aws.databricksapps.com`

---

## 8. Deploy Lakeflow Job (Hourly Drift Scan)

The drift scan job is included in the Asset Bundle and deployed automatically in Step 4.
In the migrated workspace, WC-06 runs as a notebook task:
- `pipelines/gold/notebooks/scan_portfolio_drift.py`
- Uses `catalog` and `schema` base parameters from bundle variables.

```bash
# Trigger a manual run to test
databricks bundle run -t dev wc_06_portfolio_drift_scan
```

**Schedule:** Every hour (`0 0 * * * ?`)
**What it does:**
1. Scans `portfolio_drift_status` Gold table
2. Flags clients with drift exceeding the 5% threshold (`is_alert = true`)
3. Emits a breach summary in notebook output

---

## 9. Sync Databricks Repo

```bash
# Ensure the workspace repo has the latest code
databricks repos update 2506644168332764 --branch main
```

---

## 10. Run Evaluation

```bash
# Run the comprehensive evaluation suite (12 test cases, 3 LLM judges)
uv sync --extra agent --extra eval
uv run python evaluation/evaluate_supervisor_agent.py
```

**Scorers:** `RelevanceToQuery`, `RetrievalRelevance`, `Safety`
**Experiment:** `/Shared/wealth_copilot_poc/agent_eval`

---

## 11. Verify End-to-End

| # | Check | How |
|---|-------|-----|
| 1 | Unity Catalog | `databricks schemas list workspace` — verify `wealth_copilot_poc` |
| 2 | Gold tables | Run `SELECT count(*) FROM workspace.wealth_copilot_poc.gold_ej_portfolio_summary` (expect 25 rows) |
| 3 | Approved instruments | Run `SELECT count(*) FROM workspace.wealth_copilot_poc.approved_instrument_catalog` (expect 25 rows) |
| 4 | Vector Search | `databricks vector-search endpoints list` — status = `ONLINE` |
| 4 | Serving endpoint | `databricks serving-endpoints get wealth-copilot-agent` — state = `READY` |
| 5 | Payload logging | `SELECT count(*) FROM workspace.wealth_copilot_poc.wealth_copilot_gateway_request_response` |
| 6 | API health | `curl https://wealth-copilot-api-7474648197140597.aws.databricksapps.com/health` |
| 7 | Streamlit UI | Open browser → ask *"What is the drift for client EJ-00001?"* |
| 8 | Drift job | `databricks jobs list --name "Wealth Co-Pilot"` — verify scheduled |
| 9 | Evaluation | Check MLflow experiment UI for scorer results |

---

## Quick Reference — Cost Management

```bash
export DATABRICKS_CONFIG_PROFILE="nitesh.sharma@live.com"

# STOP all resources (save costs when not in use)
databricks serving-endpoints delete wealth-copilot-agent --profile "$DATABRICKS_CONFIG_PROFILE"
curl -s -X DELETE "https://dbc-e2a69527-11c2.cloud.databricks.com/api/2.0/vector-search/endpoints/wealth-copilot-vs-endpoint" \
  -H "Authorization: Bearer $(databricks auth token --host https://dbc-e2a69527-11c2.cloud.databricks.com --profile "$DATABRICKS_CONFIG_PROFILE" | python3 -c 'import sys,json; print(json.load(sys.stdin)[\"access_token\"])')"
databricks apps stop wealth-copilot-api --profile "$DATABRICKS_CONFIG_PROFILE"
databricks apps stop wealth-copilot-ui --profile "$DATABRICKS_CONFIG_PROFILE"

# RESTART — see README.md § "Cost Optimization — Stop & Restart Resources"
```
