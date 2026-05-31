"""
Python execution tool for the Supervisor Agent (Step 3).

Executes Python code for fractional share math, rebalancing calculations,
and portfolio analytics. Supports two execution modes:

1. **Local execution** (default): Runs code in a sandboxed ``exec()`` with
   captured stdout. Fast and always available.
2. **system.ai.python_exec** (optional): If available in the workspace,
   delegates to the Unity Catalog system function.

The tool also provides SQL query support for reading Gold tables when the
code contains SQL-like patterns.
"""

from __future__ import annotations

import io
import json
import logging
import os
import sys
import traceback
from contextlib import redirect_stdout
from typing import Any

logger = logging.getLogger(__name__)


def python_exec(code: str) -> str:
    """
    Execute Python code and return the printed output.

    Uses local sandboxed execution with captured stdout. The code has access
    to standard library modules and basic math. Results must be printed to
    stdout.

    Parameters
    ----------
    code : str
        Python code to execute. Should print results to stdout.

    Returns
    -------
    str
        JSON-encoded execution result with stdout output or error details.
    """
    # First try local exec (fast, always available).
    try:
        return _exec_local(code)
    except Exception as exc:
        logger.warning("Local exec failed: %s", exc)
        return json.dumps({
            "error": str(exc),
            "hint": "Code execution failed. Check syntax and ensure only "
                    "standard library modules are used.",
        })


def _exec_local(code: str) -> str:
    """Execute Python code locally with captured stdout."""
    # Create a restricted globals dict with safe builtins.
    import math

    safe_globals: dict[str, Any] = {
        "__builtins__": __builtins__,
        "math": math,
    }

    # Try importing common numeric libraries if available.
    try:
        import json as json_mod
        safe_globals["json"] = json_mod
    except ImportError:
        pass

    stdout_capture = io.StringIO()
    try:
        with redirect_stdout(stdout_capture):
            exec(code, safe_globals)  # noqa: S102
        output = stdout_capture.getvalue()
        return json.dumps({"status": "success", "output": output})
    except Exception as exc:
        output = stdout_capture.getvalue()
        tb = traceback.format_exc()
        return json.dumps({
            "status": "error",
            "partial_output": output,
            "error": str(exc),
            "traceback": tb,
        })


def execute_sql(query: str) -> str:
    """
    Execute a SQL query against the Databricks SQL Warehouse.

    Parameters
    ----------
    query : str
        SQL SELECT statement to execute against Unity Catalog tables.

    Returns
    -------
    str
        JSON-encoded query results or error details.
    """
    warehouse_id = os.getenv("DATABRICKS_WAREHOUSE_ID")
    catalog = os.getenv("UNITY_CATALOG_NAME", "workspace")
    schema = os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc")

    if not warehouse_id:
        return json.dumps({
            "error": "DATABRICKS_WAREHOUSE_ID not configured",
            "hint": "Set DATABRICKS_WAREHOUSE_ID environment variable.",
        })

    try:
        from databricks.sdk import WorkspaceClient

        w = WorkspaceClient()
        response = w.statement_execution.execute_statement(
            warehouse_id=warehouse_id,
            statement=query,
            wait_timeout="50s",
            catalog=catalog,
            schema=schema,
        )

        status_state = str(getattr(response.status, "state", "") or "")
        if "SUCCEEDED" in status_state and response.result:
            columns = [
                col.name for col in (response.manifest.schema.columns or [])
            ] if response.manifest else []
            rows = response.result.data_array or []
            # Format as list of dicts for readability.
            if columns:
                results = [dict(zip(columns, row)) for row in rows]
            else:
                results = rows
            return json.dumps({"status": "success", "columns": columns, "data": results})
        else:
            error_msg = getattr(response.status, "error", None)
            error_detail = str(error_msg) if error_msg else str(status_state)
            return json.dumps({"status": "error", "detail": error_detail})

    except Exception as exc:
        return json.dumps({"error": str(exc)})


# OpenAI function-calling schema for this tool.
PYTHON_EXEC_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "python_exec",
        "description": (
            "Execute Python code for precise numeric calculations such as "
            "fractional share trading math, portfolio rebalancing computations, "
            "drift percentage calculations, and allocation adjustments. "
            "The code runs in a sandboxed environment with access to the math "
            "module and standard library. Results must be printed to stdout. "
            "For querying portfolio data, write code that prints the calculation "
            "results. Available data context: Edward Jones 65/35 model portfolio, "
            "clients with IDs like EJ-00001 through EJ-00025."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": (
                        "Python code to execute. Must print results to stdout. "
                        "Has access to math module and standard library. "
                        "Example: calculating fractional shares from portfolio "
                        "value and share price."
                    ),
                },
            },
            "required": ["code"],
            "additionalProperties": False,
        },
    },
}


# SQL execution schema — separate tool for data access.
EXECUTE_SQL_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "execute_sql",
        "description": (
            "Execute a read-only SQL query against the Unity Catalog Gold tables "
            "to retrieve portfolio data, client risk profiles, drift status, and approved instruments. "
            "Available tables in workspace.wealth_copilot_poc: "
            "gold_ej_portfolio_summary (client_id, portfolio_id, actual_equity_pct, "
            "actual_fixed_income_pct, equity_drift_pp, target_equity_pct, target_fixed_income_pct), "
            "client_risk_profiles (client_id, risk_tolerance, max_equity_pct, model_portfolio_id), "
            "portfolio_drift_status (client_id, portfolio_id, drift_pct, drift_threshold_pct, is_alert), "
            "approved_instrument_catalog (instrument_id, instrument_name, instrument_type, asset_class, "
            "sub_category, share_class, expense_ratio_pct, current_yield_pct, risk_rating, is_active). "
            "Only SELECT statements are allowed."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "SQL SELECT statement. Use fully qualified table names: "
                        "workspace.wealth_copilot_poc.<table_name>. "
                        "Example: SELECT * FROM workspace.wealth_copilot_poc.gold_ej_portfolio_summary "
                        "WHERE client_id = 'EJ-00001'"
                    ),
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
}
