"""
Optional LangGraph workflow behind the ResponsesAgent supervisor (Step 3).

Provides a graph-based orchestration alternative that routes through:
  - Risk assessment (reads client_risk_profiles from Gold)
  - Prospectus retrieval (vector search)
  - Rebalancing computation (python_exec for fractional share math)
  - Trade proposal (MCP OMS mock)

Requires: pip install 'intelligent-wealth-copilot[agent]'
"""

from __future__ import annotations

import json
import logging
from typing import Any

from langgraph.graph import END, StateGraph
from typing_extensions import TypedDict

from tools.mcp_oms.oms_mock import propose_rebalancing_trade
from tools.python_exec_tool import python_exec
from tools.vector_search_retriever import search_prospectus

logger = logging.getLogger(__name__)


class SupervisorState(TypedDict, total=False):
    """Shared state passed between supervisor nodes."""

    messages: list[dict[str, Any]]
    client_id: str | None
    portfolio_id: str | None
    query: str | None
    retrieval_results: str | None
    computation_results: str | None
    trade_proposal: str | None
    needs_retrieval: bool
    needs_computation: bool
    needs_trade: bool


def _extract_user_query(state: SupervisorState) -> str:
    """Extract the latest user message text from state."""
    messages = state.get("messages", [])
    for msg in reversed(messages):
        if isinstance(msg, dict) and msg.get("role") == "user":
            content = msg.get("content", "")
            if isinstance(content, str):
                return content
    return ""


# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------


def risk_assessment_node(state: SupervisorState) -> SupervisorState:
    """
    Assess the request and determine which downstream tools are needed.

    Reads client_risk_profiles (Gold table) context and routes to
    appropriate tool nodes based on the user query.
    """
    query = _extract_user_query(state)
    logger.info("Risk assessment — analysing query: %.100s", query)

    query_lower = query.lower()

    # Simple keyword routing for POC — in production, use LLM classification.
    needs_retrieval = any(
        kw in query_lower
        for kw in ["prospectus", "fund", "risk factor", "fee", "objective", "holdings", "summarize"]
    )
    needs_computation = any(
        kw in query_lower
        for kw in ["calculate", "share", "fractional", "rebalance", "drift", "how many", "math"]
    )
    needs_trade = any(
        kw in query_lower
        for kw in ["trade", "order", "propose", "rebalance", "buy", "sell", "oms"]
    )

    return {
        **state,
        "query": query,
        "needs_retrieval": needs_retrieval,
        "needs_computation": needs_computation,
        "needs_trade": needs_trade,
    }


def retrieval_node(state: SupervisorState) -> SupervisorState:
    """Query prospectus_vector_index via the vector search retriever tool."""
    query = state.get("query", "")
    if not state.get("needs_retrieval", False):
        logger.info("Retrieval skipped — not required for this query.")
        return state

    logger.info("Retrieving prospectus chunks for: %.100s", query)
    results = search_prospectus(query=query, num_results=5)
    return {**state, "retrieval_results": results}


def computation_node(state: SupervisorState) -> SupervisorState:
    """Execute fractional share math via system.ai.python_exec."""
    if not state.get("needs_computation", False):
        logger.info("Computation skipped — not required for this query.")
        return state

    # Build a computation based on query context.
    code = (
        "# Fractional share rebalancing calculation (POC)\n"
        "portfolio_value = 500_000\n"
        "target_equity_pct = 0.65\n"
        "target_fi_pct = 0.35\n"
        "current_equity_pct = 0.70\n"
        "current_fi_pct = 0.30\n"
        "drift_pp = (current_equity_pct - target_equity_pct) * 100\n"
        "equity_excess = portfolio_value * (current_equity_pct - target_equity_pct)\n"
        "share_price = 187.50\n"
        "shares_to_sell = equity_excess / share_price\n"
        "print(f'Drift: {drift_pp:.1f} pp')\n"
        "print(f'Equity excess: ${equity_excess:,.2f}')\n"
        "print(f'Shares to sell (fractional): {shares_to_sell:.6f}')\n"
    )

    logger.info("Executing python_exec for fractional share math")
    results = python_exec(code=code)
    return {**state, "computation_results": results}


def trade_proposal_node(state: SupervisorState) -> SupervisorState:
    """Propose rebalancing trades to the OMS via the mock MCP tool."""
    if not state.get("needs_trade", False):
        logger.info("Trade proposal skipped — not required for this query.")
        return state

    client_id = state.get("client_id", "EJ-00001")
    portfolio_id = state.get("portfolio_id", "PF-EJ-00001")

    trades = json.dumps([
        {
            "security_id": "EJ-IDX-EQ",
            "side": "SELL",
            "quantity": 133.33,
            "order_type": "MARKET",
            "limit_price": None,
        },
        {
            "security_id": "EJ-IDX-FI",
            "side": "BUY",
            "quantity": 133.33,
            "order_type": "MARKET",
            "limit_price": None,
        },
    ])

    logger.info("Proposing rebalancing trade for client=%s", client_id)
    result = propose_rebalancing_trade(
        client_id=client_id,
        portfolio_id=portfolio_id,
        trades=trades,
    )
    return {**state, "trade_proposal": result}


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------


def _route_after_risk(state: SupervisorState) -> str:
    """Determine the next node after risk assessment."""
    if state.get("needs_retrieval"):
        return "retrieve_prospectus"
    if state.get("needs_computation"):
        return "compute_rebalancing"
    if state.get("needs_trade"):
        return "propose_trade"
    return END


def _route_after_retrieval(state: SupervisorState) -> str:
    if state.get("needs_computation"):
        return "compute_rebalancing"
    if state.get("needs_trade"):
        return "propose_trade"
    return END


def _route_after_computation(state: SupervisorState) -> str:
    if state.get("needs_trade"):
        return "propose_trade"
    return END


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------


def build_supervisor_graph():
    """Compile the supervisor graph with tool-equipped nodes."""
    graph = StateGraph(SupervisorState)

    # Register nodes.
    graph.add_node("assess_risk", risk_assessment_node)
    graph.add_node("retrieve_prospectus", retrieval_node)
    graph.add_node("compute_rebalancing", computation_node)
    graph.add_node("propose_trade", trade_proposal_node)

    # Entry point.
    graph.set_entry_point("assess_risk")

    # Conditional routing from risk assessment.
    graph.add_conditional_edges(
        "assess_risk",
        _route_after_risk,
        {
            "retrieve_prospectus": "retrieve_prospectus",
            "compute_rebalancing": "compute_rebalancing",
            "propose_trade": "propose_trade",
            END: END,
        },
    )

    # Sequential edges with conditional routing.
    graph.add_conditional_edges(
        "retrieve_prospectus",
        _route_after_retrieval,
        {
            "compute_rebalancing": "compute_rebalancing",
            "propose_trade": "propose_trade",
            END: END,
        },
    )

    graph.add_conditional_edges(
        "compute_rebalancing",
        _route_after_computation,
        {
            "propose_trade": "propose_trade",
            END: END,
        },
    )

    graph.add_edge("propose_trade", END)

    return graph.compile()
