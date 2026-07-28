# Pre-Demo Checklist

Run these checks **before** presenting Intelligent Wealth Co-Pilot. Aim for a green path on every section.

Catalog/schema defaults: **`workspace.wealth_copilot_poc`**.

---

## 1. Platform health (2–3 min)

| Check | How | Pass criteria |
|-------|-----|----------------|
| CLI auth | `databricks auth describe` (or your profile) | Active profile / host set |
| Agent endpoint | Serving UI or `databricks serving-endpoints get wealth-copilot-agent` | State READY / available |
| Vector Search | Catalog Explorer → `prospectus_vector_index` | Status **ONLINE** |
| SQL warehouse | Warehouse used by agent `DATABRICKS_WAREHOUSE_ID` | Running / can start |
| Apps | Open UI + API Databricks App URLs from [DEMO.md](DEMO.md) | Load without 5xx |

---

## 2. Data & drift (2 min)

In a SQL editor:

```sql
SELECT COUNT(*) AS clients FROM workspace.wealth_copilot_poc.client_risk_profiles;
SELECT client_id, drift_pct, is_alert
FROM workspace.wealth_copilot_poc.portfolio_drift_status
ORDER BY drift_pct DESC
LIMIT 10;
SELECT COUNT(*) AS chunks FROM workspace.wealth_copilot_poc.silver_prospectus_chunks;
```

| Check | Pass criteria |
|-------|----------------|
| Clients | ≈ 25 rows |
| Drift | At least one `is_alert = true` (note a `EJ-#####` for the live demo) |
| Prospectus chunks | > 0 (demo expects ~25) |

If drift is empty, re-run WC-02 / `python -m pipelines.rebalancing.run_pipeline`.

---

## 3. Advisor UI — four questions (5–8 min)

Open Streamlit **wealth-copilot-ui**. For portfolio questions, select a client that showed `is_alert` above.

| # | Question | Expect tool badge |
|---|----------|-------------------|
| 1 | What are the expense ratios and risks for large-cap equity funds? | Prospectus Search |
| 2 | Show portfolio drift for client EJ-00001 (or your alerted client) | SQL Query |
| 3 | How many fractional shares at $48.75 to sell $10,500 of equity? | Python Execution |
| 4 | Propose a rebalancing trade for EJ-00001 to restore 65/35 | SQL / Python / OMS |

If badges are wrong or missing, redeploy agent after the latest `supervisor_agent.py` (tool `name` in stream) and refresh the API app.

---

## 4. Governance peek (optional, 2 min)

After at least one agent query:

```sql
-- Adjust table name to the inference table created by AI Gateway
SHOW TABLES IN workspace.wealth_copilot_poc LIKE 'wealth_copilot_gateway*';
```

| Check | Pass criteria |
|-------|----------------|
| AI Gateway on agent | Endpoint `wealth-copilot-agent` has inference logging enabled (WC-05 step 5 / DEMO.md §6) |
| Rows appear | New request/response logged after a UI question (may lag a few minutes) |

Re-apply Gateway if needed:

```bash
uv run python infrastructure/provision_unity_catalog_and_ai_governance.py
# or re-run AI Gateway cell in agents/supervisor/deploy_agent.py
```

---

## 5. Evaluation (optional, pre-day)

```bash
uv sync --extra agent --extra eval
uv run python evaluation/evaluate_supervisor_agent.py
```

| Check | Pass criteria |
|-------|----------------|
| Scorers | RelevanceToQuery, RetrievalRelevance, Safety run without import errors |
| Traces | Tool / RETRIEVER spans visible in MLflow experiment |

---

## 6. Slides & click path

| Item | Ready? |
|------|:------:|
| [DEMO_SLIDES.md](DEMO_SLIDES.md) open / exported to PPT | ☐ |
| UI URL bookmarked + logged in | ☐ |
| Catalog Explorer tab for UC / VS | ☐ |
| Known alerted `client_id` written on sticky note | ☐ |
| Fallback: local `uvicorn` + `streamlit` from README | ☐ |

---

## Day-of order

1. Slides 1–15 (~20 min) — [DEMO_SLIDES.md](DEMO_SLIDES.md)  
2. Live UI four questions (~10 min)  
3. Optional Gateway / MLflow peek  
4. Q&A  

Full deploy commands: [DEMO.md](DEMO.md).
