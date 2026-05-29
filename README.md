# Intelligent Wealth Co-Pilot

Databricks POC for governed wealth insights: medallion pipelines, Mosaic AI Vector Search, **MLflow 3 ResponsesAgent** supervisor, Unity AI Gateway spend controls, and Databricks Apps (FastAPI + Streamlit).

**Authoritative spec:** [WealthCopilot_Spec.md](WealthCopilot_Spec.md)

## Architecture

End-to-end view of the Intelligent Wealth Co-Pilot POC on the Azure Databricks Data Intelligence Platform: medallion data foundation, Unity Catalog governance, agentic layer (Supervisor + tools), and deployment/evaluation surfaces.

```mermaid
graph TD
    %% ── Styling ──────────────────────────────────────────────────────────
    classDef external fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    classDef storage fill:#fff3e0,stroke:#ef6c00,stroke-width:1px,color:#e65100
    classDef govern fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px,color:#4a148c
    classDef agentic fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    classDef ops fill:#fce4ec,stroke:#c2185b,stroke-width:1px,color:#880e4f
    classDef person fill:#fffde7,stroke:#f9a825,stroke-width:2px,color:#f57f17

    %% ── External inputs ────────────────────────────────────────────────────
    subgraph EXT["External Data Sources"]
        direction LR
        Market[Market Data]
        CRM[CRM Feeds]
        Docs[Prospectus Docs]
    end

    subgraph SYS["External Systems"]
        OMS[Order Management System]
    end

    %% ── Databricks platform ────────────────────────────────────────────────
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

            subgraph TOOLS["Agentic Tools & Sub-Agents"]
                direction LR
                Knowledge[Knowledge Agent]
                Genie[Genie Agent]
                CodeTool["UC Function<br/>system.ai.python_exec"]
                MCP[MCP · OMS Bridge]
            end
        end

        subgraph EVAL["Evaluation, Monitoring & Deployment"]
            direction LR
            MLflow["MLflow 3<br/>Judges & Traces"]
            Apps["Databricks Apps<br/>FastAPI + Streamlit"]
        end
    end

    Advisor([Financial Advisor])

    %% ── Ingest & medallion ─────────────────────────────────────────────────
    Market --> Bronze
    CRM --> Bronze
    Docs --> Bronze
    Bronze -->|Ingest pipelines| Silver
    Silver -->|Refinement| Gold
    Silver -->|Embeddings sync| VectorSearch
    ADLS -.->|Delta storage| Gold

    %% ── Orchestration ──────────────────────────────────────────────────────
    Lakeflow -->|Monitors drift · schedules| Gold
    Lakeflow -->|Triggers workflows| Apps

    %% ── User & app path ────────────────────────────────────────────────────
    Advisor <-->|Natural language| Apps
    Apps <-->|API traffic| Gateway
    Gateway <-->|Governed inference| Supervisor

    %% ── Supervisor routing ─────────────────────────────────────────────────
    Supervisor <-->|Unstructured RAG| Knowledge
    Supervisor <-->|Structured SQL / BI| Genie
    Supervisor <-->|Fractional share math| CodeTool
    Supervisor <-->|Trade discovery & format| MCP

    %% ── Agent data access ───────────────────────────────────────────────────
    Knowledge <-->|Retrieval| VectorSearch
    Genie <-->|SQL over Delta| Gold

    %% ── Governance (dotted) ────────────────────────────────────────────────
    UC -.->|Data access| Gold
    UC -.->|AI policies & spend| Gateway
    UC -.->|Tool & MCP grants| MCP

    %% ── External action ────────────────────────────────────────────────────
    MCP <-->|Proposed rebalancing trade| OMS

    %% ── Evaluation (dotted) ────────────────────────────────────────────────
    MLflow -.->|RelevanceToQuery · RetrievalRelevance · Safety| Supervisor

    %% ── Apply styles ───────────────────────────────────────────────────────
    class Market,CRM,Docs,OMS external
    class ADLS,Bronze,Silver,Gold,VectorSearch storage
    class Lakeflow,UC govern
    class Gateway,Supervisor,Knowledge,Genie,CodeTool,MCP agentic
    class MLflow,Apps ops
    class Advisor person
```

| Flow | Meaning |
|------|---------|
| Solid arrows | Data, queries, and runtime traffic |
| Dotted arrows | Governance, storage backing, and offline evaluation |
| **Lakeflow → Gold** | Scheduled scan of `portfolio_drift_status` (see `resources/jobs/`) |
| **MLflow ⇢ Supervisor** | MLflow 3 tracing and LLM judges per [WealthCopilot_Spec.md](WealthCopilot_Spec.md) §6 |

## Vector Search — mutual fund prospectuses (Step 2)

After Silver chunking, provision the Mosaic AI Vector Search endpoint and `prospectus_vector_index`:

```bash
# Run Silver first: pipelines/silver/chunk_prospectus_documents
export DATABRICKS_WAREHOUSE_ID=<sql-warehouse-id>
uv run python -m vector_search.run_provision --wait-online
```

See [vector_search/README.md](vector_search/README.md).

## Portfolio rebalancing pipeline (Step 1)

Generates dummy **Edward Jones** portfolios (target **65/35**), simulates **5pp equity drift**, and writes governed Delta tables:

```bash
# On Databricks: run pipelines/rebalancing/notebooks/run_portfolio_drift_pipeline
uv sync --extra cluster
uv run python -m pipelines.rebalancing.run_pipeline --catalog main --schema wealth_copilot_poc
```

| Layer | Tables |
|-------|--------|
| Bronze | `bronze_ej_crm_feed`, `bronze_ej_position_feed`, `bronze_ej_market_shock_feed` |
| Silver | `silver_ej_holdings`, `silver_ej_allocation_snapshots` |
| Gold | `gold_ej_portfolio_summary`, `client_risk_profiles`, `portfolio_drift_status` |

## Quick start

```bash
chmod +x scripts/setup_local_env.sh
./scripts/setup_local_env.sh
# Edit .env — DATABRICKS_HOST, DATABRICKS_ACCOUNT_ID, UNITY_* , BUDGET_ALERT_EMAILS

uv run python infrastructure/provision_unity_catalog_and_ai_governance.py --dry-run
uv run python infrastructure/provision_unity_catalog_and_ai_governance.py

# Apps (local)
uv run uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000
uv run streamlit run apps/ui/streamlit_app.py

# Agent evaluation (MLflow 3 judges — requires Databricks workspace)
uv sync --extra agent --extra eval
uv run python evaluation/evaluate_supervisor_agent.py
```

## Repository layout

| Path | Spec section | Purpose |
|------|----------------|---------|
| [WealthCopilot_Spec.md](WealthCopilot_Spec.md) | — | Technical boundaries for AI assistants |
| [scripts/setup_local_env.sh](scripts/setup_local_env.sh) | §2 | uv + Databricks CLI bootstrap |
| [infrastructure/](infrastructure/) | §2, §6 | UC schema + Unity AI Gateway governance |
| [pipelines/rebalancing/](pipelines/rebalancing/) | Step 1 | Edward Jones 65/35 drift → Bronze/Silver/Gold |
| [pipelines/bronze/](pipelines/bronze/) | §3 | Raw JSON + PDF ingest |
| [pipelines/silver/](pipelines/silver/) | §3 | Cleansed pricing + chunked prospectuses |
| [pipelines/gold/](pipelines/gold/) | §3 | `client_risk_profiles`, `portfolio_drift_status` |
| [vector_search/](vector_search/) | §3 | `prospectus_vector_index` |
| [agents/supervisor/](agents/supervisor/) | §4 | **ResponsesAgent** (required) |
| [tools/](tools/) | §4 | `system.ai.python_exec`, MCP OMS mock |
| [evaluation/](evaluation/) | §6 | MLflow 3: RelevanceToQuery, RetrievalRelevance, Safety |
| [resources/jobs/](resources/jobs/) | §6 | Lakeflow Jobs YAML (not Airflow) |
| [apps/api/](apps/api/) | §5 | FastAPI Databricks App |
| [apps/ui/](apps/ui/) | §5 | Streamlit Databricks App |
| [apps/web/](apps/web/) | §5 | React scaffold (future) |
| [databricks.yml](databricks.yml) | §6 | Asset bundle root |

## Deploy bundle job

```bash
# Set sql_warehouse_id in databricks.yml or target variables
databricks bundle validate
databricks bundle deploy -t dev
```

## Authentication

| Context | Configuration |
|---------|----------------|
| Local dev | `databricks auth login --host https://YOUR_WORKSPACE...` or `DATABRICKS_TOKEN` |
| Account budgets | `DATABRICKS_ACCOUNT_ID` |
| Databricks Apps | `x-forwarded-access-token` header |
