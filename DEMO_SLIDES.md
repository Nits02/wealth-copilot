---
marp: true
paginate: true
title: Intelligent Wealth Co-Pilot — Databricks Enterprise AI Demo
description: Building Enterprise AI Agents with Databricks Data Intelligence Platform
---

<!--
DEMO_SLIDES.md — Markdown slide deck for PowerPoint / Google Slides / Marp.
Each `---` starts a new slide. Speaker notes are in HTML comments after bullets.
Click paths assume deployed apps from DEMO.md.
-->

# Intelligent Wealth Co-Pilot

### Building Enterprise AI Agents on Databricks

**Edward Jones–style wealth advisory POC**

Databricks Data Intelligence Platform · Unity Catalog · Mosaic AI · Model Serving · Databricks Apps

*30–40 minute hybrid technical + business demo*

<!--
SPEAKER NOTES (30s): Welcome. Today we show how a financial advisor uses natural language
against governed lakehouse data — with the same platform that owns tables, vectors, models,
and apps. Everything you see is implemented in the wealth-copilot repository.
-->

---

# Agenda

1. **Why Enterprise AI on Databricks**
2. **Architecture** — data → agent → apps
3. **Platform pillars** — UC, Vector Search, Foundation Models, Agents, Gateway
4. **Live demo** — Financial advisor in natural language
5. **Governance & quality** — budgets, payload logging, MLflow 3 judges
6. **What we proved & next steps**

<!--
SPEAKER NOTES: We move from platform story (~20 min) to live UI (~10 min), then governance peek.
-->

---

# Why Enterprise AI on Databricks

- **One platform** for data, models, agents, and apps — not a bolt-on chatbot
- **Unity Catalog** as the control plane for permissions, lineage, and AI assets
- **Governed retrieval + tools** — Vector Search, UC functions, MCP actions
- **Production path** — Model Serving, Databricks Apps, Lakeflow Jobs, MLflow 3

> *Enterprise agents must be auditable, cost-controlled, and grounded in trusted data.*

<!--
SPEAKER NOTES: Contrast with DIY stacks (separate vector DB, ungoverned tools, no inference logs).
This POC proves the Databricks AI platform pattern for wealth management.
-->

---

# Solution Architecture

```
Financial Advisor
       │  Natural language
       ▼
Databricks Apps (Streamlit UI + FastAPI)
       │
       ▼
Unity AI Gateway ──► Supervisor Agent (ResponsesAgent)
       │                      │
       │         ┌────────────┼────────────┬──────────────┐
       │         ▼            ▼            ▼              ▼
       │   Vector Search  python_exec  execute_sql   MCP OMS mock
       │   (prospectus)   (fractions)  (Gold SQL)    (trade propose)
       ▼
Unity Catalog · wealth_copilot_poc · MLflow traces & eval
```

**Repo:** `apps/` · `agents/supervisor/` · `tools/` · `vector_search/` · `pipelines/`

<!--
SPEAKER NOTES: Click path later: Streamlit → API → wealth-copilot-agent serving endpoint.
Same Mermaid lives in README.md Architecture section.
-->

---

# Unity Catalog — The Control Plane

| Asset | Name |
|-------|------|
| Catalog / schema | `workspace.wealth_copilot_poc` |
| Gold tables | `client_risk_profiles`, `portfolio_drift_status`, `gold_ej_portfolio_summary` |
| Vector index | `prospectus_vector_index` |
| Registered model | `wealth_copilot_supervisor_agent` |
| Functions / tools | `system.ai.python_exec` (pattern) + governed tool grants |

- **Permissions** on tables, indexes, and serving principals
- **One namespace** for data *and* AI assets

<!--
SPEAKER NOTES: Show Catalog Explorer briefly if time. Emphasize serving SP needs GRANT SELECT.
DEMO.md §5 documents the grants.
-->

---

# Medallion Data for Advisors

| Layer | Content (this POC) |
|-------|--------------------|
| **Bronze** | CRM / positions / market shock / prospectus PDFs |
| **Silver** | Holdings, allocation snapshots, `silver_prospectus_chunks` |
| **Gold** | Drift status, risk profiles, portfolio summary, approved instruments |

**Business scenario:** Edward Jones–style **65/35** model · **~5pp equity drift** · **25 clients**

**Jobs:** WC-02 Medallion · WC-03 Data ingest · WC-06 Drift scan (Lakeflow)

<!--
SPEAKER NOTES: Drift alerts feed the advisor conversation. Tables are what execute_sql queries.
-->

---

# Mosaic AI Vector Search

- **Endpoint:** `wealth-copilot-vs-endpoint`
- **Index:** `workspace.wealth_copilot_poc.prospectus_vector_index`
- **Source:** Silver `silver_prospectus_chunks` (Delta Sync + managed embeddings)
- **Tool:** `search_prospectus` — advisor asks about fees, risks, objectives

**Job:** WC-04 Vector Search provisioning

<!--
SPEAKER NOTES: Click path: Catalog Explorer → Vector Search index ONLINE; or DEMO.md step 3.
Demo Q: "What are the expense ratios and risks for large-cap equity funds?"
-->

---

# Foundation Models & Model Serving

| Role | Endpoint / model |
|------|------------------|
| LLM backbone | `databricks-meta-llama-3-3-70b-instruct` via `/serving-endpoints` |
| Agent serving | `wealth-copilot-agent` (MLflow pyfunc / ResponsesAgent) |
| Apps | FastAPI calls agent invocations API |

- OpenAI SDK client pointed at Databricks serving base URL
- Scale-to-zero workload for POC economics

**Job:** WC-05 Deploy Supervisor Agent

<!--
SPEAKER NOTES: Foundation model = reasoning; agent endpoint = tool loop + governance surface.
-->

---

# Mosaic AI Agent Framework

### Hard requirement in this POC

```text
mlflow.pyfunc.ResponsesAgent
```

- Compatible with **Model Serving**, **Review App**, and **MLflow Tracing**
- OpenAI SDK **tool-calling loop** inside `predict` / `predict_stream`
- Implementation: `agents/supervisor/supervisor_agent.py`

> *Framework-agnostic wrapper — LangGraph optional behind the same interface.*

<!--
SPEAKER NOTES: Stress ResponsesAgent over ad-hoc Flask/FastAPI agents for Databricks deployment.
-->

---

# Supervisor + Tool Routing

| Tool | Purpose | Databricks capability |
|------|---------|------------------------|
| `search_prospectus` | Mutual fund prospectus RAG | Mosaic AI Vector Search |
| `execute_sql` | Portfolio / drift / risk queries | Unity Catalog Gold + SQL warehouse |
| `python_exec` | Fractional share & rebalance math | UC function pattern (`system.ai.python_exec`) |
| `propose_rebalancing_trade` | Propose OMS order | MCP mock (managed OAuth in production) |

Agent chooses tools from the advisor’s natural language question.

<!--
SPEAKER NOTES: UI shows tool badges when tools fire — validate after P1 stream name fix.
-->

---

# Unity Catalog Functions

- **Pattern:** governed code execution for precise math (fractional shares, drift $ amounts)
- **POC tool:** `python_exec` — used whenever the model must not “mental math”
- **Production target:** `system.ai.python_exec` with `EXECUTE` grants on the serving principal

**Demo beat:** *“How many fractional shares to buy for $10,500 at $48.75?”*

<!--
SPEAKER NOTES: Be honest — local exec is primary for latency; UC grant path is documented in tools/README.md.
-->

---

# MCP + Order Management System

- **Mock tool:** `propose_rebalancing_trade` → status `PROPOSED`, fake order id
- **Intent:** Agent discovers/formats actions; credentials stay in **managed OAuth** (UC MCP)
- **Not in POC:** Live OMS execution (spec out of scope)

**Demo beat:** *“Propose a rebalancing trade for EJ-00001 to restore 65/35.”*

<!--
SPEAKER NOTES: Frame as “action pattern” — same governance story when swapping mock for real MCP connection.
-->

---

# Unity AI Gateway — Governance & Cost

- **Payload logging** → inference tables `wealth_copilot_gateway_*` in UC
- **Budget alerts** → ~**$50 / user** Unity AI Gateway spend (testing guardrail)
- **Tags** → `project=wealth-copilot` for attribution
- Applied on serving endpoint **`wealth-copilot-agent`**

> Visibility and alerts — not a hard spend kill-switch (platform behavior today).

<!--
SPEAKER NOTES: After a live query, optional SQL: SELECT * FROM workspace.wealth_copilot_poc.wealth_copilot_gateway_* LIMIT 5;
-->

---

# Lakeflow Orchestration (not Airflow)

| Job | Purpose |
|-----|---------|
| **WC-01** | Infrastructure / UC + AI governance |
| **WC-02** | Medallion portfolio pipeline |
| **WC-03** | Prospectus & market ingest + Silver |
| **WC-04** | Vector Search endpoint + index |
| **WC-05** | Log / register / serve Supervisor Agent |
| **WC-06** | Portfolio drift scan (scheduled) |

Defined in `resources/jobs/01_*.yml` … `06_*.yml` · Asset Bundle `databricks.yml`

<!--
SPEAKER NOTES: One slide — “jobs as code” for AI data prep and agent deploy.
-->

---

# MLflow 3 Evaluation

Mandatory built-in LLM judges (`evaluation/evaluate_supervisor_agent.py`):

1. **RelevanceToQuery** — answer addresses the advisor question
2. **RetrievalRelevance** — retrieved prospectus chunks are relevant
3. **Safety** — response avoids harmful content

Tracing on tool spans supports Review App and debugging.

```bash
uv sync --extra agent --extra eval
uv run python evaluation/evaluate_supervisor_agent.py
```

<!--
SPEAKER NOTES: Quality is a first-class platform concern, not a post-hoc spreadsheet.
-->

---

# Live Demo — Advisor UI

**Click path**

1. Open Streamlit app: `wealth-copilot-ui` (Databricks Apps URL in DEMO.md)
2. Confirm API healthy / UC schema in sidebar
3. Select client **EJ-00001** when asking portfolio questions
4. Watch **tool badges** as the Supervisor routes work

**Stack:** Streamlit UI → FastAPI `/api/v1/copilot/query` → `wealth-copilot-agent`

<!--
SPEAKER NOTES: Have the UI open before this slide. Fallback: local uvicorn + streamlit from README Quick Start.
-->

---

# Live Demo Script — Four Questions

| # | Ask | Expected tool(s) |
|---|-----|------------------|
| 1 | “What are the expense ratios and risks for large-cap equity funds?” | `search_prospectus` |
| 2 | “Show portfolio drift for client EJ-00001” | `execute_sql` |
| 3 | “How many fractional shares of the equity ETF at $48.75 to sell $10,500?” | `python_exec` |
| 4 | “Propose a rebalancing trade for EJ-00001 to restore 65/35” | `execute_sql` → `python_exec` → `propose_rebalancing_trade` |

Optional: peek inference table / MLflow trace after Q1–Q2.

<!--
SPEAKER NOTES: Pause after each answer; point at tool badges. If drift client has no alert, try another EJ-##### from Gold.
-->

---

# What We Proved

An **enterprise wealth agent** on Databricks is:

| Capability | Delivered in this POC |
|------------|------------------------|
| Trusted data | UC medallion + Gold drift tables |
| Grounded knowledge | Mosaic Vector Search on prospectuses |
| Reasoning | Foundation Model via Model Serving |
| Actions | Tools + MCP-style OMS proposal |
| Experience | Databricks Apps (NL advisor) |
| Governance | AI Gateway logging + spend budget |
| Quality | MLflow 3 judges + traces |

<!--
SPEAKER NOTES: Close the loop — not a demo chatbot; a governed AI product pattern.
-->

---

# Next Steps & Q&A

**Near-term**

- Real MCP OMS connection with managed OAuth
- Harden UC `system.ai.python_exec` as primary math path
- Continuous Vector Search sync / richer prospectus corpus

**Out of scope today (per Spec)**

- Production React UI · Live order execution · Agent Bricks migration

### Questions?

**Repo:** https://github.com/Nits02/wealth-copilot · **Runbook:** `DEMO.md` · **Pre-flight:** `PRE_DEMO_CHECKLIST.md`

<!--
SPEAKER NOTES: Leave URLs on screen. Offer deep-dive on Gateway SQL or MLflow eval if asked.
-->
