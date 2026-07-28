"""
Vector Search retriever tool — queries the ``prospectus_vector_index`` (Step 3).

Uses the Databricks SDK Vector Search client to perform similarity search
against mutual fund prospectus chunks embedded in Mosaic AI Vector Search.

The index is provisioned by Step 2 (``vector_search/prospectus_vector_search.py``).
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import mlflow
from mlflow.entities.span import SpanType

logger = logging.getLogger(__name__)

# Index coordinates (must match Step 2 provisioning).
_DEFAULT_CATALOG = "workspace"
_DEFAULT_SCHEMA = "wealth_copilot_poc"
_DEFAULT_INDEX_NAME = "prospectus_vector_index"
_DEFAULT_COLUMNS = ["chunk_id", "chunk_text", "fund_name", "fund_symbol", "share_class"]
_DEFAULT_NUM_RESULTS = 5


def _index_fqn() -> str:
    catalog = os.getenv("UNITY_CATALOG_NAME", _DEFAULT_CATALOG)
    schema = os.getenv("UNITY_SCHEMA_NAME", _DEFAULT_SCHEMA)
    index = os.getenv("VECTOR_SEARCH_INDEX_NAME", _DEFAULT_INDEX_NAME)
    return f"{catalog}.{schema}.{index}"


@mlflow.trace(span_type=SpanType.RETRIEVER, name="search_prospectus")
def search_prospectus(
    query: str,
    num_results: int = _DEFAULT_NUM_RESULTS,
    filters: dict[str, Any] | None = None,
) -> str:
    """
    Search mutual fund prospectus documents via Mosaic AI Vector Search.

    Parameters
    ----------
    query : str
        Natural-language query describing the information to retrieve
        (e.g. "What are the risk factors for fund XYZ?").
    num_results : int
        Maximum number of matching chunks to return (default 5).
    filters : dict, optional
        Column-level filters passed to the index query
        (e.g. ``{"fund_symbol": "XYZ"}``).

    Returns
    -------
    str
        JSON-encoded list of matching prospectus chunks with metadata.
    """
    index_name = _index_fqn()
    columns = list(_DEFAULT_COLUMNS)

    try:
        from databricks.sdk import WorkspaceClient

        w = WorkspaceClient()
        response = w.vector_search_indexes.query_index(
            index_name=index_name,
            columns=columns,
            query_text=query,
            num_results=num_results,
            filters_json=json.dumps(filters) if filters else None,
        )

        results = []
        if response.result and response.result.data_array:
            col_names = [c.name for c in response.manifest.columns] if response.manifest else columns
            for row in response.result.data_array:
                results.append(dict(zip(col_names, row)))

        # Attach documents for MLflow RetrievalRelevance judges.
        try:
            span = mlflow.get_current_active_span()
            if span is not None:
                span.set_outputs(results)
                span.set_attributes({
                    "index": index_name,
                    "num_results": len(results),
                })
        except Exception:
            pass

        logger.info(
            "Vector search returned %d results for query: %.80s",
            len(results),
            query,
        )
        return json.dumps(results, indent=2)

    except Exception as exc:
        logger.warning("Vector search query failed: %s", exc)
        return json.dumps({
            "error": str(exc),
            "index": index_name,
            "hint": "Ensure the prospectus_vector_index is provisioned (Step 2) "
                    "and the workspace client is authenticated.",
        })


# OpenAI function-calling schema for this tool.
SEARCH_PROSPECTUS_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "search_prospectus",
        "description": (
            "Search mutual fund prospectus documents in the governed "
            "Mosaic AI Vector Search index. Use this tool to answer questions "
            "about fund risk factors, investment objectives, fees, holdings, "
            "share classes, and other prospectus content."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "Natural-language query describing the prospectus "
                        "information to retrieve."
                    ),
                },
                "num_results": {
                    "type": "integer",
                    "description": "Maximum number of matching chunks to return (default 5).",
                    "default": 5,
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
}
