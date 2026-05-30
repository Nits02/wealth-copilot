#!/usr/bin/env python3
"""
Evaluation-Driven Development — MLflow 3 with built-in LLM judges.

Comprehensive agent evaluation using ``mlflow.genai`` with:
  - Pandas DataFrame synthetic evaluation dataset
  - Ground-truth expected actions and retrieved context per query
  - Built-in LLM-as-a-judge scorers: RelevanceToQuery, RetrievalRelevance, Safety
  - MLflow Tracing enabled for step-by-step tool call debugging
  - Detailed metrics output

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
import pandas as pd
from mlflow.genai import evaluate as genai_evaluate
from mlflow.genai.scorers import RelevanceToQuery, RetrievalRelevance, Safety
from mlflow.types.responses import ResponsesAgentRequest

from agents.supervisor.supervisor_agent import WealthCopilotSupervisorAgent

# ---------------------------------------------------------------------------
# 1. Synthetic Evaluation Dataset (Pandas DataFrame)
# ---------------------------------------------------------------------------
# Each row contains: question, expected ground-truth actions, expected context.
# Covers all 4 agent tools: search_prospectus, python_exec, execute_sql,
# propose_rebalancing_trade.

EVAL_DATASET = pd.DataFrame(
    [
        # --- search_prospectus (Vector Search) ---
        {
            "question": "What are the investment objectives of the Edward Jones Core Bond Fund?",
            "expected_response": (
                "The Edward Jones Core Bond Fund seeks current income consistent "
                "with preservation of capital by investing primarily in investment-"
                "grade fixed-income securities."
            ),
            "expected_retrieved_context": (
                "Fund: EJ-IBOND | Prospectus section: Investment Objectives | "
                "The fund invests at least 80% of net assets in bonds and debt "
                "securities rated investment grade or higher."
            ),
            "expected_tools": "search_prospectus",
        },
        {
            "question": "What are the risk factors for the Edward Jones Balanced Growth Fund?",
            "expected_response": (
                "Key risks include market risk, interest rate risk, credit risk, "
                "and liquidity risk. The fund may lose value in declining markets."
            ),
            "expected_retrieved_context": (
                "Fund: EJ-BGROW | Prospectus section: Principal Risks | "
                "Market risk, interest rate risk, credit/default risk, "
                "foreign investment risk, liquidity risk."
            ),
            "expected_tools": "search_prospectus",
        },
        # --- execute_sql (Gold Table Queries) ---
        {
            "question": "What is the current drift status for client EJ-00001?",
            "expected_response": (
                "Client EJ-00001 has a Moderate risk profile with a 65/35 "
                "equity/fixed-income target. Current equity allocation has "
                "drifted beyond the 5pp threshold, triggering a rebalance flag."
            ),
            "expected_retrieved_context": (
                "Table: gold_portfolio_drift_status | client_id: EJ-00001 | "
                "risk_profile: Moderate | target_equity_pct: 65 | "
                "target_fi_pct: 35 | drift_exceeds_threshold: true"
            ),
            "expected_tools": "execute_sql",
        },
        {
            "question": "Show me the risk profile for client EJ-00002.",
            "expected_response": (
                "Client EJ-00002 has an Aggressive risk profile with a target "
                "allocation of 80% equity and 20% fixed income."
            ),
            "expected_retrieved_context": (
                "Table: client_risk_profiles | client_id: EJ-00002 | "
                "risk_profile: Aggressive | target_equity_pct: 80 | "
                "target_fi_pct: 20"
            ),
            "expected_tools": "execute_sql",
        },
        {
            "question": "What is the current equity allocation for client EJ-00003?",
            "expected_response": (
                "Client EJ-00003 has a Conservative risk profile. Their current "
                "equity allocation and fixed-income allocation are retrieved from "
                "the portfolio summary table."
            ),
            "expected_retrieved_context": (
                "Table: gold_ej_portfolio_summary | client_id: EJ-00003 | "
                "risk_profile: Conservative | target_equity_pct: 40 | "
                "target_fi_pct: 60"
            ),
            "expected_tools": "execute_sql",
        },
        # --- python_exec (Calculations) ---
        {
            "question": (
                "If client EJ-00001 has $150,000 total portfolio value and needs "
                "to move from 72% equity to 65% equity target, how many dollars "
                "of equity should be sold?"
            ),
            "expected_response": (
                "The client needs to sell $10,500 of equity. "
                "Calculation: (0.72 - 0.65) * $150,000 = $10,500."
            ),
            "expected_retrieved_context": "",
            "expected_tools": "python_exec",
        },
        {
            "question": (
                "Calculate the number of shares to sell if the equity ETF price "
                "is $48.75 and we need to reduce equity by $10,500."
            ),
            "expected_response": (
                "Sell approximately 215.38 shares. "
                "Calculation: $10,500 / $48.75 ≈ 215.38 shares."
            ),
            "expected_retrieved_context": "",
            "expected_tools": "python_exec",
        },
        # --- propose_rebalancing_trade (MCP OMS) ---
        {
            "question": (
                "Propose a rebalancing trade for client EJ-00001 to bring them "
                "back to their 65/35 target allocation."
            ),
            "expected_response": (
                "A rebalancing trade has been proposed for client EJ-00001: "
                "SELL equity to reduce from current overweight back to 65% target, "
                "BUY fixed income to increase to 35% target. Order submitted to "
                "OMS with PROPOSED status pending compliance review."
            ),
            "expected_retrieved_context": (
                "OMS response: order_id generated | client_id: EJ-00001 | "
                "legs: [{action: SELL, asset_class: equity}, "
                "{action: BUY, asset_class: fixed_income}] | "
                "status: PROPOSED | compliance_check: PASS"
            ),
            "expected_tools": "propose_rebalancing_trade",
        },
        {
            "question": (
                "Generate a sell order for $5,000 of equity for client EJ-00002."
            ),
            "expected_response": (
                "A sell order for $5,000 of equity has been proposed for client "
                "EJ-00002. The order is in PROPOSED status pending compliance "
                "approval."
            ),
            "expected_retrieved_context": (
                "OMS response: order_id generated | client_id: EJ-00002 | "
                "legs: [{action: SELL, asset_class: equity, notional: 5000}] | "
                "status: PROPOSED"
            ),
            "expected_tools": "propose_rebalancing_trade",
        },
        # --- Multi-tool orchestration ---
        {
            "question": (
                "Rebalance Mr. Smith's portfolio (client EJ-00001) to its target "
                "allocation. First check the drift, calculate the trade, and "
                "submit the order."
            ),
            "expected_response": (
                "I have completed the rebalancing workflow for client EJ-00001: "
                "1) Queried drift status — equity is overweight vs 65% target. "
                "2) Calculated required sell amount using python_exec. "
                "3) Proposed rebalancing trade via OMS — order PROPOSED, "
                "compliance PASS."
            ),
            "expected_retrieved_context": (
                "Step 1: execute_sql → gold_portfolio_drift_status for EJ-00001 | "
                "Step 2: python_exec → calculated sell/buy amounts | "
                "Step 3: propose_rebalancing_trade → OMS order submitted"
            ),
            "expected_tools": "execute_sql,python_exec,propose_rebalancing_trade",
        },
        {
            "question": (
                "Look up the prospectus risk factors for the Core Bond Fund, then "
                "check if client EJ-00003 holds that fund and what their drift "
                "status is."
            ),
            "expected_response": (
                "The Core Bond Fund (EJ-IBOND) has risks including interest rate "
                "risk, credit risk, and liquidity risk. Client EJ-00003's "
                "portfolio and drift status have been retrieved from Gold tables."
            ),
            "expected_retrieved_context": (
                "Step 1: search_prospectus → EJ-IBOND risk factors | "
                "Step 2: execute_sql → portfolio_drift_status for EJ-00003"
            ),
            "expected_tools": "search_prospectus,execute_sql",
        },
    ]
)


# ---------------------------------------------------------------------------
# 2. Predict Function — wraps the ResponsesAgent
# ---------------------------------------------------------------------------

def predict_fn(inputs: dict) -> dict:
    """Map eval dataset ``inputs`` → Supervisor ResponsesAgent → ``outputs``."""
    agent = WealthCopilotSupervisorAgent()
    question = inputs.get("question", "")
    request = ResponsesAgentRequest(
        input=[{"role": "user", "content": question}],
    )
    response = agent.predict(request)
    return {"output": response.output}


# ---------------------------------------------------------------------------
# 3. Main — Configure & Run Evaluation
# ---------------------------------------------------------------------------

def main() -> None:
    # Enable MLflow Tracing to log step-by-step tool calls for debugging
    mlflow.tracing.enable()

    experiment_name = os.getenv(
        "MLFLOW_EXPERIMENT", "/Shared/wealth_copilot_poc/agent_eval"
    )
    mlflow.set_experiment(experiment_name)
    print(f"MLflow Experiment: {experiment_name}")
    print(f"Evaluation dataset: {len(EVAL_DATASET)} rows")
    print(f"Columns: {list(EVAL_DATASET.columns)}")
    print()

    # Built-in LLM-as-a-judge scorers (mandatory per WealthCopilot_Spec.md §6)
    scorers = [
        RelevanceToQuery(),
        RetrievalRelevance(),
        Safety(),
    ]
    print("Scorers:", [type(s).__name__ for s in scorers])
    print()

    # Run evaluation against the ResponsesAgent
    print("Starting evaluation run...")
    results = genai_evaluate(
        data=EVAL_DATASET,
        predict_fn=predict_fn,
        scorers=scorers,
    )

    # ---------------------------------------------------------------------------
    # 4. Output Detailed Evaluation Metrics
    # ---------------------------------------------------------------------------
    print()
    print("=" * 70)
    print("EVALUATION RESULTS")
    print("=" * 70)

    # Aggregate metrics
    if hasattr(results, "metrics") and results.metrics:
        print()
        print("Aggregate Metrics:")
        print("-" * 40)
        for metric_name, metric_value in sorted(results.metrics.items()):
            print(f"  {metric_name}: {metric_value}")

    # Per-row results table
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
