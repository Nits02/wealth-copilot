#!/usr/bin/env bash
# Run after: databricks auth login --host <workspace> --profile default
# Follows DEMO.md + PRE_DEMO_CHECKLIST.md for provision + optional local apps.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

export DATABRICKS_CONFIG_PROFILE="${DATABRICKS_CONFIG_PROFILE:-default}"
if [[ -f .env ]]; then
  # shellcheck disable=SC1091
  set -a; source .env; set +a
fi
export DATABRICKS_CONFIG_PROFILE="${DATABRICKS_CONFIG_PROFILE:-default}"
export UNITY_CATALOG_NAME="${UNITY_CATALOG_NAME:-workspace}"
export UNITY_SCHEMA_NAME="${UNITY_SCHEMA_NAME:-wealth_copilot_poc}"

echo "==> Auth check ($DATABRICKS_CONFIG_PROFILE)"
databricks auth describe --profile "$DATABRICKS_CONFIG_PROFILE"

echo "==> Sync Databricks Git folder / Repos to main"
# Repo id from DEMO.md (update if your workspace uses a different Repos ID)
REPO_ID="${DATABRICKS_REPO_ID:-2506644168332764}"
databricks repos update "$REPO_ID" --branch main --profile "$DATABRICKS_CONFIG_PROFILE" || {
  echo "WARN: repos update failed — list repos and set DATABRICKS_REPO_ID:"
  databricks repos list --profile "$DATABRICKS_CONFIG_PROFILE" || true
}

echo "==> 1. UC schema + budget (skip empty gateway create; AI Gateway applied after agent exists)"
uv run python infrastructure/provision_unity_catalog_and_ai_governance.py --skip-endpoint

echo "==> 2. Medallion pipeline"
uv sync --extra cluster || true
uv run python -m pipelines.rebalancing.run_pipeline \
  --catalog "$UNITY_CATALOG_NAME" --schema "$UNITY_SCHEMA_NAME"

echo "==> 3. Prospectus ingest + Vector Search"
uv run python pipelines/bronze/ingest_prospectus_pdfs.py || true
uv run python pipelines/silver/chunk_prospectus_documents.py || true
uv run python -m vector_search.run_provision --wait-online || true

echo "==> 4. Bundle deploy (jobs + workspace files)"
databricks bundle validate -t dev --profile "$DATABRICKS_CONFIG_PROFILE"
databricks bundle deploy -t dev --profile "$DATABRICKS_CONFIG_PROFILE"

echo "==> 5. AI Gateway on wealth-copilot-agent (if endpoint exists)"
uv run python infrastructure/provision_unity_catalog_and_ai_governance.py || true

echo "==> Done. Open Streamlit Apps URL from DEMO.md / README, or locally:"
echo "    uv run uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000"
echo "    uv run streamlit run apps/ui/streamlit_app.py"
echo "Then follow PRE_DEMO_CHECKLIST.md"
