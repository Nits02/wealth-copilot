"""
Mock MCP OMS tool — propose rebalancing trades to an external Order Management System (Step 3).

In production this tool is registered in Unity Catalog as an MCP connection
with **managed OAuth** so credentials are never exposed to the agent runtime
(see ``tools/mcp_oms/README.md``).

For the POC, this mock function simulates the OMS API and returns synthetic
order confirmations. Replace the mock base URL with a real integration
endpoint when moving beyond POC.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

logger = logging.getLogger(__name__)


def propose_rebalancing_trade(
    client_id: str,
    portfolio_id: str,
    trades: str,
) -> str:
    """
    Propose a set of rebalancing trades to the external Order Management System.

    This is a **mock** MCP tool for the POC. In production, it calls the real
    OMS endpoint via Unity Catalog MCP connection with managed OAuth.

    Parameters
    ----------
    client_id : str
        The client identifier (e.g. ``"EJ-00001"``).
    portfolio_id : str
        The portfolio to rebalance (e.g. ``"PF-EJ-00001"``).
    trades : str
        JSON-encoded list of trade instructions. Each trade should contain:
        ``{"security_id": str, "side": "BUY"|"SELL", "quantity": float,
          "order_type": "MARKET"|"LIMIT", "limit_price": float|null}``.

    Returns
    -------
    str
        JSON-encoded OMS response with order confirmation details.

    Examples
    --------
    ::

        propose_rebalancing_trade(
            client_id="EJ-00001",
            portfolio_id="PF-EJ-00001",
            trades='[{"security_id": "EJ-IDX-EQ", "side": "SELL", '
                   '"quantity": 15.5, "order_type": "MARKET", "limit_price": null}]',
        )
    """
    order_id = f"ORD-{uuid4().hex[:12].upper()}"
    timestamp = datetime.now(timezone.utc).isoformat()

    # Parse trade instructions.
    try:
        trade_list = json.loads(trades) if isinstance(trades, str) else trades
    except (json.JSONDecodeError, TypeError):
        return json.dumps({
            "error": "Invalid trades JSON",
            "hint": "Provide trades as a JSON array of trade objects.",
        })

    if not isinstance(trade_list, list) or not trade_list:
        return json.dumps({
            "error": "trades must be a non-empty JSON array",
        })

    # Build mock order legs with synthetic confirmations.
    order_legs = []
    for idx, trade in enumerate(trade_list):
        leg_id = f"{order_id}-LEG-{idx + 1}"
        order_legs.append({
            "leg_id": leg_id,
            "security_id": trade.get("security_id", "UNKNOWN"),
            "side": trade.get("side", "BUY"),
            "quantity": trade.get("quantity", 0),
            "order_type": trade.get("order_type", "MARKET"),
            "limit_price": trade.get("limit_price"),
            "status": "PROPOSED",
            "estimated_fill_price": trade.get("limit_price") or "MARKET",
        })

    response = {
        "order_id": order_id,
        "client_id": client_id,
        "portfolio_id": portfolio_id,
        "status": "PROPOSED",
        "submitted_at": timestamp,
        "legs": order_legs,
        "compliance_check": "PASSED",
        "mcp_connection": "unity_catalog.mcp_oms_mock",
        "note": (
            "Mock OMS response — POC only. In production this call "
            "routes through Unity Catalog MCP with managed OAuth."
        ),
    }

    logger.info(
        "Mock OMS trade proposed: order_id=%s client=%s legs=%d",
        order_id,
        client_id,
        len(order_legs),
    )
    return json.dumps(response, indent=2)


# OpenAI function-calling schema for this tool.
PROPOSE_TRADE_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "propose_rebalancing_trade",
        "description": (
            "Propose rebalancing trades to the external Order Management System (OMS) "
            "via the MCP connection in Unity Catalog. Use this tool after calculating "
            "the required trades to bring a portfolio back to its target allocation. "
            "The OMS will validate compliance and return a proposed order with leg details."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "client_id": {
                    "type": "string",
                    "description": "Client identifier (e.g. 'EJ-00001').",
                },
                "portfolio_id": {
                    "type": "string",
                    "description": "Portfolio identifier to rebalance (e.g. 'PF-EJ-00001').",
                },
                "trades": {
                    "type": "string",
                    "description": (
                        "JSON array of trade instructions. Each trade object must have: "
                        "security_id (str), side ('BUY' or 'SELL'), quantity (number), "
                        "order_type ('MARKET' or 'LIMIT'), limit_price (number or null)."
                    ),
                },
            },
            "required": ["client_id", "portfolio_id", "trades"],
            "additionalProperties": False,
        },
    },
}
