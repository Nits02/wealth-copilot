"""
Supervisor Agent — Step 3: OpenAI SDK + mlflow.pyfunc.ResponsesAgent (WealthCopilot_Spec.md §4).

Uses the OpenAI SDK to call the LLM via Databricks AI Gateway and orchestrates
three tools:
  1. ``search_prospectus`` — Vector Search retriever (prospectus_vector_index)
  2. ``python_exec`` — Unity Catalog ``system.ai.python_exec`` for fractional share math
  3. ``propose_rebalancing_trade`` — Mock MCP OMS tool (managed OAuth in production)

Deploy with MLflow 3 + Model Serving for Databricks Review App and tracing compatibility.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from collections.abc import Generator
from typing import Any

import mlflow
from mlflow.entities.span import SpanType
from mlflow.models import set_model
from mlflow.pyfunc import ResponsesAgent
from mlflow.types.responses import (
    ResponsesAgentRequest,
    ResponsesAgentResponse,
    ResponsesAgentStreamEvent,
)
from openai import OpenAI

# Tool implementations & schemas
from tools.mcp_oms.oms_mock import PROPOSE_TRADE_SCHEMA, propose_rebalancing_trade
from tools.python_exec_tool import EXECUTE_SQL_SCHEMA, PYTHON_EXEC_SCHEMA, execute_sql, python_exec
from tools.vector_search_retriever import SEARCH_PROSPECTUS_SCHEMA, search_prospectus

logger = logging.getLogger(__name__)

# Maximum tool-calling iterations to prevent runaway loops.
_MAX_TOOL_ITERATIONS = 10

# System prompt for the Wealth Co-Pilot Supervisor.
_SYSTEM_PROMPT = """\
You are the Intelligent Wealth Co-Pilot, a governed AI assistant for financial \
advisors on the Databricks platform. You help advisors understand portfolio \
drift, analyze mutual fund prospectuses, calculate fractional share trades, \
and propose rebalancing orders.

You have access to these tools:
1. **search_prospectus** — Search mutual fund prospectus documents in the \
   governed Vector Search index for risk factors, fees, objectives, and holdings.
2. **python_exec** — Execute Python code for precise fractional share math, \
   rebalancing calculations, and analytics. Code runs locally with math module.
3. **execute_sql** — Query portfolio data from Unity Catalog Gold tables. \
   Available tables: gold_ej_portfolio_summary, client_risk_profiles, \
   portfolio_drift_status, approved_instrument_catalog. \
   Use fully qualified names: workspace.wealth_copilot_poc.<table>.
4. **propose_rebalancing_trade** — Propose rebalancing trades to the external \
   Order Management System (OMS) via MCP. Use after calculating required trades.

Guidelines:
- Always ground answers in data retrieved from tools when available.
- For portfolio data (drift, allocations, risk profiles), use execute_sql to \
  query the Gold tables directly.
- For numeric calculations (shares, percentages, dollar amounts), use python_exec \
  for precision — do not perform mental math.
- When proposing trades, first get portfolio data with execute_sql, calculate \
  exact quantities with python_exec, then submit via propose_rebalancing_trade.
- Cite the source prospectus or fund when referencing prospectus data.
- Respect the Edward Jones 65/35 (equity/fixed-income) model portfolio target.
- Flag any portfolio drift exceeding the 5 percentage-point threshold.
- When asked about approved or available funds/instruments, query \
  approved_instrument_catalog for expense ratios, yield, risk ratings, and asset classes.
"""


def _build_openai_client() -> OpenAI:
    """
    Create an OpenAI client configured for Databricks AI Gateway.

    Authentication chain:
      1. DATABRICKS_HOST + DATABRICKS_TOKEN environment variables
      2. Databricks SDK default auth (service principal in Model Serving)
    """
    host = os.getenv("DATABRICKS_HOST", "")
    token = os.getenv("DATABRICKS_TOKEN", "")

    if not host or not token:
        # In Model Serving, the SDK resolves host and auth via service principal.
        try:
            from databricks.sdk import WorkspaceClient

            w = WorkspaceClient()
            host = host or w.config.host or ""
            if not token:
                # Use authenticate() to get OAuth token for service principal flows.
                headers = w.config.authenticate()
                auth_header = headers.get("Authorization", "")
                token = auth_header.replace("Bearer ", "") if auth_header else ""
        except Exception:
            logger.warning(
                "Cannot resolve DATABRICKS_HOST — OpenAI client may not "
                "connect to AI Gateway. Set DATABRICKS_HOST env var."
            )

    # Strip trailing slash for clean URL construction.
    host = host.rstrip("/")
    base_url = f"{host}/serving-endpoints" if host else None

    return OpenAI(api_key=token, base_url=base_url)


# Tool dispatch table: function name → callable.
_TOOL_DISPATCH: dict[str, Any] = {
    "search_prospectus": search_prospectus,
    "python_exec": python_exec,
    "execute_sql": execute_sql,
    "propose_rebalancing_trade": propose_rebalancing_trade,
}

# OpenAI function-calling schemas for all tools.
_TOOL_SCHEMAS: list[dict[str, Any]] = [
    SEARCH_PROSPECTUS_SCHEMA,
    PYTHON_EXEC_SCHEMA,
    EXECUTE_SQL_SCHEMA,
    PROPOSE_TRADE_SCHEMA,
]


class WealthCopilotSupervisorAgent(ResponsesAgent):
    """
    Supervisor Agent wrapped as ``mlflow.pyfunc.ResponsesAgent`` for Databricks
    deployment compatibility (Model Serving, Review App, MLflow tracing).

    Uses the **OpenAI SDK** to call the LLM via Databricks AI Gateway with
    function-calling tools for vector search, code execution, and OMS trade
    proposal.
    """

    def __init__(self, model_endpoint: str = "databricks-meta-llama-3-3-70b-instruct"):
        self.model_endpoint = model_endpoint
        self._client_instance = None

    @property
    def _client(self) -> OpenAI:
        """Lazy-init OpenAI client so credentials are resolved at call time, not import time."""
        if self._client_instance is None:
            self._client_instance = _build_openai_client()
        return self._client_instance

    # -----------------------------------------------------------------
    # ResponsesAgent interface
    # -----------------------------------------------------------------

    def predict(self, request: ResponsesAgentRequest) -> ResponsesAgentResponse:
        """Synchronous entrypoint required by Model Serving / Review App."""
        output_items: list[Any] = []
        for event in self.predict_stream(request):
            if event.type == "response.output_item.done" and event.item is not None:
                output_items.append(event.item)

        return ResponsesAgentResponse(
            output=output_items,
            custom_outputs={"supervisor": "wealth_copilot_poc"},
        )

    def predict_stream(
        self,
        request: ResponsesAgentRequest,
    ) -> Generator[ResponsesAgentStreamEvent, None, None]:
        """
        Streaming entrypoint — runs the OpenAI SDK tool-calling loop and
        yields ``ResponsesAgentStreamEvent`` items.
        """
        # Convert ResponsesAgent input → OpenAI chat messages.
        messages = self._build_chat_messages(request)

        try:
            # Run the tool-calling loop via OpenAI SDK.
            assistant_message, tool_events = self._run_tool_loop(messages)
        except Exception as exc:
            logger.exception("Tool loop failed")
            # Surface the error so we can diagnose in the response.
            text = f"[Agent error] {type(exc).__name__}: {exc}"
            yield ResponsesAgentStreamEvent(
                type="response.output_item.done",
                item={
                    "id": f"msg_{uuid.uuid4().hex[:12]}",
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": text}],
                },
            )
            return

        # Yield tool-call events first (so the caller sees tool usage).
        for event in tool_events:
            yield event

        # Yield the final assistant message.
        text = assistant_message.content or ""
        yield ResponsesAgentStreamEvent(
            type="response.output_item.done",
            item={
                "id": f"msg_{uuid.uuid4().hex[:12]}",
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": text}],
            },
        )

    # -----------------------------------------------------------------
    # OpenAI SDK tool-calling loop
    # -----------------------------------------------------------------

    def _build_chat_messages(
        self, request: ResponsesAgentRequest,
    ) -> list[dict[str, Any]]:
        """Convert ``ResponsesAgentRequest.input`` to OpenAI chat format."""
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": _SYSTEM_PROMPT},
        ]

        raw_input = request.input
        if isinstance(raw_input, str):
            messages.append({"role": "user", "content": raw_input})
        elif isinstance(raw_input, list):
            for item in raw_input:
                # Handle dict items (raw JSON input).
                if isinstance(item, dict):
                    role = item.get("role", "user")
                    content = item.get("content", "")
                # Handle MLflow Message objects (ResponsesAgent deserialization).
                elif hasattr(item, "role") and hasattr(item, "content"):
                    role = getattr(item, "role", "user")
                    content = getattr(item, "content", "")
                elif isinstance(item, str):
                    messages.append({"role": "user", "content": item})
                    continue
                else:
                    continue

                # Handle nested content blocks (Responses API format).
                if isinstance(content, list):
                    text_parts = []
                    for block in content:
                        if isinstance(block, dict) and block.get("type") in ("input_text", "output_text"):
                            text_parts.append(block.get("text", ""))
                        elif isinstance(block, str):
                            text_parts.append(block)
                        elif hasattr(block, "text"):
                            text_parts.append(getattr(block, "text", ""))
                    content = "\n".join(text_parts)
                messages.append({"role": role, "content": str(content)})

        return messages

    @mlflow.trace(span_type=SpanType.CHAIN, name="tool_loop")
    def _run_tool_loop(
        self,
        messages: list[dict[str, Any]],
    ) -> tuple[Any, list[ResponsesAgentStreamEvent]]:
        """
        Execute the OpenAI SDK chat completion with tool-calling loop.

        Returns the final assistant message and a list of tool-call stream
        events emitted during the loop.
        """
        tool_events: list[ResponsesAgentStreamEvent] = []

        for iteration in range(_MAX_TOOL_ITERATIONS):
            logger.info("Tool loop iteration %d, messages: %s", iteration + 1, json.dumps(messages[:2])[:500])

            response = self._client.chat.completions.create(
                model=self.model_endpoint,
                messages=messages,
                tools=_TOOL_SCHEMAS,
            )

            logger.info("LLM response: choices=%d finish=%s", len(response.choices), response.choices[0].finish_reason if response.choices else "none")

            choice = response.choices[0]
            assistant_msg = choice.message

            # Append the assistant message to the conversation.
            msg_dict: dict[str, Any] = {
                "role": "assistant",
                "content": assistant_msg.content or "",
            }
            if assistant_msg.tool_calls:
                msg_dict["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in assistant_msg.tool_calls
                ]
            messages.append(msg_dict)

            # If no tool calls, we're done.
            if not assistant_msg.tool_calls:
                return assistant_msg, tool_events

            # Dispatch each tool call.
            for tool_call in assistant_msg.tool_calls:
                tool_name = tool_call.function.name
                tool_args_raw = tool_call.function.arguments

                try:
                    tool_args = json.loads(tool_args_raw)
                except (json.JSONDecodeError, TypeError):
                    tool_args = {}

                logger.info("Dispatching tool: %s(%s)", tool_name, tool_args)
                result = self._dispatch_tool(tool_name, tool_args)

                # Add tool result to conversation.
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

                # Emit a stream event for each tool call (include name for UI badges).
                tool_events.append(
                    ResponsesAgentStreamEvent(
                        type="response.output_item.done",
                        item={
                            "id": f"fc_{uuid.uuid4().hex[:12]}",
                            "type": "function_call_output",
                            "call_id": tool_call.id,
                            "name": tool_name,
                            "output": result,
                        },
                    )
                )

        # Safety: return last assistant message if max iterations reached.
        logger.warning("Tool loop reached max iterations (%d)", _MAX_TOOL_ITERATIONS)
        return assistant_msg, tool_events

    @mlflow.trace(span_type=SpanType.TOOL)
    def _dispatch_tool(self, tool_name: str, tool_args: dict[str, Any]) -> str:
        """Route a tool call to the appropriate function."""
        handler = _TOOL_DISPATCH.get(tool_name)
        if handler is None:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})

        try:
            return handler(**tool_args)
        except Exception as exc:
            logger.exception("Tool %s raised an exception", tool_name)
            return json.dumps({"error": f"Tool execution failed: {exc}"})


# ---------------------------------------------------------------------------
# Register agent for ``mlflow models serve`` / bundle deployment.
# ---------------------------------------------------------------------------
agent = WealthCopilotSupervisorAgent()
set_model(agent)
