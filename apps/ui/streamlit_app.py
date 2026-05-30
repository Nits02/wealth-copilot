"""
Streamlit frontend for the Intelligent Wealth Co-Pilot Databricks App.

Local run (API must be running on port 8000)::
    uv run streamlit run apps/ui/streamlit_app.py

In Databricks Apps, user identity is available via::
    st.context.headers.get("x-forwarded-access-token")
"""

from __future__ import annotations

import os

import httpx
import streamlit as st

# Page config must be the first Streamlit command.
st.set_page_config(
    page_title="Intelligent Wealth Co-Pilot",
    page_icon="💼",
    layout="wide",
)

# Base URL of the FastAPI app — local default; override in Databricks App env.
API_BASE = os.getenv("WEALTH_COPILOT_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def _auth_headers() -> dict[str, str]:
    """Build auth headers by forwarding the Databricks Apps user token."""
    headers: dict[str, str] = {}
    if hasattr(st, "context") and st.context.headers:
        token = st.context.headers.get("x-forwarded-access-token")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_runtime_config() -> dict:
    """Load catalog/schema metadata from the FastAPI ``/api/v1/config`` route."""
    try:
        response = httpx.get(
            f"{API_BASE}/api/v1/config", headers=_auth_headers(), timeout=10.0
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        return {"error": str(exc)}


def post_copilot_query(question: str, client_id: str | None) -> dict:
    """Call the governed copilot query endpoint on the FastAPI backend."""
    payload = {"question": question, "client_id": client_id or None}
    response = httpx.post(
        f"{API_BASE}/api/v1/copilot/query",
        json=payload,
        headers=_auth_headers(),
        timeout=60.0,
    )
    response.raise_for_status()
    return response.json()


def main() -> None:
    st.title("Intelligent Wealth Co-Pilot")
    st.caption("Databricks Apps POC — Streamlit UI + FastAPI + Unity Catalog + Unity AI Gateway")

    # Sidebar: connection status
    with st.sidebar:
        st.subheader("Runtime")
        st.code(f"API: {API_BASE}", language=None)
        config = fetch_runtime_config()
        if "error" in config:
            st.warning(f"API unreachable: {config['error']}")
            st.info("Start the API: `uv run uvicorn apps.api.main:app --reload`")
        else:
            st.success(f"UC: {config.get('catalog')}.{config.get('schema')}")

        st.divider()
        st.markdown(
            "**Auth (Databricks Apps)**  \n"
            "User token: `st.context.headers['x-forwarded-access-token']`"
        )

    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.subheader("Ask the co-pilot")
        client_id = st.text_input("Client ID (optional)", placeholder="client-001")
        question = st.text_area(
            "Question",
            placeholder="Summarize portfolio risk for this client vs. model portfolio...",
            height=140,
        )
        submit = st.button("Get insight", type="primary")

    with col_right:
        st.subheader("Response")
        if submit and question.strip():
            with st.spinner("Querying governed API..."):
                try:
                    result = post_copilot_query(question.strip(), client_id or None)
                    st.markdown(result.get("answer", ""))
                    sources = result.get("sources") or []
                    if sources:
                        st.caption("Sources: " + ", ".join(sources))
                except httpx.HTTPError as exc:
                    st.error(f"Request failed: {exc}")
        elif submit:
            st.warning("Enter a question first.")


if __name__ == "__main__":
    main()
