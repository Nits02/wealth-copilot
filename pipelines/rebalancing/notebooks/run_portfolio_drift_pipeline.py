# Databricks notebook source
# MAGIC %md
# MAGIC # WC-02: Data Pipeline — Portfolio Drift Medallion Pipeline
# MAGIC
# MAGIC Generates 25 dummy client portfolios (target **65/35** equity/fixed income),
# MAGIC simulates **per-client equity drift** (ranging ~1–8.5 pp) so that ~12 clients
# MAGIC exceed the **5 pp** alert threshold, and writes **Bronze → Silver → Gold** Delta
# MAGIC tables in Unity Catalog schema `wealth_copilot_poc`.
# MAGIC
# MAGIC **Prerequisites**
# MAGIC - Unity Catalog schema exists (`infrastructure/provision_unity_catalog_and_ai_governance.py`)
# MAGIC - Cluster or serverless with Delta + UC enabled

# COMMAND ----------

# MAGIC %md
# MAGIC ## Parameters

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace", "Unity Catalog")
dbutils.widgets.text("schema", "wealth_copilot_poc", "Schema")
dbutils.widgets.text("num_clients", "25", "Number of dummy EJ clients")
dbutils.widgets.text("drift_pp", "5.0", "Simulated equity drift (percentage points)")

# COMMAND ----------

import sys, os

# Adjust repo mount path for your workspace (Repos / Workspace files).
REPO_ROOT = "/Workspace/Users/sharmaniteshchand@gmail.com/wealth-copilot"
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
# Fallback: try CWD-based discovery for serverless environments.
_NB_DIR = os.path.dirname(os.path.abspath("__file__"))
_REPO_GUESS = os.path.abspath(os.path.join(_NB_DIR, "..", "..", ".."))
if _REPO_GUESS not in sys.path:
    sys.path.insert(0, _REPO_GUESS)

from pipelines.rebalancing.config import PipelineConfig
from pipelines.rebalancing.medallion_pipeline import PortfolioDriftMedallionPipeline
from pipelines.rebalancing.unity_catalog import ensure_schema, get_workspace_client

# COMMAND ----------

config = PipelineConfig(
    catalog=dbutils.widgets.get("catalog"),
    schema=dbutils.widgets.get("schema"),
    num_clients=int(dbutils.widgets.get("num_clients")),
    simulated_equity_drift_pp=float(dbutils.widgets.get("drift_pp")),
)

workspace = get_workspace_client()
ensure_schema(workspace, config)

pipeline = PortfolioDriftMedallionPipeline(spark, config)
written = pipeline.run()

for table in written.values():
    print(f"Wrote {table}")

# COMMAND ----------

display(spark.table(config.table("portfolio_drift_status")))

# COMMAND ----------

display(spark.table(config.table("gold_ej_portfolio_summary")))
