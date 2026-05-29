#!/usr/bin/env python3
"""
Agent evaluation — MLflow 3 with mandatory built-in judges (WealthCopilot_Spec.md §6).

Requires mlflow >= 3.1 and Databricks-managed judges for Safety / RetrievalRelevance.

Run::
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


def predict_fn(inputs: dict) -> dict:
    """Map eval dataset ``inputs`` → Supervisor ResponsesAgent → ``outputs``."""
    agent = WealthCopilotSupervisorAgent()
    question = inputs.get("question", "")
    request = ResponsesAgentRequest(
        input=[{"role": "user", "content": question}],
    )
    response = agent.predict(request)
    return {"output": response.output}


def main() -> None:
    mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT", "/Shared/wealth_copilot_poc/agent_eval"))

    eval_data = [
        {"inputs": {"question": "What is the drift status for client-001?"}},
        {"inputs": {"question": "Summarize prospectus risk for fund XYZ."}},
    ]

    # HARD REQUIREMENT (WealthCopilot_Spec.md): explicit built-in LLM judges
    scorers = [
        RelevanceToQuery(),
        RetrievalRelevance(),
        Safety(),
    ]

    results = genai_evaluate(
        data=eval_data,
        predict_fn=predict_fn,
        scorers=scorers,
    )

    print("Evaluation complete:", results)


if __name__ == "__main__":
    main()
