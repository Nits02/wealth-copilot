# Agent tools (WealthCopilot_Spec.md §4)

## Unity Catalog Code Interpreter — `system.ai.python_exec`

Register the built-in UC tool so the Supervisor Agent can run governed Python for fractional-share math.

1. In the workspace, enable **AI Functions** / **Python exec** for catalog `workspace` (or your POC catalog).
2. Grant the serving principal `EXECUTE` on `system.ai.python_exec`.
3. Add the tool to your agent / Mosaic Agent Bricks configuration.

Example SQL grant (adjust principal):

```sql
GRANT EXECUTE ON FUNCTION system.ai.python_exec TO `wealth-copilot-serving-principal`;
```

## External MCP — OMS mock

See [mcp_oms/README.md](mcp_oms/README.md) for managed OAuth registration steps.
