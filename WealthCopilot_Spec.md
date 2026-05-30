# WealthCopilot_Spec.md

This specification file provides the **technical boundaries and configuration guidelines** required for the AI coding assistant to develop the **Intelligent Wealth Co-Pilot** project accurately.

---

## 1. Project Overview

| Attribute | Value |
|-----------|--------|
| **Name** | Intelligent Wealth Co-Pilot POC |
| **Target frameworks** | Python 3.11+, PySpark, FastAPI, Streamlit/React, LangGraph / OpenAI SDK |
| **Databricks ecosystem** | Mosaic AI Agent Bricks, Unity Catalog, Unity AI Gateway, Lakeflow Jobs, Databricks Apps, MLflow 3 |

---

## 2. Infrastructure & Environment Setup

### Catalog & schema

All data and models **must** be isolated within the **`wealth_copilot_poc`** schema in Unity Catalog.

- Default catalog: `main` (override via `UNITY_CATALOG_NAME`).
- Full object prefix: `{catalog}.wealth_copilot_poc.*`

### Package management

- Use **uv** for local dependency management to ensure compatibility with **Databricks Apps** requirements.
- Entry script: `scripts/setup_local_env.sh`

### Governance config

- Configure **Unity AI Gateway** spend controls (account budgets / service policies) to enforce a strict **AI spend budget (e.g. $50/user)** to prevent budget overruns during testing.
- Enable **payload logging** to an inference table in `wealth_copilot_poc` for compliance (see §6).
- Implementation: `infrastructure/provision_unity_catalog_and_ai_governance.py`

---

## 3. Data Model & Pipelining

### Medallion architecture

| Layer | Contents |
|-------|----------|
| **Bronze** | Raw JSON dumps of market data; unstructured PDFs of prospectuses |
| **Silver** | Cleaned historical pricing data; chunked text documents |
| **Gold** | Curated Delta tables for advisor workflows |

### Gold tables (Delta)

| Table | Purpose |
|-------|---------|
| `client_risk_profiles` | Client risk attributes and limits |
| `portfolio_drift_status` | Drift vs. model portfolio; input to orchestration |

### Vector Search

- Create a **Mosaic AI Vector Search** endpoint that syncs with Silver chunked tables.
- Index name: **`prospectus_vector_index`**
- Implementation: `vector_search/prospectus_vector_search.py` (SDK provisioner)
- CLI: `uv run python -m vector_search.run_provision`
- Silver source: `silver_prospectus_chunks` (mutual fund prospectus chunks)

### Code layout

```
pipelines/rebalancing/  # Step 1 — EJ 65/35 portfolios + 5pp drift (PySpark + SDK)
pipelines/bronze/       # Raw ingest (JSON, PDFs)
pipelines/silver/       # Cleansing + chunking
pipelines/gold/         # Delta DDL + transforms
```

---

## 4. Agentic Logic & Tooling

### Supervisor Agent (hard requirement)

The core **Supervisor Agent** **MUST** be wrapped using the **`mlflow.genai` / `mlflow.pyfunc.ResponsesAgent`** interface.

- Required for deployment compatibility with **MLflow Tracing** and the **Databricks Review App**.
- Implementation: `agents/supervisor/supervisor_agent.py`
- Optional LangGraph graph: `agents/supervisor/langgraph_workflow.py`

### Code Interpreter tool

- Primary mode: **Local sandboxed execution** via `exec()` with captured stdout.
  Runs in the Model Serving container with access to `math` and standard library.
- Fallback: If available, delegates to **`system.ai.python_exec`** Unity Catalog function.
- Registration notes: `tools/README.md`

### SQL Query tool (execute_sql)

- A dedicated **execute_sql** tool enables the agent to query Unity Catalog Gold tables
  directly via the SQL Statement Execution API.
- Available tables: `gold_ej_portfolio_summary`, `client_risk_profiles`, `portfolio_drift_status`.
- Uses `DATABRICKS_WAREHOUSE_ID` for serverless SQL execution.
- Implementation: `tools/python_exec_tool.py` (contains both `python_exec` and `execute_sql`)

### External MCP server (OMS mock)

- Register an external **Order Management System (OMS) mock** via **Model Context Protocol (MCP)** in Unity Catalog.
- Use **managed OAuth** so credentials are **not** exposed to the agent.
- Scaffold: `tools/mcp_oms/README.md`

---

## 5. Applications (Databricks Apps)

| App | Framework | Path |
|-----|-----------|------|
| API | FastAPI | `apps/api/` |
| UI (POC) | Streamlit | `apps/ui/` |
| UI (future) | React | `apps/web/` |

API routes **must** remain under `/api/*` for Databricks Apps OAuth token passthrough.

### UI Requirements

- The Streamlit UI must provide a **visually appealing** experience with:
  - Custom CSS styling (gradient headers, card-based layout)
  - **Suggested questions** sidebar with pre-configured client IDs for quick access
  - **Client context selector** (dropdown with risk profile info)
  - **Tool call visibility** — show which agent tools are invoked during processing
  - **Chat history** — conversational interface with message persistence
  - **Processing status** — real-time feedback showing agent activity and tool calls
- The API response includes `tools_used` metadata for UI display.

### API Response Schema

The `/api/v1/copilot/query` endpoint returns:
```json
{
  "answer": "string",
  "sources": ["string"],
  "tools_used": [{"icon": "🔍", "label": "Prospectus Search", "tool": "search_prospectus"}]
}
```

---

## 6. Monitoring & Orchestration

### Orchestration engine

- Define jobs using **Lakeflow Jobs YAML** (Databricks Asset Bundle resources)—**not** legacy Airflow.
- Job: scan `portfolio_drift_status` on a schedule.
- Config: `resources/jobs/portfolio_drift_scan.job.yml`

### Agent evaluation (MLflow 3)

- Use **MLflow 3** (`mlflow >= 3.1` SDK).
- The evaluation script **MUST** explicitly specify built-in LLM judges in the **`scorers`** parameter:
  - `RelevanceToQuery`
  - `RetrievalRelevance`
  - `Safety`
- Implementation: `evaluation/evaluate_supervisor_agent.py`

### Payload logging

- Enable **Unity AI Gateway payload logging** to capture all LLM interactions and MCP actions into an **inference table** for compliance.
- Configured via `AiGatewayInferenceTableConfig` in provisioning and serving endpoint setup.

---

## 7. Repository map (authoritative)

```
wealth-copilot/
├── WealthCopilot_Spec.md          # This file
├── scripts/setup_local_env.sh
├── infrastructure/                # UC schema + AI Gateway governance
├── pipelines/{bronze,silver,gold}/
├── vector_search/                 # prospectus_vector_index
├── agents/supervisor/             # ResponsesAgent (required)
├── tools/                         # UC tools + MCP OMS
├── evaluation/                    # MLflow 3 judges
├── resources/jobs/                # Lakeflow Jobs YAML
├── apps/{api,ui,web}/
├── databricks.yml                 # Asset bundle root
└── pyproject.toml                 # uv dependencies
```

---

## 8. Out of scope for POC (do not implement unless asked)

- Production React UI (scaffold only under `apps/web/`)
- Real OMS integration (mock MCP only)
- Hard spend caps that block inference (budgets are alert-only today)
