<!-- ═══════════════════════════════════════════════════════════════════ -->
<!-- README.md — Intelligent Wealth Co-Pilot                            -->
<!-- Last updated: 23 Jul 2026                                          -->
<!-- ═══════════════════════════════════════════════════════════════════ -->

<div align="center">

# 💼 Intelligent Wealth Co-Pilot

**A Governed AI Agent for Financial Advisors on the Databricks Data Intelligence Platform**

[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Databricks](https://img.shields.io/badge/Databricks-Serverless-FF3621?logo=databricks&logoColor=white)](https://databricks.com/)
[![MLflow 3](https://img.shields.io/badge/MLflow-3.x-0194E2?logo=mlflow&logoColor=white)](https://mlflow.org/)
[![Unity Catalog](https://img.shields.io/badge/Unity_Catalog-Governed-7B1FA2)](https://docs.databricks.com/en/data-governance/unity-catalog/index.html)
[![License](https://img.shields.io/badge/License-Internal-gray)]()

---

*Medallion Pipelines · Mosaic AI Vector Search · MLflow 3 ResponsesAgent · Unity AI Gateway · Databricks Apps*

</div>

---

## 📑 Table of Contents

- [Overview](#-overview)
- [Architecture](#-architecture)
- [Demo materials](#-demo-materials)
- [Request/Response Flow — Technical Architecture](#-requestresponse-flow--technical-architecture)
- [Live Deployment](#-live-deployment)
- [Sample Questions & Expected Responses](#-sample-questions--expected-responses)
- [Deployment Steps Executed](#-deployment-steps-executed)
- [Step 0 — Unity Catalog Provisioning](#-step-0--unity-catalog-provisioning)
- [Step 1 — Medallion Pipeline](#-step-1--medallion-pipeline-portfolio-rebalancing)
- [Step 2a — Prospectus Ingestion](#-step-2a--prospectus-ingestion-bronze--silver)
- [Step 2b — Vector Search Provisioning](#-step-2b--vector-search-provisioning)
- [Step 3 — Agent Deployment](#-step-3--agent-deployment)
- [All Tables Created](#-all-tables-created)
- [Vector Search Index](#-vector-search-index)
- [Databricks Jobs](#-databricks-jobs)
- [Agent Tools](#-agent-tools)
- [Applications](#-applications)
- [Evaluation & Monitoring](#-evaluation--monitoring)
- [Repository Structure](#-repository-structure)
- [File Reference](#-file-reference)
- [Configuration Reference](#-configuration-reference)
- [Quick Start](#-quick-start)
- [Authentication](#-authentication)
- [Cost Optimization — Stop & Restart Resources](#-cost-optimization--stop--restart-resources)

---

## 🌟 Overview

The **Intelligent Wealth Co-Pilot** is a production-grade Databricks POC that empowers financial advisors with governed AI-driven wealth insights. Built on a leading investment management firm's **65/35 equity/fixed-income** model portfolio framework, it:

- 🏗️ **Ingests & transforms** market data and prospectus documents through a medallion (Bronze → Silver → Gold) architecture
- 🔍 **Indexes** mutual fund prospectuses into Mosaic AI Vector Search for semantic retrieval
- 🤖 **Deploys** a Supervisor Agent (MLflow 3 `ResponsesAgent`) that orchestrates tool calls — vector search, code execution, and OMS trade proposals
- 🛡️ **Governs** everything through Unity Catalog (data, models, functions) and Unity AI Gateway (spend controls, payload logging)
- 📊 **Evaluates** agent quality with MLflow 3 LLM judges (Relevance, Retrieval, Safety)

> **📄 Authoritative Spec:** [WealthCopilot_Spec.md](WealthCopilot_Spec.md)

### New Workspace Status (23 Jul 2026)

This repository was migrated and validated in a fresh Databricks workspace.

- ✅ `WC-01` Infrastructure provisioning completed
- ✅ `WC-02` Medallion pipeline completed
- ✅ `WC-03` Data ingest completed
- ✅ `WC-04` Vector Search provisioning completed
- ✅ `WC-05` Agent deployment completed
- ✅ `WC-06` Portfolio drift scan completed

Key migration updates:

- Bundle catalog default set to `workspace`
- Workspace SQL warehouse ID updated to `4e6d9aa33e2d3195`
- Vector Search provisioning notebook switched to fully inline REST payloads to avoid SDK runtime mismatch issues
- Drift scan job updated to a notebook task (instead of workspace-specific saved SQL `query_id`)

---

## 🏛️ Architecture

End-to-end view of the Intelligent Wealth Co-Pilot on the Databricks Data Intelligence Platform:

```mermaid
graph TD
    classDef external fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    classDef storage fill:#fff3e0,stroke:#ef6c00,stroke-width:1px,color:#e65100
    classDef govern fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px,color:#4a148c
    classDef agentic fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    classDef ops fill:#fce4ec,stroke:#c2185b,stroke-width:1px,color:#880e4f
    classDef person fill:#fffde7,stroke:#f9a825,stroke-width:2px,color:#f57f17

    subgraph EXT["External Data Sources"]
        direction LR
        Market[Market Data]
        CRM[CRM Feeds]
        Docs[Prospectus Docs]
    end

    subgraph SYS["External Systems"]
        OMS[Order Management System]
    end

    subgraph ADB["Azure Databricks Data Intelligence Platform"]

        subgraph DATA["Data & Storage Foundation"]
            direction TB
            ADLS[(ADLS Gen2)]
            Bronze[Bronze<br/>Raw JSON & PDFs]
            Silver[Silver<br/>Pricing & Chunks]
            Gold[Gold<br/>Risk & Drift Tables]
            VectorSearch[Vector Search<br/>prospectus_vector_index]
        end

        subgraph ORCH["Orchestration & Central Governance"]
            direction LR
            Lakeflow[Lakeflow Jobs]
            UC["Unity Catalog<br/>Metadata · Permissions · Policies"]
        end

        subgraph AGENT["Agentic Intelligence Layer"]
            direction TB
            Gateway["Unity AI Gateway<br/>Guardrails · Payload Logging · $50/user budget"]
            Supervisor[Supervisor Agent<br/>mlflow ResponsesAgent]

            subgraph TOOLS["Agentic Tools"]
                direction LR
                Knowledge[Vector Search<br/>Retriever]
                SQLTool["SQL Exec<br/>Gold Table Queries"]
                CodeTool["Python Exec<br/>Fractional Math"]
                MCP[MCP · OMS<br/>Trade Proposal]
            end
        end

        subgraph EVAL["Evaluation, Monitoring & Deployment"]
            direction LR
            MLflow["MLflow 3<br/>Judges & Traces"]
            Apps["Databricks Apps<br/>FastAPI + Streamlit"]
        end
    end

    Advisor([💼 Financial Advisor])

    Market --> Bronze
    CRM --> Bronze
    Docs --> Bronze
    Bronze -->|Ingest pipelines| Silver
    Silver -->|Refinement| Gold
    Silver -->|Embeddings sync| VectorSearch
    ADLS -.->|Delta storage| Gold

    Lakeflow -->|Monitors drift · schedules| Gold
    Lakeflow -->|Triggers workflows| Apps

    Advisor <-->|Natural language| Apps
    Apps <-->|API traffic| Gateway
    Gateway <-->|Governed inference| Supervisor

    Supervisor <-->|Prospectus RAG| Knowledge
    Supervisor <-->|Gold table queries| SQLTool
    Supervisor <-->|Fractional share math| CodeTool
    Supervisor <-->|Trade proposal| MCP

    Knowledge <-->|Retrieval| VectorSearch
    SQLTool <-->|SQL execution| Gold
    CodeTool <-->|Local exec| CodeTool

    UC -.->|Data access| Gold
    UC -.->|AI policies & spend| Gateway
    UC -.->|Tool & MCP grants| MCP

    MCP <-->|Proposed rebalancing trade| OMS
    MLflow -.->|RelevanceToQuery · RetrievalRelevance · Safety| Supervisor

    class Market,CRM,Docs,OMS external
    class ADLS,Bronze,Silver,Gold,VectorSearch storage
    class Lakeflow,UC govern
    class Gateway,Supervisor,Knowledge,SQLTool,CodeTool,MCP agentic
    class MLflow,Apps ops
    class Advisor person
```

| Arrow Style | Meaning |
|:---:|---|
| **Solid →** | Data, queries, and runtime traffic |
| **Dotted ⇢** | Governance, storage backing, and offline evaluation |

---

## 🎤 Demo materials

| Doc | Purpose |
|-----|---------|
| [DEMO_SLIDES.md](DEMO_SLIDES.md) | Slide deck (Marp / PowerPoint paste) — Enterprise AI on Databricks |
| [DEMO.md](DEMO.md) | End-to-end deploy & demo runbook |
| [PRE_DEMO_CHECKLIST.md](PRE_DEMO_CHECKLIST.md) | Smoke checks before you present |

---

## 🔀 Request/Response Flow — Technical Architecture

The following diagram shows the **complete request lifecycle** from the Streamlit UI through to tool execution and back, with all technology components and their interactions:

```mermaid
sequenceDiagram
    autonumber
    participant UI as 🖥️ Streamlit UI<br/>(Databricks App)
    participant API as ⚡ FastAPI Backend<br/>(Databricks App)
    participant EP as 🌐 Model Serving<br/>Endpoint
    participant Agent as 🤖 Supervisor Agent<br/>(MLflow ResponsesAgent)
    participant LLM as 🧠 Llama 3.3 70B<br/>(AI Gateway)
    participant VS as 🔍 Vector Search<br/>(Mosaic AI)
    participant SQL as 📊 SQL Warehouse<br/>(Serverless)
    participant OMS as 📋 OMS Mock<br/>(MCP Tool)

    Note over UI,OMS: 🔐 All traffic authenticated via OAuth / Service Principal

    UI->>+API: POST /api/v1/copilot/query<br/>{"question": "...", "client_id": "EJ-00001"}
    Note right of UI: Bearer token via<br/>x-forwarded-access-token

    API->>API: Resolve service principal token<br/>Config().authenticate()
    API->>+EP: POST /serving-endpoints/wealth-copilot-agent/invocations<br/>{"input": [{"role":"user","content":"..."}]}
    Note right of API: Bearer SP token

    EP->>+Agent: ResponsesAgentRequest<br/>(MLflow Message objects)
    Agent->>Agent: _build_chat_messages()<br/>Convert Messages → OpenAI format

    loop Tool-Calling Loop (max 10 iterations)
        Agent->>+LLM: chat.completions.create()<br/>system + user messages + tool schemas
        LLM-->>-Agent: function_call or text response

        alt Tool: search_prospectus
            Agent->>+VS: similarity_search(query, num_results=5)
            VS-->>-Agent: [{chunk_id, chunk_text, fund_name, score}]
        else Tool: execute_sql
            Agent->>+SQL: SQL Statement Execution API<br/>SELECT from Gold tables
            SQL-->>-Agent: {columns, data: [{...}]}
        else Tool: python_exec
            Agent->>Agent: Local sandboxed exec()<br/>with captured stdout
        else Tool: propose_rebalancing_trade
            Agent->>+OMS: propose_trade(client_id, portfolio_id, trades)
            OMS-->>-Agent: {order_id, status, compliance_check, legs}
        end

        Agent->>Agent: Append tool result to messages
    end

    Agent-->>-EP: ResponsesAgentResponse<br/>{output: [...messages...]}
    EP-->>-API: JSON response
    API->>API: _extract_answer() + _extract_tools_used()<br/>Parse output_text and tool metadata
    API-->>-UI: {"answer": "...", "sources": [...], "tools_used": [...]}
    UI->>UI: Display in chat with tool badges
```

### 🧩 Technology Stack Summary

| Layer | Technology | Purpose |
|:-----:|-----------|---------|
| **Frontend** | Streamlit 1.38+ | Chat-style advisor interface |
| **Backend API** | FastAPI + Uvicorn | REST proxy with auth handling |
| **Hosting** | Databricks Apps | Managed containers with OAuth |
| **Serving** | Databricks Model Serving | Scalable endpoint (serverless) |
| **Agent Framework** | MLflow 3 ResponsesAgent | Tool-calling orchestration |
| **LLM** | Meta Llama 3.3 70B Instruct | Via Unity AI Gateway |
| **Vector Search** | Mosaic AI Vector Search | Semantic prospectus retrieval |
| **Embeddings** | `databricks-gte-large-en` | Managed embedding model |
| **SQL Compute** | Serverless SQL Warehouse | Gold table queries (execute_sql) |
| **Python Exec** | Local sandboxed exec() | Fractional share math, calculations |
| **Data** | Delta Lake + Unity Catalog | Governed medallion tables |
| **Governance** | Unity AI Gateway | Spend controls, payload logging |
| **CI/CD** | Databricks Asset Bundles | Infrastructure-as-code |
| **Evaluation** | MLflow 3 LLM Judges | Quality & safety scoring |

---

## 🌐 Live Deployment

### 📍 Application URLs

| Application | URL | Status |
|-------------|-----|:------:|
| **Streamlit UI** | [`https://wealth-copilot-ui-7474648197140597.aws.databricksapps.com`](https://wealth-copilot-ui-7474648197140597.aws.databricksapps.com) | ✅ Running |

> Note (new workspace): Databricks Apps may not exist yet in a fresh workspace.
> If `databricks apps list` is empty, run local API/UI first (Quick Start), then deploy Apps when ready.
| **FastAPI Backend** | [`https://wealth-copilot-api-7474648197140597.aws.databricksapps.com`](https://wealth-copilot-api-7474648197140597.aws.databricksapps.com) | ✅ Running |
| **API Docs (Swagger)** | [`https://wealth-copilot-api-7474648197140597.aws.databricksapps.com/docs`](https://wealth-copilot-api-7474648197140597.aws.databricksapps.com/docs) | ✅ Running |
| **Agent Endpoint** | `wealth-copilot-agent` (Model Serving) | ✅ READY |

### 🔑 Databricks Workspace

| Property | Value |
|----------|-------|
| **Workspace URL** | `https://dbc-e2a69527-11c2.cloud.databricks.com` |
| **Cloud** | AWS (Serverless-only) |
| **Catalog** | `workspace` |
| **Schema** | `wealth_copilot_poc` |
| **SQL Warehouse** | `6bbd40e99a6f394c` (Serverless Starter Warehouse) |
| **Repos Path** | `/Repos/nitesh.sharma@live.com/wealth-copilot` |
| **GitHub** | [`github.com/Nits02/wealth-copilot`](https://github.com/Nits02/wealth-copilot) |

### 📊 Databricks App Details

| App | App ID | Service Principal | Auth |
|-----|--------|-------------------|------|
| `wealth-copilot-api` | `a036e75d` | System-managed | SP token for endpoint calls |
| `wealth-copilot-ui` | `9c7da193` | System-managed | OBO token forwarded to API |

---

## 💬 Sample Questions & Expected Responses

Use these questions in the Streamlit UI or via the API to verify the system is working end-to-end.

### 🔍 Prospectus Search (Vector Search Tool)

| # | Question | Expected Behavior |
|:-:|----------|-------------------|
| 1 | *"What are the risk factors for the EJ Large Cap Index Fund?"* | Agent calls `search_prospectus` → retrieves prospectus chunks for EJ-LCAP → synthesizes answer from retrieved text |
| 2 | *"Tell me about the EJ Core Bond Fund investment objectives"* | Agent searches for bond fund prospectus → returns relevant chunks about EJ-IBOND |
| 3 | *"Compare the EJ Large Cap Index Fund with the Balanced 65/35 Portfolio Fund"* | Agent makes multiple `search_prospectus` calls → retrieves info on both funds → provides comparison |

**Example API Request:**
```bash
curl -X POST "https://wealth-copilot-api-7474648197140597.aws.databricksapps.com/api/v1/copilot/query" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the risk factors for the EJ Large Cap Index Fund?", "client_id": "EJ-00001"}'
```

**Example Response:**
```json
{
  "answer": "The search results from the EJ Large Cap Index Fund prospectus indicate that the fund covers investment objectives, risks, fees, and performance history. To understand the specific risk factors, I recommend reviewing the full prospectus document or consulting with a financial advisor.",
  "sources": ["workspace.wealth_copilot_poc", "wealth-copilot-agent"]
}
```

### 📊 Portfolio Drift Analysis (Python Exec Tool)

| # | Question | Expected Behavior |
|:-:|----------|-------------------|
| 4 | *"Show me the portfolio drift for client EJ-00001"* | Agent calls `python_exec` to query `gold_ej_portfolio_summary` → calculates drift vs 65/35 target |
| 5 | *"Which clients have portfolio drift exceeding the 5% threshold?"* | Agent executes SQL against `portfolio_drift_status` → lists flagged clients |
| 6 | *"What is the current equity allocation for client EJ-00002?"* | Agent queries holdings data → returns actual vs target allocation |

**Example Response:**
```json
{
  "answer": "Client EJ-00001 currently has an equity allocation of 66.67% against the 65% target, resulting in a drift of approximately 1.67 percentage points. This is within the 5pp alert threshold, so no rebalancing action is required at this time.",
  "sources": ["workspace.wealth_copilot_poc", "wealth-copilot-agent"]
}
```

### 📋 Trade Proposals (MCP OMS Tool)

| # | Question | Expected Behavior |
|:-:|----------|-------------------|
| 7 | *"Propose a rebalancing trade for client EJ-00001 to bring them back to 65/35 target"* | Agent calculates required trades → calls `propose_rebalancing_trade` → returns order with compliance check |
| 8 | *"Generate a sell order for $5000 of equity for client EJ-00002"* | Agent builds trade leg → submits via OMS → returns PROPOSED order |

**Example Response:**
```json
{
  "answer": "I've proposed a rebalancing trade for client EJ-00001:\n\n- Order ID: ORD-a1b2c3d4e5f6\n- Status: PROPOSED\n- Compliance Check: PASSED\n- Action: SELL $8,335 equity to restore 65/35 balance\n\nThe trade requires advisor approval before execution.",
  "sources": ["workspace.wealth_copilot_poc", "wealth-copilot-agent"]
}
```

### 🔄 Multi-Tool Orchestration

| # | Question | Expected Behavior |
|:-:|----------|-------------------|
| 9 | *"Review client EJ-00001's portfolio and suggest if rebalancing is needed based on the prospectus guidelines"* | Agent chains: `execute_sql` (get drift) → `search_prospectus` (get fund guidelines) → synthesizes recommendation |
| 10 | *"What is the risk tolerance for client EJ-00003 and does their current allocation match?"* | Agent queries `client_risk_profiles` → checks actual allocation → provides analysis |

### 🏛️ Approved Instrument Queries (execute_sql Tool)

| # | Question | Expected Behavior |
|:-:|----------|-------------------|
| 11 | *"What are the approved low-risk fixed income funds with yields above 3%?"* | Agent queries `approved_instrument_catalog` → filters by `risk_rating='Low'` and `asset_class='FIXED_INCOME'` and `current_yield_pct > 3` |
| 12 | *"Show me all approved funds with expense ratios below 0.20%"* | Agent queries `approved_instrument_catalog` → filters by `expense_ratio_pct < 0.20` → returns EJ-TSM, EJ-SP500, EJ-TIPS, EJ-MM |
| 13 | *"Which approved equity funds have the highest current yield?"* | Agent queries `approved_instrument_catalog WHERE asset_class='EQUITY' ORDER BY current_yield_pct DESC` |

### 👤 Available Test Clients

| Client ID | Risk Tolerance | Max Equity | Model Portfolio |
|-----------|---------------|:----------:|-----------------|
| `EJ-00001` | Moderate | 65% | EJ-MODEL-6535 |
| `EJ-00002` | Aggressive | 80% | EJ-MODEL-6535 |
| `EJ-00003` | Conservative | 50% | EJ-MODEL-6535 |

> **Note:** All 25 synthetic clients follow the firm's 65/35 model portfolio with a simulated +5pp equity market drift.

---

## ✅ Deployment Steps Executed

All steps have been successfully deployed to Databricks (serverless-only workspace):

| Step | Description | Status | Key Output |
|:----:|-------------|:------:|------------|
| **0** | Unity Catalog schema provisioning | ✅ Done | `workspace.wealth_copilot_poc` schema |
| **1** | Medallion pipeline (portfolio rebalancing) | ✅ Done | 9 Delta tables (Bronze/Silver/Gold) |
| **2a** | Bronze prospectus ingestion + Silver chunking | ✅ Done | 25 docs ingested, 25 chunks with CDF |
| **2b** | Vector Search endpoint + Delta Sync index | ✅ Done | Endpoint ONLINE, index ONLINE (25 rows) |
| **3** | Agent deployment (MLflow + Model Serving) | ✅ Done | Model registered (v9), endpoint READY |
| **4** | Databricks Apps (API + UI) | ✅ Done | FastAPI + Streamlit live on `*.databricksapps.com` |
| **5** | End-to-end wiring & testing | ✅ Done | Agent responds to questions via UI |

> **Workspace:** `https://dbc-e2a69527-11c2.cloud.databricks.com`
> **Catalog:** `workspace` &nbsp;|&nbsp; **Schema:** `wealth_copilot_poc`
> **SQL Warehouse:** `6bbd40e99a6f394c` (Serverless Starter Warehouse)

---

## 🏗️ Step 0 — Unity Catalog Provisioning

**What it does:** Creates the Unity Catalog schema and configures AI Gateway spend budgets.

```
📂 workspace (catalog — MANAGED_CATALOG)
└── 📁 wealth_copilot_poc (schema)
    ├── 📊 All Delta tables (Steps 1, 2a)
    ├── 🔍 Vector Search index (Step 2b)
    └── 🤖 Registered ML model (Step 3)
```

**Code files involved:**

| File | Purpose |
|------|---------|
| [infrastructure/provision_unity_catalog_and_ai_governance.py](infrastructure/provision_unity_catalog_and_ai_governance.py) | Creates UC schema, configures AI Gateway budget ($50/user), sets up inference logging |

**Key functions:**
- `ensure_schema()` — Creates `wealth_copilot_poc` schema if it doesn't exist
- `create_unity_ai_gateway_spend_service_policy()` — Per-user $50/month spend budget
- `configure_baseline_ai_gateway_endpoint()` — Inference table logging with project tags

---

## 🔄 Step 1 — Medallion Pipeline (Portfolio Rebalancing)

**What it does:** Generates synthetic portfolio data for an investment management firm, simulates a 5pp equity market drift, and writes governed Delta tables across the Bronze → Silver → Gold medallion architecture.

### 📐 Model Portfolio Parameters

| Parameter | Value |
|-----------|-------|
| 🏦 Firm | Investment Management Firm |
| 📊 Model Portfolio ID | `EJ-MODEL-6535` |
| 📈 Target Equity | **65%** |
| 📉 Target Fixed Income | **35%** |
| 💥 Simulated Drift | **+5 pp** equity appreciation |
| ⚠️ Alert Threshold | **5 pp** |
| 👤 Dummy Clients | 25 |
| 💰 Base AUM per Client | $500,000 |

### 🥉 Bronze Layer — Raw Ingestion

| Table | Description | Key Columns |
|-------|-------------|-------------|
| `bronze_ej_crm_feed` | Client master records (JSON payload) | `client_id`, `payload_json`, `ingested_at`, `source_system`, `ingest_date` |
| `bronze_ej_position_feed` | Custodian positions (pre/post drift) | `client_id`, `portfolio_id`, `security_id`, `asset_class`, `market_value_usd`, `snapshot_phase`, `ingested_at` |
| `bronze_ej_market_shock_feed` | Market event payload | `payload_json`, `ingested_at`, `source_system` |

### 🥈 Silver Layer — Cleansed & Enriched

| Table | Description | Key Columns |
|-------|-------------|-------------|
| `silver_ej_holdings` | Holdings with pre/post-drift weights | `client_id`, `portfolio_id`, `security_id`, `asset_class`, `market_value_usd`, `weight_pct`, `snapshot_phase` |
| `silver_ej_allocation_snapshots` | Portfolio-level equity/FI percentages | `client_id`, `portfolio_id`, `snapshot_phase`, `target_equity_pct`, `target_fixed_income_pct`, `equity_pct`, `fixed_income_pct`, `equity_drift_pp` |

### 🥇 Gold Layer — Business-Ready

| Table | Description | Key Columns |
|-------|-------------|-------------|
| `gold_ej_portfolio_summary` | Advisor-ready dashboard view | `client_id`, `portfolio_id`, `actual_equity_pct`, `actual_fixed_income_pct`, `equity_drift_pp`, `simulated_market_drift_pp`, `as_of_timestamp` |
| `client_risk_profiles` | Client risk governance table | `client_id`, `risk_tolerance` (Conservative/Moderate/Aggressive), `max_equity_pct`, `model_portfolio_id` |
| `portfolio_drift_status` | Drift alert flags for Lakeflow | `client_id`, `portfolio_id`, `drift_pct`, `drift_threshold_pct`, `is_alert`, `checked_at` |
| `approved_instrument_catalog` | Firm-approved instruments with fees & yields | `instrument_id`, `instrument_name`, `instrument_type`, `asset_class`, `sub_category`, `expense_ratio_pct`, `current_yield_pct`, `risk_rating`, `is_active` |

**Code files involved:**

| File | Purpose |
|------|---------|
| [pipelines/rebalancing/medallion_pipeline.py](pipelines/rebalancing/medallion_pipeline.py) | 🔧 Core pipeline: `PortfolioDriftMedallionPipeline` class with `build_bronze()`, `build_silver()`, `build_gold()` |
| [pipelines/rebalancing/config.py](pipelines/rebalancing/config.py) | ⚙️ `PipelineConfig` dataclass (portfolio targets, drift params, client count) |
| [pipelines/rebalancing/unity_catalog.py](pipelines/rebalancing/unity_catalog.py) | 🔐 UC schema creation with `ensure_schema()` (handles `BadRequest`, `ResourceAlreadyExists`, `ResourceConflict`) |
| [pipelines/rebalancing/run_pipeline.py](pipelines/rebalancing/run_pipeline.py) | 🚀 CLI entrypoint with `--catalog`, `--schema`, `--num-clients`, `--drift-pp`, `--dry-run` |
| [pipelines/rebalancing/notebooks/run_portfolio_drift_pipeline.py](pipelines/rebalancing/notebooks/run_portfolio_drift_pipeline.py) | 📓 Databricks notebook wrapper with widget parameters |
| [pipelines/rebalancing/ddl/medallion_tables.sql](pipelines/rebalancing/ddl/medallion_tables.sql) | 📝 Reference DDL for all Bronze/Silver/Gold tables |
| [pipelines/gold/ddl_client_risk_profiles.sql](pipelines/gold/ddl_client_risk_profiles.sql) | 📝 Gold DDL for client risk profiles |
| [pipelines/gold/ddl_portfolio_drift_status.sql](pipelines/gold/ddl_portfolio_drift_status.sql) | 📝 Gold DDL for portfolio drift status |
| [pipelines/gold/ddl_approved_instrument_catalog.sql](pipelines/gold/ddl_approved_instrument_catalog.sql) | 📝 Gold DDL for approved instrument catalog |
| [pipelines/gold/scan_portfolio_drift.sql](pipelines/gold/scan_portfolio_drift.sql) | 🔄 Lakeflow SQL task — MERGE to flag drift alerts |

### 📊 Pipeline Flow

```mermaid
flowchart LR
    subgraph Bronze["🥉 Bronze"]
        B1[CRM Feed]
        B2[Position Feed]
        B3[Market Shock Feed]
    end

    subgraph Silver["🥈 Silver"]
        S1[Holdings<br/>pre/post weights]
        S2[Allocation Snapshots<br/>equity/FI %]
    end

    subgraph Gold["🥇 Gold"]
        G1[Portfolio Summary]
        G2[Risk Profiles]
        G3[Drift Status]
        G4[Approved Instruments]
    end

    B1 & B2 --> S1
    B2 & B3 --> S2
    S1 & S2 --> G1
    B1 --> G2
    S2 --> G3

    style Bronze fill:#FFF3E0
    style Silver fill:#E3F2FD
    style Gold fill:#FFF9C4
```

---

## 📄 Step 2a — Prospectus Ingestion (Bronze & Silver)

**What it does:** Ingests mutual fund prospectus documents into Bronze, then chunks and enriches them in Silver with metadata for Vector Search indexing.

### 📚 Funds Ingested (25 Documents)

The prospectus pipeline ingests **25 mutual fund prospectuses** spanning diverse asset classes:

| Category | Fund Symbols | Count |
|----------|-------------|:-----:|
| Large/Mid/Small Cap Equity | `EJ-LCAP`, `EJ-SMCAP`, `EJ-MIDV`, `EJ-TSM`, `EJ-SP500` | 5 |
| Sector Funds | `EJ-TECH`, `EJ-HLTH`, `EJ-ENGY` | 3 |
| Fixed Income | `EJ-IBOND`, `EJ-HY`, `EJ-GOVT`, `EJ-MUNI`, `EJ-STB`, `EJ-TIPS` | 6 |
| Balanced & Allocation | `EJ-BAL65`, `EJ-GLOB`, `EJ-CONS`, `EJ-TD35` | 4 |
| International & EM | `EJ-INTL`, `EJ-EM` | 2 |
| Specialty | `EJ-DIVI`, `EJ-REIT`, `EJ-ESG`, `EJ-AGGR`, `EJ-MM` | 5 |

Each fund has **unique prospectus text** covering investment objectives, risk factors, expense ratios, yields, and performance history.

### Tables Created

| Layer | Table | Description | Key Columns |
|:-----:|-------|-------------|-------------|
| 🥉 | `bronze_prospectus_documents` | Raw prospectus PDFs/text | `document_id`, `file_name`, `raw_bytes`, `ingested_at` |
| 🥈 | `silver_prospectus_chunks` | Chunked text with metadata (CDF enabled) | `document_id`, `chunk_id`, `fund_symbol`, `fund_name`, `share_class`, `chunk_text`, `ingested_at` |

> ⚡ **Delta Change Data Feed (CDF)** is enabled on `silver_prospectus_chunks` to support Vector Search Delta Sync.

**Code files involved:**

| File | Purpose |
|------|---------|
| [pipelines/bronze/ingest_prospectus_pdfs.py](pipelines/bronze/ingest_prospectus_pdfs.py) | 📥 Notebook: stores 25 raw prospectus docs with explicit `StructType` schema |
| [pipelines/silver/chunk_prospectus_documents.py](pipelines/silver/chunk_prospectus_documents.py) | ✂️ Notebook: chunks text (512 chars), joins 25 fund metadata entries with unique prospectus text, enables CDF |
| [pipelines/silver/ddl_silver_prospectus_chunks.sql](pipelines/silver/ddl_silver_prospectus_chunks.sql) | 📝 Reference DDL for Silver prospectus chunks |
| [pipelines/bronze/ingest_market_data.py](pipelines/bronze/ingest_market_data.py) | 📥 Notebook: raw market data JSON ingestion |
| [pipelines/silver/clean_historical_pricing.py](pipelines/silver/clean_historical_pricing.py) | 🧹 Notebook: clean market data → typed pricing history |

---

## 🔍 Step 2b — Vector Search Provisioning

**What it does:** Creates a Mosaic AI Vector Search endpoint and a Delta Sync index on `silver_prospectus_chunks` with managed embeddings for prospectus retrieval.

### 🔧 Vector Search Configuration

| Parameter | Value |
|-----------|-------|
| 🌐 Endpoint Name | `wealth-copilot-vs-endpoint` |
| 🗂️ Index Name | `workspace.wealth_copilot_poc.prospectus_vector_index` |
| 📊 Source Table | `workspace.wealth_copilot_poc.silver_prospectus_chunks` |
| 🔑 Primary Key | `chunk_id` |
| 📝 Embedding Column | `chunk_text` |
| 🧠 Embedding Model | `databricks-gte-large-en` |
| 🔄 Sync Mode | `TRIGGERED` |
| ✅ Status | **ONLINE** (25 rows indexed) |

### 📋 Metadata Columns Synced

`chunk_id` · `document_id` · `fund_symbol` · `fund_name` · `share_class` · `chunk_text` · `ingested_at`

**Code files involved:**

| File | Purpose |
|------|---------|
| [vector_search/config.py](vector_search/config.py) | ⚙️ `VectorSearchConfig` dataclass (endpoint, index, embedding settings) |
| [vector_search/prospectus_vector_search.py](vector_search/prospectus_vector_search.py) | 🔧 `ProspectusVectorSearchProvisioner` — creates endpoint, index, triggers sync, waits for ONLINE |
| [vector_search/run_provision.py](vector_search/run_provision.py) | 🚀 CLI entrypoint with `--wait-online`, `--query`, `--dry-run` |
| [vector_search/notebooks/provision_prospectus_vector_search.py](vector_search/notebooks/provision_prospectus_vector_search.py) | 📓 Databricks notebook wrapper with widget parameters |

### 🔄 Provisioning Flow

```mermaid
flowchart LR
    A["silver_prospectus_chunks<br/>(CDF enabled)"] -->|Delta Sync| B["Vector Search<br/>Endpoint"]
    B -->|Managed Embeddings<br/>databricks-gte-large-en| C["prospectus_vector_index<br/>✅ ONLINE"]
    C -->|Semantic Query| D["🤖 Supervisor Agent"]

    style A fill:#E3F2FD
    style B fill:#E8F5E9
    style C fill:#FFF9C4
    style D fill:#F3E5F5
```

---

## 🤖 Step 3 — Agent Deployment

**What it does:** Logs the Supervisor Agent as an MLflow model, registers it in Unity Catalog, deploys to a Model Serving endpoint, and runs a smoke test.

### 🧠 Supervisor Agent Architecture

```mermaid
flowchart TB
    User["💼 Financial Advisor"] -->|Question| Agent["🤖 WealthCopilotSupervisorAgent<br/>(ResponsesAgent)"]

    Agent -->|1. Prospectus RAG| T1["🔍 search_prospectus<br/>Vector Search Retriever"]
    Agent -->|2. Data Queries| T2["📊 execute_sql<br/>Gold Table Analytics"]
    Agent -->|3. Calculations| T3["🐍 python_exec<br/>Local Sandboxed Exec"]
    Agent -->|4. Trade Order| T4["📋 propose_rebalancing_trade<br/>MCP OMS Mock"]

    T1 -->|Results| Agent
    T2 -->|Results| Agent
    T3 -->|Results| Agent
    T4 -->|Results| Agent

    Agent -->|Response| User

    subgraph LLM["LLM Backend"]
        Gateway["Unity AI Gateway"]
        Model["Meta Llama 3.3 70B<br/>Instruct"]
        Gateway --> Model
    end

    Agent <-->|OpenAI SDK| Gateway

    style Agent fill:#E8F5E9,stroke:#2e7d32,stroke-width:2px
    style LLM fill:#F3E5F5
    style T1 fill:#E3F2FD
    style T2 fill:#E8F5E9
    style T3 fill:#FFF3E0
    style T4 fill:#FCE4EC
```

### 📦 Deployment Details

| Component | Value |
|-----------|-------|
| 🏷️ Registered Model | `workspace.wealth_copilot_poc.wealth_copilot_supervisor_agent` |
| 🏷️ Model Alias | `champion` |
| 🌐 Serving Endpoint | `wealth-copilot-agent` |
| 🧠 LLM Endpoint | `databricks-meta-llama-3-3-70b-instruct` |
| 🔄 Max Tool Iterations | 10 |
| 📦 Framework | MLflow 3 `ResponsesAgent` + OpenAI SDK |

### 🔐 Authentication Flow (Serverless)

The agent runs in Databricks serverless notebooks where standard PAT tokens aren't available. Authentication is handled by:
1. **Notebook context** extracts `DATABRICKS_HOST` and `DATABRICKS_TOKEN` via `dbutils.notebook.entry_point.getDbutils().notebook().getContext()`
2. These are set as environment variables before agent instantiation
3. The `_build_openai_client()` function reads env vars and configures the OpenAI SDK for Databricks AI Gateway

### 🔑 Service Principal UC Grants (Required)

Each time the serving endpoint is recreated, a **new System Service Principal** is assigned. The following grants are required for the `execute_sql` tool:

```sql
-- Find the SP username via python_exec: WorkspaceClient().current_user.me().user_name
GRANT USE CATALOG ON CATALOG workspace TO `<service-principal-uuid>`;
GRANT USE SCHEMA ON SCHEMA workspace.wealth_copilot_poc TO `<service-principal-uuid>`;
GRANT SELECT ON SCHEMA workspace.wealth_copilot_poc TO `<service-principal-uuid>`;
```

> **Note:** The SP UUID changes with each endpoint recreation. Use the `python_exec` tool to discover it dynamically.

### 🛠️ Agent System Prompt

The Supervisor Agent is instructed to:
- 🎯 Ground answers in data retrieved from tools
- 🔢 Use `python_exec` for all numeric calculations (no mental math)
- 📊 Respect the firm's 65/35 model portfolio target
- ⚠️ Flag portfolio drift exceeding the 5pp threshold
- 📄 Cite source prospectus/fund when referencing prospectus data
- 📋 Calculate exact quantities before proposing trades

**Code files involved:**

| File | Purpose |
|------|---------|
| [agents/supervisor/supervisor_agent.py](agents/supervisor/supervisor_agent.py) | 🤖 Core agent: `WealthCopilotSupervisorAgent(ResponsesAgent)` with `predict()`, `predict_stream()`, `_run_tool_loop()`, `_dispatch_tool()` |
| [agents/supervisor/deploy_agent.py](agents/supervisor/deploy_agent.py) | 📓 Deployment notebook: MLflow logging → UC registration → Model Serving → smoke test |
| [agents/supervisor/langgraph_workflow.py](agents/supervisor/langgraph_workflow.py) | 🔀 Optional LangGraph orchestration with `SupervisorState`, conditional routing nodes |

---

## 📊 All Tables Created

Complete inventory of all Delta tables in `workspace.wealth_copilot_poc`:

### Summary (11 Tables)

| # | Layer | Table Name | Source |
|:-:|:-----:|------------|--------|
| 1 | 🥉 Bronze | `bronze_ej_crm_feed` | Step 1 — Medallion Pipeline |
| 2 | 🥉 Bronze | `bronze_ej_position_feed` | Step 1 — Medallion Pipeline |
| 3 | 🥉 Bronze | `bronze_ej_market_shock_feed` | Step 1 — Medallion Pipeline |
| 4 | 🥉 Bronze | `bronze_prospectus_documents` | Step 2a — Prospectus Ingestion |
| 5 | 🥈 Silver | `silver_ej_holdings` | Step 1 — Medallion Pipeline |
| 6 | 🥈 Silver | `silver_ej_allocation_snapshots` | Step 1 — Medallion Pipeline |
| 7 | 🥈 Silver | `silver_prospectus_chunks` | Step 2a — Prospectus Chunking |
| 8 | 🥇 Gold | `gold_ej_portfolio_summary` | Step 1 — Medallion Pipeline |
| 9 | 🥇 Gold | `client_risk_profiles` | Step 1 — Medallion Pipeline |
| 10 | 🥇 Gold | `portfolio_drift_status` | Step 1 — Medallion Pipeline |
| 11 | 🥇 Gold | `approved_instrument_catalog` | Step 1 — Medallion Pipeline |

### Detailed Column Schemas

<details>
<summary>🥉 <b>bronze_ej_crm_feed</b> — Client master records</summary>

| Column | Type | Description |
|--------|------|-------------|
| `client_id` | STRING | Unique client identifier |
| `payload_json` | STRING | Raw CRM JSON payload |
| `ingested_at` | TIMESTAMP | Ingestion timestamp |
| `source_system` | STRING | Source system name |
| `ingest_date` | DATE | Partition date |

</details>

<details>
<summary>🥉 <b>bronze_ej_position_feed</b> — Custodian positions</summary>

| Column | Type | Description |
|--------|------|-------------|
| `client_id` | STRING | Client identifier |
| `portfolio_id` | STRING | Portfolio identifier |
| `security_id` | STRING | Security/ticker identifier |
| `asset_class` | STRING | `equity` or `fixed_income` |
| `market_value_usd` | DOUBLE | Market value in USD |
| `snapshot_phase` | STRING | `pre_drift` or `post_drift` |
| `ingested_at` | TIMESTAMP | Ingestion timestamp |
| `source_system` | STRING | Source system name |

</details>

<details>
<summary>🥉 <b>bronze_ej_market_shock_feed</b> — Market event payload</summary>

| Column | Type | Description |
|--------|------|-------------|
| `payload_json` | STRING | JSON event payload |
| `ingested_at` | TIMESTAMP | Ingestion timestamp |
| `source_system` | STRING | Source system name |

</details>

<details>
<summary>🥉 <b>bronze_prospectus_documents</b> — Raw prospectus docs</summary>

| Column | Type | Description |
|--------|------|-------------|
| `document_id` | STRING | Unique document identifier |
| `file_name` | STRING | Original file name |
| `raw_bytes` | BINARY | Raw document content |
| `ingested_at` | TIMESTAMP | Ingestion timestamp |

</details>

<details>
<summary>🥈 <b>silver_ej_holdings</b> — Enriched holdings</summary>

| Column | Type | Description |
|--------|------|-------------|
| `client_id` | STRING | Client identifier |
| `portfolio_id` | STRING | Portfolio identifier |
| `security_id` | STRING | Security/ticker |
| `asset_class` | STRING | Asset class |
| `market_value_usd` | DOUBLE | Market value |
| `weight_pct` | DOUBLE | Portfolio weight % |
| `snapshot_phase` | STRING | `pre_drift` or `post_drift` |
| `ingested_at` | TIMESTAMP | Original ingestion time |
| `processed_at` | TIMESTAMP | Silver processing time |

</details>

<details>
<summary>🥈 <b>silver_ej_allocation_snapshots</b> — Portfolio allocations</summary>

| Column | Type | Description |
|--------|------|-------------|
| `client_id` | STRING | Client identifier |
| `portfolio_id` | STRING | Portfolio identifier |
| `snapshot_phase` | STRING | Phase (pre/post drift) |
| `model_portfolio_id` | STRING | Model ID (`EJ-MODEL-6535`) |
| `target_equity_pct` | DOUBLE | Target equity % (65.0) |
| `target_fixed_income_pct` | DOUBLE | Target FI % (35.0) |
| `equity_pct` | DOUBLE | Actual equity % |
| `fixed_income_pct` | DOUBLE | Actual fixed income % |
| `equity_drift_pp` | DOUBLE | Drift in percentage points |
| `processed_at` | TIMESTAMP | Processing timestamp |

</details>

<details>
<summary>🥈 <b>silver_prospectus_chunks</b> — Chunked prospectus text</summary>

| Column | Type | Description |
|--------|------|-------------|
| `document_id` | STRING | Source document ID |
| `chunk_id` | STRING | Unique chunk UUID |
| `fund_symbol` | STRING | Fund ticker symbol |
| `fund_name` | STRING | Fund display name |
| `share_class` | STRING | Share class |
| `chunk_text` | STRING | Text chunk (512 chars) |
| `ingested_at` | TIMESTAMP | Original ingestion time |
| `processed_at` | TIMESTAMP | Chunking timestamp |

> ⚡ Delta Change Data Feed (CDF) enabled for Vector Search sync

</details>

<details>
<summary>🥇 <b>gold_ej_portfolio_summary</b> — Advisor dashboard</summary>

| Column | Type | Description |
|--------|------|-------------|
| `client_id` | STRING | Client identifier |
| `portfolio_id` | STRING | Portfolio identifier |
| `model_portfolio_id` | STRING | Model ID |
| `firm_name` | STRING | Firm name |
| `target_equity_pct` | DOUBLE | Target equity % |
| `target_fixed_income_pct` | DOUBLE | Target FI % |
| `actual_equity_pct` | DOUBLE | Current equity % |
| `actual_fixed_income_pct` | DOUBLE | Current FI % |
| `equity_drift_pp` | DOUBLE | Drift (pp) |
| `simulated_market_drift_pp` | DOUBLE | Simulated market shock |
| `as_of_timestamp` | TIMESTAMP | Snapshot time |

</details>

<details>
<summary>🥇 <b>client_risk_profiles</b> — Risk governance</summary>

| Column | Type | Description |
|--------|------|-------------|
| `client_id` | STRING | Client identifier |
| `risk_tolerance` | STRING | `Conservative` / `Moderate` / `Aggressive` |
| `max_equity_pct` | DOUBLE | Max equity (50/65/80%) |
| `model_portfolio_id` | STRING | Model portfolio ID |
| `as_of_date` | DATE | Effective date |
| `updated_at` | TIMESTAMP | Last update time |

</details>

<details>
<summary>🥇 <b>portfolio_drift_status</b> — Drift alerts</summary>

| Column | Type | Description |
|--------|------|-------------|
| `client_id` | STRING | Client identifier |
| `portfolio_id` | STRING | Portfolio identifier |
| `drift_pct` | DOUBLE | Absolute drift vs model |
| `drift_threshold_pct` | DOUBLE | Alert threshold (5.0) |
| `is_alert` | BOOLEAN | True when drift > threshold |
| `checked_at` | TIMESTAMP | Check timestamp |

</details>

<details>
<summary>🥇 <b>approved_instrument_catalog</b> — Firm-approved instruments</summary>

| Column | Type | Description |
|--------|------|-------------|
| `instrument_id` | STRING | Unique instrument ID (e.g. `EJ-LCAP`) |
| `instrument_name` | STRING | Full display name |
| `instrument_type` | STRING | `MUTUAL_FUND` / `ETF` / `MONEY_MARKET` |
| `asset_class` | STRING | `EQUITY` / `FIXED_INCOME` / `BALANCED` / `ALTERNATIVES` / `CASH` |
| `sub_category` | STRING | E.g. `Large Cap`, `High Yield`, `Municipal` |
| `share_class` | STRING | `Institutional` / `Class A` / `Class B` / `Class C` |
| `expense_ratio_pct` | DOUBLE | Annual gross expense ratio (%) |
| `current_yield_pct` | DOUBLE | Current yield or distribution rate (%) |
| `risk_rating` | STRING | `Low` / `Moderate` / `High` / `Very High` |
| `approved_date` | DATE | Investment committee approval date |
| `is_active` | BOOLEAN | Whether currently approved |
| `updated_at` | TIMESTAMP | Last update time |

</details>

---

## 🔍 Vector Search Index

| Property | Value |
|----------|-------|
| **Index FQN** | `workspace.wealth_copilot_poc.prospectus_vector_index` |
| **Source Table** | `workspace.wealth_copilot_poc.silver_prospectus_chunks` |
| **Endpoint** | `wealth-copilot-vs-endpoint` |
| **Embedding Model** | `databricks-gte-large-en` (managed) |
| **Primary Key** | `chunk_id` |
| **Embedding Column** | `chunk_text` |
| **Sync Mode** | `TRIGGERED` |
| **Rows Indexed** | 25 |
| **Status** | ✅ ONLINE |

---

## ⏰ Databricks Jobs

### Bundle jobs (WC-01 … WC-06)

Defined under [`resources/jobs/`](resources/jobs/) and deployed via `databricks bundle deploy -t dev`:

| # | Job key / YAML | Purpose |
|:-:|----------------|---------|
| **WC-01** | [`01_infrastructure.job.yml`](resources/jobs/01_infrastructure.job.yml) | UC schema + AI governance provisioning |
| **WC-02** | [`02_medallion_pipeline.job.yml`](resources/jobs/02_medallion_pipeline.job.yml) | Edward Jones 65/35 medallion + drift tables |
| **WC-03** | [`03_data_ingest.job.yml`](resources/jobs/03_data_ingest.job.yml) | Prospectus / market ingest + Silver chunking |
| **WC-04** | [`04_vector_search.job.yml`](resources/jobs/04_vector_search.job.yml) | VS endpoint + `prospectus_vector_index` |
| **WC-05** | [`05_deploy_agent.job.yml`](resources/jobs/05_deploy_agent.job.yml) | Log / register / serve Supervisor + AI Gateway logging |
| **WC-06** | [`06_portfolio_drift_scan.job.yml`](resources/jobs/06_portfolio_drift_scan.job.yml) | Scheduled drift scan on Gold (`0 0 * * * ?`) |

### Historical workspace job runs (reference)

| # | Job Name | Type | Purpose | Status |
|:-:|----------|------|---------|:------:|
| 1 | step1-medallion | Notebook | Medallion pipeline | ✅ Succeeded |
| 2 | step2a-bronze-prospectus-ingest | Notebook | Bronze prospectus ingestion | ✅ Succeeded |
| 3 | step2a-silver-prospectus-chunking | Notebook | Silver prospectus chunking | ✅ Succeeded |
| 4 | step2b-vector-search-provision | Notebook | Vector Search provisioning | ✅ Succeeded |
| 5 | step3-deploy-supervisor-agent | Notebook | Agent deployment | ✅ Succeeded |
| 6 | step3-redeploy-agent-with-tools | Notebook | Agent redeploy with tools | ✅ Succeeded |

> Prefer the **WC-##** Asset Bundle jobs for new environments. All jobs use **serverless** where configured.

---

## 🛠️ Agent Tools

The Supervisor Agent orchestrates **four tools** via OpenAI function-calling:

### 1. 🔍 `search_prospectus` — Vector Search Retriever

| Property | Value |
|----------|-------|
| **File** | [tools/vector_search_retriever.py](tools/vector_search_retriever.py) |
| **Function** | `search_prospectus(query, num_results=5, filters=None)` |
| **Index** | `prospectus_vector_index` |
| **Returns** | JSON array of matching chunks with metadata |

**Input parameters:**
- `query` (string) — Natural language search query
- `num_results` (int, default 5) — Number of results to return

### 2. 📊 `execute_sql` — Gold Table SQL Query

| Property | Value |
|----------|-------|
| **File** | [tools/python_exec_tool.py](tools/python_exec_tool.py) |
| **Function** | `execute_sql(query)` |
| **Backend** | Databricks SQL Statement Execution API (Serverless Warehouse) |
| **Returns** | JSON with columns and data rows |

**Input parameters:**
- `query` (string) — SQL SELECT statement with fully qualified table names

**Available Gold tables:**
- `workspace.wealth_copilot_poc.gold_ej_portfolio_summary` — Portfolio allocations & drift
- `workspace.wealth_copilot_poc.client_risk_profiles` — Risk tolerance & limits
- `workspace.wealth_copilot_poc.portfolio_drift_status` — Drift alerts
- `workspace.wealth_copilot_poc.approved_instrument_catalog` — Firm-approved instruments, expense ratios & yields

### 3. 🐍 `python_exec` — Local Code Execution

| Property | Value |
|----------|-------|
| **File** | [tools/python_exec_tool.py](tools/python_exec_tool.py) |
| **Function** | `python_exec(code)` |
| **Backend** | Local sandboxed `exec()` with captured stdout |
| **Returns** | JSON with execution output or error |

**Input parameters:**
- `code` (string) — Python code for fractional share math, calculations

> **Note:** Runs locally in the Model Serving container with `math` module and standard library. `system.ai.python_exec` is not available in this workspace.

### 4. 📋 `propose_rebalancing_trade` — MCP OMS Mock

| Property | Value |
|----------|-------|
| **File** | [tools/mcp_oms/oms_mock.py](tools/mcp_oms/oms_mock.py) |
| **Function** | `propose_rebalancing_trade(client_id, portfolio_id, trades)` |
| **Returns** | Mock order confirmation with order ID, legs, compliance check |

**Input parameters:**
- `client_id` (string) — Client identifier
- `portfolio_id` (string) — Portfolio identifier
- `trades` (string) — JSON-encoded array of trade legs

**Sample response:**
```json
{
  "order_id": "ORD-a1b2c3d4e5f6",
  "status": "PROPOSED",
  "compliance_check": "PASSED",
  "mcp_connection": "unity_catalog.mcp_oms_mock",
  "legs": [
    {
      "leg_id": "LEG-001",
      "side": "SELL",
      "quantity": 12.5,
      "order_type": "MARKET"
    }
  ]
}
```

---

## 🖥️ Applications

### 🔌 FastAPI Backend

| Property | Value |
|----------|-------|
| **File** | [apps/api/main.py](apps/api/main.py) |
| **Config** | [apps/api/app.yaml](apps/api/app.yaml) |
| **Framework** | FastAPI + Uvicorn |

**Endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Liveness probe |
| `POST` | `/api/v1/copilot/query` | Agent inference (question → answer + tools_used) |
| `GET` | `/api/v1/config` | Runtime configuration |

**Response schema (`/api/v1/copilot/query`):**
```json
{
  "answer": "string",
  "sources": ["workspace.wealth_copilot_poc", "wealth-copilot-agent"],
  "tools_used": [{"icon": "📊", "label": "SQL Query (Gold Tables)", "tool": "execute_sql"}]
}
```

### 📊 Streamlit UI

| Property | Value |
|----------|-------|
| **File** | [apps/ui/streamlit_app.py](apps/ui/streamlit_app.py) |
| **Config** | [apps/ui/app.yaml](apps/ui/app.yaml) |
| **Framework** | Streamlit |

**Features:**
- 🎨 Custom CSS with gradient header and card-based layout
- 💬 Chat history with conversational interface (`st.chat_message`)
- 💡 **6 suggested quick queries** with pre-filled client IDs and tool coverage
- 👤 **Client selector dropdown** with risk profile info (Moderate/Aggressive/Conservative)
- 🛠️ **Tool call badges** — color-coded indicators showing which tools were invoked
- ⏳ **Processing status** — real-time `st.status` widget showing agent activity
- 🗑️ Clear chat history button
- 🔐 OAuth integration for Databricks Apps

### 🌐 React Web (Future)

| Property | Value |
|----------|-------|
| **Directory** | [apps/web/](apps/web/) |
| **Status** | 📋 Scaffold only (out of scope for POC) |

---

## 📈 Evaluation & Monitoring

### 🧪 Agent Evaluation (Evaluation-Driven Development)

| Property | Value |
|----------|-------|
| **File** | [evaluation/evaluate_supervisor_agent.py](evaluation/evaluate_supervisor_agent.py) |
| **Framework** | MLflow 3 `mlflow.genai` SDK with built-in LLM-as-a-judge scorers |
| **Dataset Format** | Pandas DataFrame with `question`, `expected_response`, `expected_retrieved_context`, `expected_tools` |
| **Dataset Size** | 12 synthetic evaluation rows covering all 4 tools |
| **Experiment** | `/Shared/wealth_copilot_poc/agent_eval` |
| **Tracing** | `mlflow.tracing.enable()` — logs step-by-step tool calls for debugging |

**Scorers (mandatory per spec):**

| Scorer | Type | What it Measures |
|--------|------|------------------|
| `RelevanceToQuery()` | Databricks LLM Judge | Response relevance to user question |
| `RetrievalRelevance()` | Databricks LLM Judge | Retrieved context relevance |
| `Safety()` | Databricks LLM Judge | Response safety and appropriateness |

**Evaluation Dataset Coverage (12 test cases):**

| Category | Tool(s) | Example Query |
|----------|---------|--------------|
| Prospectus Search | `search_prospectus` | *"What are the investment objectives of the EJ Core Bond Fund?"* |
| Prospectus Risk | `search_prospectus` | *"What are the risk factors for the EJ Balanced Growth Fund?"* |
| Portfolio Drift | `execute_sql` | *"What is the current drift status for client EJ-00001?"* |
| Client Risk Profile | `execute_sql` | *"Show me the risk profile for client EJ-00002."* |
| Portfolio Allocation | `execute_sql` | *"What is the current equity allocation for client EJ-00003?"* |
| Dollar Calculation | `python_exec` | *"How many dollars of equity should be sold to move from 72% to 65%?"* |
| Share Calculation | `python_exec` | *"Calculate shares to sell if ETF price is $48.75 and we need to reduce by $10,500"* |
| Rebalancing Trade | `propose_rebalancing_trade` | *"Propose a rebalancing trade for client EJ-00001 to bring them back to 65/35"* |
| Sell Order | `propose_rebalancing_trade` | *"Generate a sell order for $5,000 of equity for client EJ-00002"* |
| Full Workflow | `execute_sql` → `python_exec` → `propose_rebalancing_trade` | *"Rebalance Mr. Smith's portfolio (EJ-00001) to its target allocation"* |
| Cross-Tool | `search_prospectus` → `execute_sql` | *"Look up Core Bond Fund risks, then check EJ-00003's drift status"* |

Each row includes **expected ground-truth responses**, **expected retrieved context**, and **expected tool names** for comprehensive scoring.

### 📡 Monitoring

| Component | Mechanism |
|-----------|-----------|
| **MLflow Tracing** | `@mlflow.trace` decorators on agent, tool loop, and individual tools |
| **AI Gateway Logging** | Inference table: `wealth_copilot_gateway_*` tables |
| **Spend Controls** | Per-user $50/month budget via Unity AI Gateway |

---

## 📁 Repository Structure

```
wealth-copilot/
│
├── 📄 README.md                          ← You are here
├── 📄 DEMO.md                            ← Step-by-step deployment & demo guide
├── 📄 WealthCopilot_Spec.md              ← Technical boundaries spec
├── 📄 databricks.yml                     ← Asset Bundle configuration
├── 📄 pyproject.toml                     ← Python project config (uv)
├── 📄 .env.example                       ← Environment variable template
├── 📄 .python-version                    ← Python 3.11 pin
│
├── 🤖 agents/                            ← Agentic Intelligence Layer
│   └── supervisor/
│       ├── supervisor_agent.py           ← Core ResponsesAgent (Step 3)
│       ├── deploy_agent.py               ← MLflow + Model Serving notebook
│       └── langgraph_workflow.py         ← Optional LangGraph orchestration
│
├── 🛠️ tools/                             ← Agent Tool Implementations
│   ├── vector_search_retriever.py        ← search_prospectus tool
│   ├── python_exec_tool.py               ← python_exec tool
│   └── mcp_oms/
│       └── oms_mock.py                   ← propose_rebalancing_trade mock
│
├── 🔄 pipelines/                         ← Medallion Data Pipelines
│   ├── bronze/
│   │   ├── ingest_market_data.py         ← Raw market JSON ingestion
│   │   └── ingest_prospectus_pdfs.py     ← Raw prospectus ingestion
│   ├── silver/
│   │   ├── clean_historical_pricing.py   ← Cleaned pricing data
│   │   ├── chunk_prospectus_documents.py ← Prospectus chunking + CDF
│   │   └── ddl_silver_prospectus_chunks.sql
│   ├── gold/
│   │   ├── ddl_approved_instrument_catalog.sql ← Approved instruments DDL
│   │   ├── ddl_client_risk_profiles.sql  ← Risk profiles DDL
│   │   ├── ddl_portfolio_drift_status.sql← Drift status DDL
│   │   └── scan_portfolio_drift.sql      ← Lakeflow drift scan SQL
│   └── rebalancing/
│       ├── medallion_pipeline.py         ← Core pipeline orchestrator
│       ├── config.py                     ← Pipeline configuration
│       ├── unity_catalog.py              ← UC schema management
│       ├── run_pipeline.py               ← CLI entrypoint
│       ├── ddl/
│       │   └── medallion_tables.sql      ← Reference DDLs
│       └── notebooks/
│           └── run_portfolio_drift_pipeline.py
│
├── 🔍 vector_search/                     ← Vector Search Provisioning
│   ├── config.py                         ← VectorSearchConfig
│   ├── prospectus_vector_search.py       ← Provisioner class
│   ├── prospectus_index.py               ← Index utilities
│   ├── run_provision.py                  ← CLI entrypoint
│   └── notebooks/
│       └── provision_prospectus_vector_search.py
│
├── 🏗️ infrastructure/                    ← Governance & Provisioning
│   └── provision_unity_catalog_and_ai_governance.py
│
├── 🖥️ apps/                              ← Databricks Applications
│   ├── api/
│   │   ├── main.py                       ← FastAPI backend
│   │   ├── app.yaml                      ← Databricks App config
│   │   └── requirements.txt
│   ├── ui/
│   │   ├── streamlit_app.py              ← Streamlit frontend
│   │   ├── app.yaml                      ← Databricks App config
│   │   └── requirements.txt
│   └── web/
│       └── README.md                     ← React scaffold (future)
│
├── 📈 evaluation/                        ← Agent Quality Evaluation
│   └── evaluate_supervisor_agent.py      ← MLflow 3 LLM judges
│
├── ⏰ resources/                          ← Databricks Asset Bundle Resources
│   └── jobs/
│       ├── 01_infrastructure.job.yml     ← WC-01
│       ├── 02_medallion_pipeline.job.yml ← WC-02
│       ├── 03_data_ingest.job.yml        ← WC-03
│       ├── 04_vector_search.job.yml      ← WC-04
│       ├── 05_deploy_agent.job.yml       ← WC-05
│       └── 06_portfolio_drift_scan.job.yml ← WC-06
│
├── 📡 monitoring/
│   └── README.md                         ← Monitoring documentation
│
└── 🔧 scripts/
    └── setup_local_env.sh                ← Local dev environment bootstrap
```

---

## 📖 File Reference

### Core Agent Files

| File | Key Exports | Purpose |
|------|-------------|---------|
| [agents/supervisor/supervisor_agent.py](agents/supervisor/supervisor_agent.py) | `WealthCopilotSupervisorAgent` | MLflow ResponsesAgent with OpenAI tool-calling loop |
| [agents/supervisor/deploy_agent.py](agents/supervisor/deploy_agent.py) | *(notebook)* | 5-section deployment: env → log → register → serve → smoke test |
| [agents/supervisor/langgraph_workflow.py](agents/supervisor/langgraph_workflow.py) | `build_supervisor_graph()` | Optional LangGraph state machine with conditional routing |

### Tool Files

| File | Key Exports | Purpose |
|------|-------------|---------|
| [tools/vector_search_retriever.py](tools/vector_search_retriever.py) | `search_prospectus()`, `SEARCH_PROSPECTUS_SCHEMA` | Queries Mosaic AI Vector Search index |
| [tools/python_exec_tool.py](tools/python_exec_tool.py) | `python_exec()`, `PYTHON_EXEC_SCHEMA` | Executes Python via SQL Statement API |
| [tools/mcp_oms/oms_mock.py](tools/mcp_oms/oms_mock.py) | `propose_rebalancing_trade()`, `PROPOSE_TRADE_SCHEMA` | Mock OMS with order ID generation |

### Pipeline Files

| File | Key Exports | Purpose |
|------|-------------|---------|
| [pipelines/rebalancing/medallion_pipeline.py](pipelines/rebalancing/medallion_pipeline.py) | `PortfolioDriftMedallionPipeline` | Full Bronze → Silver → Gold orchestrator |
| [pipelines/rebalancing/config.py](pipelines/rebalancing/config.py) | `PipelineConfig` | Frozen dataclass with portfolio parameters |
| [pipelines/rebalancing/unity_catalog.py](pipelines/rebalancing/unity_catalog.py) | `ensure_schema()` | UC schema creation with error handling |
| [pipelines/rebalancing/run_pipeline.py](pipelines/rebalancing/run_pipeline.py) | `main()` | CLI with argparse |

### Vector Search Files

| File | Key Exports | Purpose |
|------|-------------|---------|
| [vector_search/prospectus_vector_search.py](vector_search/prospectus_vector_search.py) | `ProspectusVectorSearchProvisioner` | Endpoint + index creation, sync, wait for ONLINE |
| [vector_search/config.py](vector_search/config.py) | `VectorSearchConfig` | Frozen dataclass with VS settings |
| [vector_search/run_provision.py](vector_search/run_provision.py) | `main()` | CLI with argparse |

### Infrastructure & Apps

| File | Key Exports | Purpose |
|------|-------------|---------|
| [infrastructure/provision_unity_catalog_and_ai_governance.py](infrastructure/provision_unity_catalog_and_ai_governance.py) | `ensure_schema()`, budget functions | UC + AI Gateway provisioning |
| [apps/api/main.py](apps/api/main.py) | `app` (FastAPI) | REST API with health, query, config endpoints |
| [apps/ui/streamlit_app.py](apps/ui/streamlit_app.py) | *(Streamlit app)* | Chat-style UI for advisors |
| [evaluation/evaluate_supervisor_agent.py](evaluation/evaluate_supervisor_agent.py) | `predict_fn()` | MLflow 3 evaluation with 3 LLM judges |

---

## ⚙️ Configuration Reference

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABRICKS_HOST` | — | Workspace URL |
| `DATABRICKS_TOKEN` | — | PAT or managed credential |
| `DATABRICKS_ACCOUNT_ID` | — | For account-level budgets |
| `UNITY_CATALOG_NAME` | `workspace` | Unity Catalog name |
| `UNITY_SCHEMA_NAME` | `wealth_copilot_poc` | Schema name |
| `DATABRICKS_WAREHOUSE_ID` | `6bbd40e99a6f394c` | SQL Warehouse ID |
| `VECTOR_SEARCH_ENDPOINT` | `wealth-copilot-vs-endpoint` | VS endpoint name |
| `VECTOR_SEARCH_EMBEDDING_MODEL` | `databricks-gte-large-en` | Embedding model |
| `VECTOR_SEARCH_SYNC_MODE` | `TRIGGERED` | `TRIGGERED` or `CONTINUOUS` |
| `WEALTH_COPILOT_API_BASE_URL` | `http://127.0.0.1:8000` | FastAPI base URL |
| `BUDGET_ALERT_EMAILS` | — | Budget notification emails |
| `MLFLOW_EXPERIMENT` | `/Shared/wealth_copilot_poc/agent_eval` | Evaluation experiment path |

### Databricks Asset Bundle Variables ([databricks.yml](databricks.yml))

| Variable | Default | Usage |
|----------|---------|-------|
| `catalog` | `workspace` | UC catalog for all tables |
| `schema` | `wealth_copilot_poc` | UC schema |
| `sql_warehouse_id` | `6bbd40e99a6f394c` | Serverless warehouse |

### Python Dependencies ([pyproject.toml](pyproject.toml))

| Group | Packages |
|-------|----------|
| **Core** | `databricks-sdk>=0.44.0`, `fastapi>=0.115.0`, `uvicorn`, `streamlit>=1.38.0`, `httpx`, `pydantic-settings`, `python-dotenv` |
| **Agent** | `mlflow>=3.1.0`, `langgraph>=0.2.0`, `openai>=1.40.0`, `pydantic>=2.7.0` |
| **Eval** | `mlflow>=3.1.0` |
| **Cluster** | `pyspark>=3.5.0` |
| **Dev** | `ruff`, `pytest` |

---

## 🚀 Quick Start

### 1️⃣ Local Environment Setup

```bash
# Clone and bootstrap
git clone https://github.com/Nits02/wealth-copilot.git
cd wealth-copilot

chmod +x scripts/setup_local_env.sh
./scripts/setup_local_env.sh

# Edit .env with your workspace credentials
cp .env.example .env
```

### 2️⃣ Infrastructure Provisioning

```bash
# Dry run first
uv run python infrastructure/provision_unity_catalog_and_ai_governance.py --dry-run

# Execute
uv run python infrastructure/provision_unity_catalog_and_ai_governance.py
```

### 3️⃣ Run Pipelines

```bash
# Step 1: Medallion pipeline
uv sync --extra cluster
uv run python -m pipelines.rebalancing.run_pipeline \
  --catalog workspace --schema wealth_copilot_poc

# Step 2: Vector Search
uv run python -m vector_search.run_provision --wait-online
```

### 4️⃣ Deploy Agent

```bash
# Deploy via Databricks Asset Bundle
databricks bundle validate
databricks bundle deploy -t dev
```

### 5️⃣ Run Applications (Local)

```bash
# FastAPI backend
uv run uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000

# Streamlit frontend (separate terminal)
uv run streamlit run apps/ui/streamlit_app.py
```

### 6️⃣ Evaluate Agent

```bash
uv sync --extra agent --extra eval
uv run python evaluation/evaluate_supervisor_agent.py
```

---

## 🔐 Authentication

| Context | Method |
|---------|--------|
| 🖥️ Local Development | `databricks auth login --host https://YOUR_WORKSPACE` or `DATABRICKS_TOKEN` env var |
| 🏢 Account Budgets | `DATABRICKS_ACCOUNT_ID` environment variable |
| 📓 Serverless Notebooks | `dbutils.notebook.entry_point.getDbutils().notebook().getContext()` |
| 🖥️ Databricks Apps | `x-forwarded-access-token` header (managed OAuth) |
| 🤖 Model Serving | Automatic via Model Serving runtime |

---

## 💰 Cost Optimization — Stop & Restart Resources

When pausing development, shut down billable resources to avoid unnecessary costs. All commands below use the Databricks CLI.

> **Prerequisite:** Set `DATABRICKS_CONFIG_PROFILE="nitesh.sharma@live.com"` or export it in your shell.

### 🛑 Stopping Resources

```bash
export DATABRICKS_CONFIG_PROFILE="nitesh.sharma@live.com"

# 1. Delete the Model Serving endpoint (biggest cost driver)
databricks serving-endpoints delete wealth-copilot-agent

# 2. Delete the Vector Search endpoint
curl -s -X DELETE "https://dbc-e2a69527-11c2.cloud.databricks.com/api/2.0/vector-search/endpoints/wealth-copilot-vs-endpoint" \
  -H "Authorization: Bearer $(databricks auth token --host https://dbc-e2a69527-11c2.cloud.databricks.com | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')"

# 3. Stop both Databricks Apps
databricks apps stop wealth-copilot-api
databricks apps stop wealth-copilot-ui

# 4. SQL Warehouse — auto-suspends after idle timeout (no action needed)
#    Verify: databricks warehouses get 6bbd40e99a6f394c -o json | python3 -c "import sys,json; print(json.load(sys.stdin)['state'])"
```

> **Note:** Databricks-managed foundation model endpoints (e.g. `databricks-meta-llama-3-3-70b-instruct`) are **not billed to your workspace** — no need to stop them.

### 🔄 Restarting Resources (Full Sequence)

When resuming work, recreate resources in this order:

#### Step 1 — Recreate Vector Search Endpoint & Re-provision Index

```bash
# This creates the VS endpoint and syncs the index
uv run python -m vector_search.run_provision --wait-online
```

#### Step 2 — Redeploy the Agent (Model Serving Endpoint)

```bash
# Option A: Via Databricks Asset Bundle
databricks bundle validate
databricks bundle deploy -t dev

# Option B: Run the deploy notebook directly in the workspace
# Navigate to /Repos/nitesh.sharma@live.com/wealth-copilot/agents/supervisor/deploy_agent.py
```

#### Step 3 — Grant Unity Catalog Permissions to New Service Principal

Each endpoint recreation creates a **new System Service Principal** with a different UUID. You must grant it access to query Gold tables.

```sql
-- 1. Discover the new SP UUID (run via python_exec tool or a notebook):
--    from databricks.sdk import WorkspaceClient
--    print(WorkspaceClient().current_user.me().user_name)

-- 2. Grant UC permissions (replace <service-principal-uuid> with actual value):
GRANT USE CATALOG ON CATALOG workspace TO `<service-principal-uuid>`;
GRANT USE SCHEMA ON SCHEMA workspace.wealth_copilot_poc TO `<service-principal-uuid>`;
GRANT SELECT ON SCHEMA workspace.wealth_copilot_poc TO `<service-principal-uuid>`;
```

#### Step 4 — Grant Endpoint Access to Users

```bash
# Grant CAN_QUERY permission so apps can call the endpoint
curl -s -X PATCH "https://dbc-e2a69527-11c2.cloud.databricks.com/api/2.0/serving-endpoints/wealth-copilot-agent/permissions" \
  -H "Authorization: Bearer $(databricks auth token --host https://dbc-e2a69527-11c2.cloud.databricks.com | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')" \
  -H "Content-Type: application/json" \
  -d '{"access_control_list": [{"group_name": "users", "permission_level": "CAN_QUERY"}]}'
```

#### Step 5 — Restart Databricks Apps

```bash
databricks apps start wealth-copilot-api
databricks apps start wealth-copilot-ui
```

#### Step 6 — Sync Databricks Repo (if code was updated)

```bash
databricks repos update 2506644168332764 --branch main
```

### ✅ Verification Checklist

| # | Check | Command |
|---|-------|--------|
| 1 | VS endpoint online | `databricks vector-search endpoints list` or check workspace UI |
| 2 | Serving endpoint ready | `databricks serving-endpoints get wealth-copilot-agent -o json \| python3 -c "import sys,json; print(json.load(sys.stdin)['state'])"` |
| 3 | SP grants applied | Run `SELECT * FROM workspace.wealth_copilot_poc.gold_portfolio_drift_status LIMIT 1` via agent |
| 4 | Apps running | `databricks apps get wealth-copilot-api -o json` / `databricks apps get wealth-copilot-ui -o json` |
| 5 | End-to-end test | Open Streamlit UI → ask *"What is the drift for client EJ-00001?"* |

---

<div align="center">

---

**Built with ❤️ on the Databricks Data Intelligence Platform**

*Catalog: `workspace` · Schema: `wealth_copilot_poc` · Region: AWS*

</div>
