#!/usr/bin/env python3
"""
Evaluation-Driven Development — MLflow 3 with built-in LLM judges.

Comprehensive agent evaluation using ``mlflow.genai`` with:
  - Synthetic evaluation dataset shaped as ``inputs`` / ``expectations``
  - Built-in LLM-as-a-judge scorers: RelevanceToQuery, RetrievalRelevance, Safety
  - MLflow Tracing enabled for step-by-step tool call debugging

Requires::
    uv sync --extra eval --extra agent
    uv run python evaluation/evaluate_supervisor_agent.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Allow imports from repository root when executed as a script.
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import mlflow
from mlflow.genai import evaluate as genai_evaluate
from mlflow.genai.scorers import RelevanceToQuery, RetrievalRelevance, Safety
from mlflow.types.responses import ResponsesAgentRequest

from agents.supervisor.supervisor_agent import WealthCopilotSupervisorAgent

# ---------------------------------------------------------------------------
# Synthetic Evaluation Dataset — GenAI evaluate format
# Each row: {"inputs": {...}, "expectations": {...}}
# Covers: search_prospectus, python_exec, execute_sql, propose_rebalancing_trade
# ---------------------------------------------------------------------------

EVAL_DATASET: list[dict] = [
    # --- search_prospectus (Vector Search) ---
    {
        "inputs": {
            "question": "What are the investment objectives of the Edward Jones Core Bond Fund?",
        },
        "expectations": {
            "expected_response": (
                "The Edward Jones Core Bond Fund seeks current income consistent "
                "with preservation of capital by investing primarily in investment-"
                "grade fixed-income securities."
            ),
            "expected_tools": "search_prospectus",
        },
    },
    {
        "inputs": {
            "question": "What are the risk factors for the Edward Jones Balanced Growth Fund?",
        },
        "expectations": {
            "expected_response": (
                "Key risks include market risk, interest rate risk, credit risk, "
                "and liquidity risk. The fund may lose value in declining markets."
            ),
            "expected_tools": "search_prospectus",
        },
    },
    # --- execute_sql (Gold Table Queries) ---
    {
        "inputs": {
            "question": "What is the current drift status for client EJ-00001?",
        },
        "expectations": {
            "expected_response": (
                "Client EJ-00001 has a portfolio vs the 65/35 equity/fixed-income "
                "target. Report whether drift exceeds the 5pp threshold."
            ),
            "expected_tools": "execute_sql",
        },
    },
    {
        "inputs": {
            "question": "Show me the risk profile for client EJ-00002.",
        },
        "expectations": {
            "expected_response": (
                "Client EJ-00002 risk profile and target allocation from "
                "client_risk_profiles."
            ),
            "expected_tools": "execute_sql",
        },
    },
    {
        "inputs": {
            "question": "What is the current equity allocation for client EJ-00003?",
        },
        "expectations": {
            "expected_response": (
                "Current equity and fixed-income allocation for EJ-00003 from "
                "gold_ej_portfolio_summary."
            ),
            "expected_tools": "execute_sql",
        },
    },
    # --- python_exec (Calculations) ---
    {
        "inputs": {
            "question": (
                "If client EJ-00001 has $150,000 total portfolio value and needs "
                "to move from 72% equity to 65% equity target, how many dollars "
                "of equity should be sold?"
            ),
        },
        "expectations": {
            "expected_response": (
                "The client needs to sell $10,500 of equity. "
                "Calculation: (0.72 - 0.65) * $150,000 = $10,500."
            ),
            "expected_tools": "python_exec",
        },
    },
    {
        "inputs": {
            "question": (
                "Calculate the number of shares to sell if the equity ETF price "
                "is $48.75 and we need to reduce equity by $10,500."
            ),
        },
        "expectations": {
            "expected_response": (
                "Sell approximately 215.38 shares. "
                "Calculation: $10,500 / $48.75 ≈ 215.38 shares."
            ),
            "expected_tools": "python_exec",
        },
    },
    # --- propose_rebalancing_trade (MCP OMS) ---
    {
        "inputs": {
            "question": (
                "Propose a rebalancing trade for client EJ-00001 to bring them "
                "back to their 65/35 target allocation."
            ),
        },
        "expectations": {
            "expected_response": (
                "A rebalancing trade has been proposed for client EJ-00001 with "
                "PROPOSED status pending compliance review."
            ),
            "expected_tools": "propose_rebalancing_trade",
        },
    },
    {
        "inputs": {
            "question": (
                "Generate a sell order for $5,000 of equity for client EJ-00002."
            ),
        },
        "expectations": {
            "expected_response": (
                "A sell order for $5,000 of equity has been proposed for client "
                "EJ-00002 with PROPOSED status."
            ),
            "expected_tools": "propose_rebalancing_trade",
        },
    },
    # --- Multi-tool orchestration ---
    {
        "inputs": {
            "question": (
                "Rebalance client EJ-00001 to its target allocation. First check "
                "the drift, calculate the trade, and submit the order."
            ),
        },
        "expectations": {
            "expected_response": (
                "Completed rebalancing workflow: drift check, calculation, and "
                "OMS trade proposal for EJ-00001."
            ),
            "expected_tools": "execute_sql,python_exec,propose_rebalancing_trade",
        },
    },
    {
        "inputs": {
            "question": (
                "Look up the prospectus risk factors for the Core Bond Fund, then "
                "check the drift status for client EJ-00003."
            ),
        },
        "expectations": {
            "expected_response": (
                "Core Bond Fund risk factors plus EJ-00003 drift status from Gold."
            ),
            "expected_tools": "search_prospectus,execute_sql",
        },
    },
]


def predict_fn(inputs: dict) -> dict:
    """Map eval ``inputs`` → Supervisor ResponsesAgent → outputs for judges."""
    agent = WealthCopilotSupervisorAgent()
    question = inputs.get("question", "")
    request = ResponsesAgentRequest(
        input=[{"role": "user", "content": question}],
    )
    response = agent.predict(request)

    # Flatten assistant text for RelevanceToQuery / Safety scorers.
    answer_parts: list[str] = []
    for item in response.output or []:
        if isinstance(item, dict) and item.get("type") == "message":
            for block in item.get("content", []) or []:
                if isinstance(block, dict) and block.get("type") == "output_text":
                    answer_parts.append(block.get("text", ""))
        elif isinstance(item, dict) and item.get("role") == "assistant":
            content = item.get("content", "")
            if isinstance(content, str):
                answer_parts.append(content)

    return {
        "answer": "\n".join(p for p in answer_parts if p).strip() or str(response.output),
        "output": response.output,
    }


def main() -> None:
    mlflow.tracing.enable()

    experiment_name = os.getenv(
        "MLFLOW_EXPERIMENT", "/Shared/wealth_copilot_poc/agent_eval"
    )
    mlflow.set_experiment(experiment_name)
    print(f"MLflow Experiment: {experiment_name}")
    print(f"Evaluation dataset: {len(EVAL_DATASET)} rows (inputs/expectations)")
    print()

    scorers = [
        RelevanceToQuery(),
        RetrievalRelevance(),
        Safety(),
    ]
    print("Scorers:", [type(s).__name__ for s in scorers])
    print()

    print("Starting evaluation run...")
    results = genai_evaluate(
        data=EVAL_DATASET,
        predict_fn=predict_fn,
        scorers=scorers,
    )

    print()
    print("=" * 70)
    print("EVALUATION RESULTS")
    print("=" * 70)

    if hasattr(results, "metrics") and results.metrics:
        print()
        print("Aggregate Metrics:")
        print("-" * 40)
        for metric_name, metric_value in sorted(results.metrics.items()):
            print(f"  {metric_name}: {metric_value}")

    if hasattr(results, "tables") and results.tables:
        print()
        print("Per-Row Results:")
        print("-" * 40)
        for table_name, table_df in results.tables.items():
            print(f"\n  Table: {table_name}")
            print(table_df.to_string(index=False, max_colwidth=60))

    print()
    print("=" * 70)
    print("Evaluation complete. View full results in the MLflow UI.")
    print("=" * 70)


if __name__ == "__main__":
    main()
