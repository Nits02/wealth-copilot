#!/usr/bin/env bash
# =============================================================================
# Intelligent Wealth Co-Pilot — local environment bootstrap
# =============================================================================
# Uses uv (Python package manager) and the Databricks CLI to prepare a
# Python 3.11 virtual environment for local development and SDK scripts.
#
# PREREQUISITES (install once on your machine):
#   - uv:   curl -LsSf https://astral.sh/uv/install.sh | sh
#   - Databricks CLI v0.205+: https://docs.databricks.com/dev-tools/cli/
#
# WORKSPACE URL & AUTH (choose one path):
#   A) OAuth (recommended):  databricks auth login --host https://YOUR_WORKSPACE.cloud.databricks.com
#   B) PAT: copy .env.example → .env and set DATABRICKS_HOST + DATABRICKS_TOKEN
#
# RUN FROM REPO ROOT:
#   chmod +x scripts/setup_local_env.sh
#   ./scripts/setup_local_env.sh
# =============================================================================

set -euo pipefail

# Resolve repository root (parent of scripts/).
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

echo "==> Intelligent Wealth Co-Pilot — local setup"
echo "    Project root: ${ROOT_DIR}"

# --- 1. Ensure uv is available -------------------------------------------------
if ! command -v uv >/dev/null 2>&1; then
  echo "ERROR: 'uv' is not installed."
  echo "Install: curl -LsSf https://astral.sh/uv/install.sh | sh"
  exit 1
fi
echo "==> uv version: $(uv --version)"

# --- 2. Pin Python 3.11 and create/sync the virtual environment ----------------
# uv reads .python-version (3.11) and pyproject.toml dependencies.
echo "==> Creating Python 3.11 virtual environment and installing dependencies..."
uv python install 3.11
uv sync --python 3.11

# --- 3. Ensure Databricks CLI is available ---------------------------------------
if ! command -v databricks >/dev/null 2>&1; then
  echo "WARN: Databricks CLI not found in PATH."
  echo "Install: https://docs.databricks.com/dev-tools/cli/install"
else
  echo "==> Databricks CLI version: $(databricks --version 2>/dev/null || databricks version)"
fi

# --- 4. Environment file template ----------------------------------------------
if [[ ! -f "${ROOT_DIR}/.env" ]]; then
  cp "${ROOT_DIR}/.env.example" "${ROOT_DIR}/.env"
  echo "==> Created .env from .env.example — edit DATABRICKS_HOST and credentials."
else
  echo "==> .env already exists (not overwritten)."
fi

# --- 5. Databricks authentication profile (interactive, optional) --------------
# Inject YOUR workspace URL when prompted by the CLI.
if command -v databricks >/dev/null 2>&1; then
  echo ""
  echo "==> Databricks auth check"
  echo "    If not authenticated, run:"
  echo "      databricks auth login --host https://YOUR_WORKSPACE.cloud.databricks.com"
  echo ""
  if databricks auth describe 2>/dev/null | head -5; then
    echo "    (profile detected — see above)"
  else
    echo "    No active profile detected yet."
  fi
fi

# --- 6. Verify imports inside the uv environment -------------------------------
echo "==> Verifying Python packages..."
uv run python -c "
import databricks.sdk.version
import fastapi
import streamlit
import httpx
print('OK: databricks-sdk', databricks.sdk.version.__version__)
print('OK: fastapi', fastapi.__version__)
print('OK: streamlit', streamlit.__version__)
"

echo ""
echo "==> Setup complete."
echo ""
echo "Next steps:"
echo "  1. Edit .env with your workspace URL, account ID, and alert emails."
echo "  2. Provision Unity Catalog + AI Gateway governance:"
echo "       uv run python infrastructure/provision_unity_catalog_and_ai_governance.py"
echo "  3. (Optional) Agent + MLflow 3 eval extras:"
echo "       uv sync --extra agent --extra eval"
echo "  4. Run FastAPI API locally:"
echo "       uv run uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000"
echo "  5. Run Streamlit UI locally (separate terminal):"
echo "       uv run streamlit run apps/ui/streamlit_app.py"
echo "  6. Deploy bundle / Apps:"
echo "       databricks bundle deploy -t dev"
echo "  7. Deploy Databricks Apps:"
echo "       databricks apps deploy apps/api   # API app"
echo "       databricks apps deploy apps/ui    # UI app"
echo ""
