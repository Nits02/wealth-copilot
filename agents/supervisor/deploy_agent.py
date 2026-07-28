# Databricks notebook source
# MAGIC %md
# MAGIC # WC-05: AI Pipeline — Deploy Supervisor Agent
# MAGIC
# MAGIC Logs the WealthCopilot Supervisor Agent as an MLflow model,
# MAGIC registers it in Unity Catalog, and deploys to a Model Serving endpoint.
# MAGIC
# MAGIC **Prerequisites**:
# MAGIC - WC-02: Medallion pipeline (tables populated)
# MAGIC - WC-04: Vector Search index ONLINE
# MAGIC - Databricks-managed LLM endpoint available

# COMMAND ----------

# MAGIC %pip install mlflow>=3.1 openai>=1.0 databricks-sdk>=0.44.0 langgraph databricks-vectorsearch -q
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

import sys, os

dbutils.widgets.text(
    "repo_root",
    "",
    "Repo root on Workspace (blank = auto-detect from this notebook path)",
)
dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema", "wealth_copilot_poc")
dbutils.widgets.text("model_name", "wealth_copilot_supervisor_agent")
dbutils.widgets.text("warehouse_id", "4e6d9aa33e2d3195")
dbutils.widgets.text("endpoint_name", "wealth-copilot-agent")

_widget_repo = dbutils.widgets.get("repo_root").strip()
if _widget_repo:
    REPO_ROOT = _widget_repo.rstrip("/")
else:
    REPO_ROOT = None
    try:
        _nb = (
            dbutils.notebook.entry_point.getDbutils()
            .notebook()
            .getContext()
            .notebookPath()
            .get()
        )
        # e.g. /Users/.../wealth-copilot/agents/supervisor/deploy_agent
        if "/agents/" in _nb:
            REPO_ROOT = "/Workspace/" + _nb.strip("/").split("/agents/")[0]
    except Exception as e:
        print(f"Notebook path detect failed: {e}")
    if not REPO_ROOT:
        _nb_dir = os.path.dirname(os.path.abspath("__file__"))
        REPO_ROOT = os.path.abspath(os.path.join(_nb_dir, "..", ".."))

if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
print(f"REPO_ROOT = {REPO_ROOT}")

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
model_name = dbutils.widgets.get("model_name")
warehouse_id = dbutils.widgets.get("warehouse_id")
endpoint_name = dbutils.widgets.get("endpoint_name")

registered_model_name = f"{catalog}.{schema}.{model_name}"

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Set environment variables for the agent tools

# COMMAND ----------

os.environ["UNITY_CATALOG_NAME"] = catalog
os.environ["UNITY_SCHEMA_NAME"] = schema
os.environ["DATABRICKS_WAREHOUSE_ID"] = warehouse_id

# Set host and token so the agent's OpenAI client can authenticate.
try:
    ctx = dbutils.notebook.entry_point.getDbutils().notebook().getContext()
    os.environ["DATABRICKS_HOST"] = ctx.apiUrl().get()
    os.environ["DATABRICKS_TOKEN"] = ctx.apiToken().get()
    print(f"DATABRICKS_HOST set to {os.environ['DATABRICKS_HOST']}")
    print("DATABRICKS_TOKEN set from notebook context")
except Exception as e:
    print(f"Could not extract host/token from notebook context: {e}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Log the agent as an MLflow model

# COMMAND ----------

import mlflow
from databricks.sdk import WorkspaceClient

mlflow.set_registry_uri("databricks-uc")

# Ensure the parent workspace directory exists for the MLflow experiment.
w = WorkspaceClient()
experiment_path = f"/Shared/{schema}/supervisor_agent"
parent_dir = f"/Shared/{schema}"
try:
    w.workspace.mkdirs(parent_dir)
    print(f"Created workspace directory: {parent_dir}")
except Exception:
    print(f"Workspace directory already exists: {parent_dir}")

mlflow.set_experiment(experiment_path)

print(f"Experiment: {experiment_path}")
print(f"Model registry: {registered_model_name}")

# COMMAND ----------

from mlflow.models.resources import DatabricksVectorSearchIndex, DatabricksServingEndpoint

# Declare resources the agent depends on — required for Model Serving permissions.
resources = [
    DatabricksVectorSearchIndex(
        index_name=f"{catalog}.{schema}.prospectus_vector_index",
    ),
    DatabricksServingEndpoint(
        endpoint_name="databricks-meta-llama-3-3-70b-instruct",
    ),
]

# COMMAND ----------

input_example = {
    "input": [
        {"role": "user", "content": "What is the drift status for client-001?"}
    ]
}

with mlflow.start_run(run_name="supervisor_agent_deploy") as run:
    model_info = mlflow.pyfunc.log_model(
        artifact_path="supervisor_agent",
        python_model=os.path.join(REPO_ROOT, "agents", "supervisor", "supervisor_agent.py"),
        code_paths=[
            os.path.join(REPO_ROOT, "tools"),
        ],
        input_example=input_example,
        resources=resources,
        pip_requirements=[
            "mlflow>=3.1",
            "openai>=1.0",
            "databricks-sdk>=0.44.0",
        ],
    )
    print(f"Model logged: {model_info.model_uri}")
    run_id = run.info.run_id

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Register the model in Unity Catalog

# COMMAND ----------

from mlflow import MlflowClient

client = MlflowClient()

# Ensure the registered model exists in Unity Catalog.
try:
    client.get_registered_model(registered_model_name)
    print(f"Registered model already exists: {registered_model_name}")
except Exception:
    client.create_registered_model(
        name=registered_model_name,
        description="Wealth CoPilot Supervisor Agent",
    )
    print(f"Created registered model: {registered_model_name}")

# Register model version
mv = client.create_model_version(
    name=registered_model_name,
    source=model_info.model_uri,
    run_id=run_id,
)
print(f"Registered model version: {registered_model_name} v{mv.version}")

# Set alias for deployment
client.set_registered_model_alias(
    name=registered_model_name,
    alias="champion",
    version=mv.version,
)
print(f"Alias 'champion' → v{mv.version}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Deploy to Model Serving endpoint

# COMMAND ----------

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import (
    EndpointCoreConfigInput,
    ServedEntityInput,
)

w = WorkspaceClient()

served_entities = [
    ServedEntityInput(
        entity_name=registered_model_name,
        entity_version=mv.version,
        workload_size="Small",
        scale_to_zero_enabled=True,
        environment_vars={
            "UNITY_CATALOG_NAME": catalog,
            "UNITY_SCHEMA_NAME": schema,
            "DATABRICKS_WAREHOUSE_ID": warehouse_id,
        },
    )
]

# Check if endpoint already exists
try:
    existing = w.serving_endpoints.get(endpoint_name)
    print(f"Endpoint '{endpoint_name}' already exists — updating...")
    w.serving_endpoints.update_config(
        name=endpoint_name,
        served_entities=served_entities,
    )
except Exception:
    print(f"Creating serving endpoint: {endpoint_name}")
    w.serving_endpoints.create(
        name=endpoint_name,
        config=EndpointCoreConfigInput(
            name=endpoint_name,
            served_entities=served_entities,
        ),
    )

print(f"Serving endpoint '{endpoint_name}' deployment initiated.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Enable Unity AI Gateway payload logging on the agent endpoint

# COMMAND ----------

from databricks.sdk.service.serving import (
    AiGatewayConfig,
    AiGatewayInferenceTableConfig,
)

try:
    w.serving_endpoints.put_ai_gateway(
        name=endpoint_name,
        ai_gateway=AiGatewayConfig(
            inference_table_config=AiGatewayInferenceTableConfig(
                enabled=True,
                catalog_name=catalog,
                schema_name=schema,
                table_name_prefix="wealth_copilot_gateway",
            ),
        ),
    )
    print(
        f"AI Gateway payload logging enabled on '{endpoint_name}' → "
        f"{catalog}.{schema}.wealth_copilot_gateway_*"
    )
except Exception as e:
    print(
        f"AI Gateway configure deferred (endpoint may still be provisioning): {e}\n"
        "Re-run this cell later or use DEMO.md §6 / infrastructure provisioner."
    )

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. Smoke test — query the agent locally (before endpoint is ready)

# COMMAND ----------

from agents.supervisor.supervisor_agent import WealthCopilotSupervisorAgent
from mlflow.types.responses import ResponsesAgentRequest

agent = WealthCopilotSupervisorAgent()

test_request = ResponsesAgentRequest(
    input=[{"role": "user", "content": "What are the risk factors for the Edward Jones Large Cap Index Fund?"}]
)

try:
    response = agent.predict(test_request)
    for item in response.output:
        if isinstance(item, dict) and item.get("type") == "message":
            for content in item.get("content", []):
                if isinstance(content, dict) and content.get("type") == "output_text":
                    print(content["text"][:500])
        elif hasattr(item, "content"):
            for c in item.content:
                print(getattr(c, "text", str(c))[:500])
    print("\nAgent smoke test PASSED")
except Exception as e:
    print(f"Agent smoke test error (may be expected if LLM endpoint not available): {e}")
