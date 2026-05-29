# Monitoring & compliance (WealthCopilot_Spec.md §6)

## Unity AI Gateway payload logging

Enabled in `infrastructure/provision_unity_catalog_and_ai_governance.py` via:

- `AiGatewayInferenceTableConfig` → `{catalog}.wealth_copilot_poc` inference tables
- Prefix: `wealth_copilot_gateway`

Captures LLM requests/responses and MCP tool calls for audit.

## MLflow 3 tracing

Supervisor agent uses `@mlflow.trace` on `predict` / `predict_stream` for Review App compatibility.

## Agent evaluation

Run `evaluation/evaluate_supervisor_agent.py` with scorers:

- `RelevanceToQuery`
- `RetrievalRelevance`
- `Safety`
