"""
FastAPI backend for the Intelligent Wealth Co-Pilot Databricks App.

Local run (after ./scripts/setup_local_env.sh)::
    uv run uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000

In Databricks Apps, ``app.yaml`` starts uvicorn on ``DATABRICKS_APP_PORT``.
Routes under ``/api/*`` are required for OAuth bearer token passthrough.
"""

from __future__ import annotations

import os
from typing import Any

from databricks.sdk.core import Config
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Intelligent Wealth Co-Pilot API",
    description="Governed wealth insights API — Unity Catalog + Unity AI Gateway POC.",
    version="0.1.0",
)

# Allow Streamlit (local or Databricks App) to call this API during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _databricks_config() -> Config:
    """
  SDK Config auto-detects credentials in Databricks Apps.

  Locally, set::
      DATABRICKS_HOST=https://YOUR_WORKSPACE.cloud.databricks.com
      DATABRICKS_TOKEN=dapi...   # or use `databricks auth login`
  """
    return Config()


def _user_access_token(request: Request) -> str | None:
    """
  In Databricks Apps, the platform forwards the caller's token in this header.
  Use it for on-behalf-of SQL / model calls instead of the app's service identity.
  """
    return request.headers.get("x-forwarded-access-token")


class HealthResponse(BaseModel):
    status: str = "ok"
    workspace_host: str | None = None


class CopilotQueryRequest(BaseModel):
    """Example request body for a governed wealth insight query."""

    question: str = Field(..., description="Natural-language question from the advisor or client.")
    client_id: str | None = Field(None, description="Optional client identifier in UC.")


class CopilotQueryResponse(BaseModel):
    answer: str
    sources: list[str] = Field(default_factory=list)


@app.get("/", include_in_schema=False)
async def root():
    """Redirect root to interactive API docs."""
    return RedirectResponse(url="/docs")


@app.get("/api/health", response_model=HealthResponse, tags=["health"])
async def healthcheck() -> HealthResponse:
    """Liveness probe for Databricks Apps and local development."""
    cfg = _databricks_config()
    return HealthResponse(status="ok", workspace_host=cfg.host)


@app.post("/api/v1/copilot/query", response_model=CopilotQueryResponse, tags=["copilot"])
async def copilot_query(body: CopilotQueryRequest, request: Request) -> CopilotQueryResponse:
    """
  Placeholder inference route — wire to Unity AI Gateway / Agent endpoint next.

  Replace the stub below with::
      - Model serving ``serving_endpoints.query`` via SDK, or
      - ``mlflow.deployments`` client pointed at your PAYGO endpoint.
  """
    _ = _user_access_token(request)  # noqa: F841 — use for OBO calls in production
    warehouse_id = os.getenv("DATABRICKS_WAREHOUSE_ID", "not-configured")

    # Stub keeps local UI functional before models are registered.
    answer = (
        f"[POC stub] Received question for client={body.client_id!r}. "
        f"Wire this route to your Unity AI Gateway endpoint. "
        f"SQL warehouse id={warehouse_id}."
    )
    catalog = os.getenv("UNITY_CATALOG_NAME", "main")
    schema = os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc")
    return CopilotQueryResponse(
        answer=answer,
        sources=[f"{catalog}.{schema}"],
    )


@app.get("/api/v1/config", tags=["config"])
async def runtime_config() -> dict[str, Any]:
    """Expose non-secret runtime configuration to the Streamlit frontend."""
    return {
        "catalog": os.getenv("UNITY_CATALOG_NAME", "main"),
        "schema": os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc"),
        "api_version": "0.1.0",
    }
