"""
FastAPI backend for the Intelligent Wealth Co-Pilot Databricks App.

Local run (after ./scripts/setup_local_env.sh)::
    uv run uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000

In Databricks Apps, ``app.yaml`` starts uvicorn on ``DATABRICKS_APP_PORT``.
Routes under ``/api/*`` are required for OAuth bearer token passthrough.
"""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx
from databricks.sdk.core import Config
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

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
    tools_used: list[dict[str, Any]] = Field(default_factory=list, description="Tools invoked during processing")


@app.get("/", include_in_schema=False)
async def root():
    """Redirect root to interactive API docs."""
    return RedirectResponse(url="/docs")


@app.get("/api/health", response_model=HealthResponse, tags=["health"])
async def healthcheck() -> HealthResponse:
    """Liveness probe for Databricks Apps and local development."""
    try:
        cfg = _databricks_config()
        return HealthResponse(status="ok", workspace_host=cfg.host)
    except Exception as exc:  # noqa: BLE001 — local/dev without valid CLI auth
        logger.warning("Health: Databricks config unavailable (%s)", exc)
        return HealthResponse(
            status="degraded",
            workspace_host=os.getenv("DATABRICKS_HOST"),
        )



AGENT_ENDPOINT = "wealth-copilot-agent"


@app.post("/api/v1/copilot/query", response_model=CopilotQueryResponse, tags=["copilot"])
async def copilot_query(body: CopilotQueryRequest, request: Request) -> CopilotQueryResponse:
    """
    Query the Wealth Co-Pilot agent via the Model Serving endpoint.

    Uses the caller's forwarded token (OBO) when running inside Databricks Apps,
    or falls back to SDK default credentials for local development.
    """
    # Use the app's service principal credentials for calling the serving endpoint.
    # The forwarded user token (OBO) has limited scopes and cannot call model-serving.
    cfg = _databricks_config()
    host = (cfg.host or "").rstrip("/")

    # Resolve token dynamically — supports OAuth / service principal flows.
    try:
        headers = cfg.authenticate()
        token = headers.get("Authorization", "").replace("Bearer ", "")
    except Exception:
        token = cfg.token or ""

    if not host or not token:
        raise HTTPException(status_code=500, detail="Databricks credentials not configured")

    # Build the prompt — include client_id as optional context.
    prompt = body.question
    if body.client_id:
        prompt = (
            f"{prompt}\n\n"
            f"[Advisor context: selected client is {body.client_id}. "
            f"Use this only if the question requires client-specific portfolio data. "
            f"For fund-level or general questions, ignore the client context.]"
        )

    # Call the agent serving endpoint using the Responses API format.
    url = f"{host}/serving-endpoints/{AGENT_ENDPOINT}/invocations"
    payload = {
        "input": [{"role": "user", "content": prompt}],
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
            )
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPStatusError as exc:
        logger.error("Agent endpoint error: %s %s", exc.response.status_code, exc.response.text)
        raise HTTPException(
            status_code=502,
            detail=f"Agent endpoint returned {exc.response.status_code}: {exc.response.text[:500]}",
        )
    except httpx.RequestError as exc:
        logger.error("Agent endpoint unreachable: %s", exc)
        raise HTTPException(status_code=502, detail=f"Agent endpoint unreachable: {exc}")

    # Extract the assistant's answer from the response.
    answer = _extract_answer(data)
    tools_used = _extract_tools_used(data)
    catalog = os.getenv("UNITY_CATALOG_NAME", "workspace")
    schema = os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc")
    return CopilotQueryResponse(
        answer=answer,
        sources=[f"{catalog}.{schema}", AGENT_ENDPOINT],
        tools_used=tools_used,
    )


def _extract_answer(data: dict) -> str:
    """Pull the final text answer from the agent response payload."""
    # Responses API format: data.output[] where role == "assistant"
    for item in reversed(data.get("output", [])):
        if item.get("role") == "assistant":
            # Content can be a list of content blocks or a string.
            content = item.get("content", "")
            if isinstance(content, list):
                parts = [c.get("text", "") for c in content if c.get("type") == "output_text"]
                return "\n".join(parts) if parts else str(content)
            return str(content)

    # Fallback: some endpoints return {"predictions": ...} or {"choices": ...}
    if "predictions" in data:
        preds = data["predictions"]
        if isinstance(preds, list) and preds:
            return str(preds[0])
        return str(preds)
    if "choices" in data:
        choices = data["choices"]
        if isinstance(choices, list) and choices:
            msg = choices[0].get("message", {})
            return msg.get("content", str(choices[0]))

    return str(data)


def _extract_tools_used(data: dict) -> list[dict[str, Any]]:
    """Extract tool call information from the agent response for UI display."""
    tools: list[dict[str, Any]] = []
    tool_names_map = {
        "search_prospectus": {"icon": "🔍", "label": "Prospectus Search (Vector Search)"},
        "python_exec": {"icon": "🐍", "label": "Python Execution (Calculations)"},
        "execute_sql": {"icon": "📊", "label": "SQL Query (Gold Tables)"},
        "propose_rebalancing_trade": {"icon": "📋", "label": "Trade Proposal (OMS)"},
    }

    for item in data.get("output", []):
        if item.get("type") != "function_call_output":
            continue

        call_id = item.get("call_id", "")
        output_preview = str(item.get("output", ""))[:200]
        tool_name = item.get("name") or item.get("tool") or ""

        # Prefer explicit tool name from the ResponsesAgent stream.
        if tool_name in tool_names_map:
            meta = tool_names_map[tool_name]
            tools.append({
                "icon": meta["icon"],
                "label": meta["label"],
                "tool": tool_name,
                "call_id": call_id,
                "output_preview": output_preview,
            })
            continue

        # Fallback: infer from output content (older agent builds).
        tool_info = {
            "icon": "⚙️",
            "label": "Tool Call",
            "call_id": call_id,
            "output_preview": output_preview,
        }
        if "chunk_text" in output_preview or "fund_name" in output_preview:
            meta = tool_names_map["search_prospectus"]
            tool_info.update({"icon": meta["icon"], "label": meta["label"], "tool": "search_prospectus"})
        elif "order_id" in output_preview or "PROPOSED" in output_preview:
            meta = tool_names_map["propose_rebalancing_trade"]
            tool_info.update({"icon": meta["icon"], "label": meta["label"], "tool": "propose_rebalancing_trade"})
        elif "columns" in output_preview or '"data"' in output_preview:
            meta = tool_names_map["execute_sql"]
            tool_info.update({"icon": meta["icon"], "label": meta["label"], "tool": "execute_sql"})
        elif "status" in output_preview or "result" in output_preview:
            meta = tool_names_map["python_exec"]
            tool_info.update({"icon": meta["icon"], "label": meta["label"], "tool": "python_exec"})

        tools.append(tool_info)

    return tools


@app.get("/api/v1/config", tags=["config"])
async def runtime_config() -> dict[str, Any]:
    """Expose non-secret runtime configuration to the Streamlit frontend."""
    return {
        "catalog": os.getenv("UNITY_CATALOG_NAME", "workspace"),
        "schema": os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc"),
        "api_version": "0.1.0",
    }
