"""
Unity Catalog ``system.ai.python_exec`` tool wrapper (Step 3).

Executes governed Python code via the built-in Unity Catalog function
for fractional share math, rebalancing calculations, and other
sandboxed compute the Supervisor Agent delegates to a code interpreter.

On Databricks, ``system.ai.python_exec`` runs in a secure sandbox
managed by Unity Catalog with spend controls via AI Gateway.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)


def python_exec(code: str) -> str:
    """
    Execute Python code via the ``system.ai.python_exec`` Unity Catalog function.

    Parameters
    ----------
    code : str
        Python code to execute. Typically used for fractional share
        calculations, rebalancing math, or portfolio analytics that
        require precise numeric computation.

    Returns
    -------
    str
        JSON-encoded execution result containing stdout output and
        return value, or an error message if execution failed.

    Examples
    --------
    Fractional share calculation::

        python_exec('''
        portfolio_value = 100000
        target_equity_pct = 0.65
        share_price = 187.50
        target_equity_value = portfolio_value * target_equity_pct
        shares_to_buy = target_equity_value / share_price
        print(f"Target equity value: ${target_equity_value:,.2f}")
        print(f"Shares to buy (fractional): {shares_to_buy:.6f}")
        ''')
    """
    catalog = os.getenv("UNITY_CATALOG_NAME", "main")
    schema = os.getenv("UNITY_SCHEMA_NAME", "wealth_copilot_poc")
    warehouse_id = os.getenv("DATABRICKS_WAREHOUSE_ID")

    try:
        from databricks.sdk import WorkspaceClient

        w = WorkspaceClient()

        # Escape single quotes in the code for SQL embedding.
        escaped_code = code.replace("'", "\\'")
        statement = f"SELECT system.ai.python_exec('{escaped_code}')"

        if not warehouse_id:
            logger.warning(
                "DATABRICKS_WAREHOUSE_ID not set — cannot execute python_exec via SQL. "
                "Set the environment variable or run on a Databricks cluster."
            )
            return json.dumps({
                "error": "DATABRICKS_WAREHOUSE_ID not configured",
                "hint": "Set DATABRICKS_WAREHOUSE_ID to execute system.ai.python_exec.",
            })

        logger.info("Executing system.ai.python_exec via warehouse %s", warehouse_id)
        response = w.statement_execution.execute_statement(
            warehouse_id=warehouse_id,
            statement=statement,
            wait_timeout="120s",
            catalog=catalog,
            schema=schema,
        )

        status_state = getattr(response.status, "state", None) or str(response.status)
        if status_state == "SUCCEEDED" and response.result:
            rows = response.result.data_array or []
            output = rows[0][0] if rows and rows[0] else ""
            logger.info("python_exec succeeded")
            return json.dumps({"status": "success", "output": output})
        else:
            error_msg = getattr(response.status, "error", None)
            error_detail = str(error_msg) if error_msg else status_state
            logger.warning("python_exec failed: %s", error_detail)
            return json.dumps({"status": "error", "detail": error_detail})

    except Exception as exc:
        logger.warning("python_exec call failed: %s", exc)
        return json.dumps({
            "error": str(exc),
            "hint": "Ensure system.ai.python_exec is enabled and the serving "
                    "principal has EXECUTE permission.",
        })


# OpenAI function-calling schema for this tool.
PYTHON_EXEC_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "python_exec",
        "description": (
            "Execute Python code in a governed Unity Catalog sandbox "
            "(system.ai.python_exec). Use this tool for precise numeric "
            "calculations such as fractional share trading math, portfolio "
            "rebalancing computations, drift percentage calculations, and "
            "allocation adjustments. The code should print its results."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": (
                        "Python code to execute. Must print results to stdout. "
                        "Has access to standard library and numpy. "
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
