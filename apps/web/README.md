# React UI (future)

WealthCopilot_Spec.md lists **Streamlit/React** as target frameworks.

- **POC UI**: `apps/ui/` (Streamlit) — deployed as a Databricks App today.
- **Production UI**: scaffold React here (Vite + TypeScript) calling `apps/api` under `/api/*`.

Do not implement React until product asks; keep API contracts stable in `apps/api/main.py`.
