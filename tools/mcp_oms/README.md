# OMS mock MCP server (WealthCopilot_Spec.md §4)

Register an external **Order Management System (OMS) mock** in Unity Catalog via **MCP** with **managed OAuth** so secrets never reach the agent runtime.

## POC implementation (this repo)

The Supervisor Agent calls an **in-process mock** that mirrors the MCP tool contract:

| Tool | Module | Description |
|------|--------|-------------|
| `propose_rebalancing_trade` | [`oms_mock.py`](oms_mock.py) | Propose a rebalancing order (`status: PROPOSED`) |

Production intent: replace the local function with a **UC-registered MCP connection** (managed OAuth); the agent tool name stays the same.

## Steps (workspace UI — production MCP)

1. **Catalog Explorer** → register MCP connection (external server URL for mock OMS).
2. Choose **managed OAuth** credential storage (Databricks holds client secret).
3. Grant agent / serving identity `EXECUTE` on the MCP securable.
4. Point the Supervisor tool dispatch at the UC MCP tool instead of `oms_mock.propose_rebalancing_trade`.

Replace mock base URL with your integration endpoint when moving beyond POC.
