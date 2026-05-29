"""Agent tools for the Intelligent Wealth Co-Pilot (Step 3).

Provides tool functions and OpenAI-compatible schemas for the Supervisor Agent:
  - Vector Search retriever (prospectus_vector_index)
  - system.ai.python_exec wrapper (fractional share math)
  - Mock MCP OMS trade proposal (managed OAuth in production)
"""

from tools.mcp_oms.oms_mock import propose_rebalancing_trade
from tools.python_exec_tool import python_exec
from tools.vector_search_retriever import search_prospectus

__all__ = [
    "search_prospectus",
    "python_exec",
    "propose_rebalancing_trade",
]
