# OMS mock MCP server (WealthCopilot_Spec.md §4)

Register an external **Order Management System (OMS) mock** in Unity Catalog via **MCP** with **managed OAuth** so secrets never reach the agent runtime.

## Steps (workspace UI)

1. **Catalog Explorer** → register MCP connection (external server URL for mock OMS).
2. Choose **managed OAuth** credential storage (Databricks holds client secret).
3. Grant agent / serving identity `EXECUTE` on the MCP securable.
4. Attach MCP tools to the Supervisor Agent in Agent Bricks or ResponsesAgent tool registry.

## Mock tool contract (POC)

| Tool | Description |
|------|-------------|
| `place_fractional_order` | Submit fractional share order (mock) |
| `get_order_status` | Poll mock order state |

Replace mock base URL with your integration endpoint when moving beyond POC.
