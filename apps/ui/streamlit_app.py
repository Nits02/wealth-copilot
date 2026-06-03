"""
Streamlit frontend for the Intelligent Wealth Co-Pilot Databricks App.

Local run (API must be running on port 8000)::
    uv run streamlit run apps/ui/streamlit_app.py

In Databricks Apps, user identity is available via::
    st.context.headers.get("x-forwarded-access-token")
"""

from __future__ import annotations

import os
import time

import httpx
import streamlit as st

# Page config must be the first Streamlit command.
st.set_page_config(
    page_title="Intelligent Wealth Co-Pilot",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Base URL of the FastAPI app — local default; override in Databricks App env.
API_BASE = os.getenv("WEALTH_COPILOT_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

# ---------------------------------------------------------------------------
# Suggested questions for quick access
# ---------------------------------------------------------------------------
SUGGESTED_QUESTIONS = [
    {
        "icon": "🔍",
        "label": "Prospectus Risk Factors",
        "question": "What are the risk factors for the Edward Jones Large Cap Index Fund?",
        "client_id": "EJ-00001",
    },
    {
        "icon": "📊",
        "label": "Portfolio Drift Analysis",
        "question": "Show me the portfolio drift for client EJ-00001 and tell me if rebalancing is needed",
        "client_id": "EJ-00001",
    },
    {
        "icon": "📈",
        "label": "Client Allocation Check",
        "question": "What is the current equity allocation for client EJ-00002 vs the 65/35 target?",
        "client_id": "EJ-00002",
    },
    {
        "icon": "⚠️",
        "label": "Drift Alerts",
        "question": "Which clients have portfolio drift exceeding the 5% threshold?",
        "client_id": "EJ-00001",
    },
    {
        "icon": "📋",
        "label": "Rebalancing Trade",
        "question": "Propose a rebalancing trade for client EJ-00001 to bring them back to the 65/35 target allocation",
        "client_id": "EJ-00001",
    },
    {
        "icon": "🏦",
        "label": "Fund Comparison",
        "question": "Compare the Edward Jones Large Cap Index Fund with the Balanced 65/35 Portfolio Fund",
        "client_id": "EJ-00001",
    },
]

# ---------------------------------------------------------------------------
# Custom CSS for a polished look
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    /* Header styling */
    .main-header {
        background: linear-gradient(135deg, #1a237e 0%, #283593 50%, #3949ab 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        color: white;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .main-header h1 {
        color: white !important;
        margin: 0;
        font-size: 1.8rem;
    }
    .main-header p {
        color: rgba(255,255,255,0.85);
        margin: 0.3rem 0 0 0;
        font-size: 0.95rem;
    }

    /* Suggested question cards */
    .suggestion-card {
        background: #f8f9fa;
        border: 1px solid #e9ecef;
        border-radius: 10px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.5rem;
        cursor: pointer;
        transition: all 0.2s ease;
    }
    .suggestion-card:hover {
        background: #e3f2fd;
        border-color: #90caf9;
        transform: translateY(-1px);
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }

    /* Tool call badges */
    .tool-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 500;
        margin-right: 0.5rem;
        margin-bottom: 0.3rem;
    }
    .tool-badge-search { background: #e3f2fd; color: #1565c0; border: 1px solid #90caf9; }
    .tool-badge-python { background: #fff3e0; color: #e65100; border: 1px solid #ffcc02; }
    .tool-badge-sql { background: #e8f5e9; color: #2e7d32; border: 1px solid #a5d6a7; }
    .tool-badge-trade { background: #fce4ec; color: #c62828; border: 1px solid #ef9a9a; }

    /* Response card */
    .response-card {
        background: #ffffff;
        border: 1px solid #e0e0e0;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 2px 12px rgba(0,0,0,0.04);
    }

    /* Status indicators */
    .status-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        margin-right: 6px;
    }
    .status-online { background: #4caf50; }
    .status-offline { background: #f44336; }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: #fafafa;
    }

    /* Hide default streamlit header */
    header[data-testid="stHeader"] {
        background: transparent;
    }

    /* Chat history styling */
    .chat-message {
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    .chat-user {
        background: #e3f2fd;
        border-left: 4px solid #1976d2;
    }
    .chat-assistant {
        background: #f5f5f5;
        border-left: 4px solid #7b1fa2;
    }

    /* Sequence diagram styling */
    .seq-diagram {
        background: #f8f9fa;
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin: 0.8rem 0;
        font-family: 'Segoe UI', system-ui, sans-serif;
    }
    .seq-title {
        font-weight: 600;
        font-size: 0.9rem;
        margin-bottom: 0.7rem;
        color: #333;
    }
    .seq-participants {
        display: flex;
        justify-content: space-between;
        margin-bottom: 0.3rem;
    }
    .seq-participant {
        text-align: center;
        font-size: 0.72rem;
        font-weight: 600;
        padding: 0.3rem 0.5rem;
        border-radius: 6px;
        min-width: 70px;
        border: 2px solid;
    }
    .seq-p-user { background: #e3f2fd; color: #1565c0; border-color: #90caf9; }
    .seq-p-agent { background: #e8f5e9; color: #2e7d32; border-color: #a5d6a7; }
    .seq-p-tool { background: #fff3e0; color: #e65100; border-color: #ffcc80; }
    .seq-p-data { background: #f3e5f5; color: #6a1b9a; border-color: #ce93d8; }
    .seq-p-llm { background: #fce4ec; color: #c62828; border-color: #ef9a9a; }
    .seq-step {
        display: flex;
        align-items: center;
        margin: 0.35rem 0;
        font-size: 0.78rem;
    }
    .seq-num {
        min-width: 22px;
        height: 22px;
        border-radius: 50%;
        background: #1976d2;
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.65rem;
        font-weight: 700;
        margin-right: 0.5rem;
        flex-shrink: 0;
    }
    .seq-arrow {
        flex-grow: 1;
        height: 1px;
        background: repeating-linear-gradient(90deg, #9e9e9e 0, #9e9e9e 4px, transparent 4px, transparent 8px);
        margin: 0 0.4rem;
        position: relative;
    }
    .seq-arrow::after {
        content: '▶';
        position: absolute;
        right: -6px;
        top: -7px;
        color: #616161;
        font-size: 0.6rem;
    }
    .seq-msg {
        font-size: 0.72rem;
        color: #424242;
        padding: 0.15rem 0.4rem;
        background: #ffffff;
        border-radius: 4px;
        border: 1px solid #e0e0e0;
        white-space: nowrap;
    }
    .flow-agent { background: #e8f5e9; color: #2e7d32; border: 1px solid #a5d6a7; }
    .flow-llm { background: #fce4ec; color: #c62828; border: 1px solid #ef9a9a; }

    /* Formula card */
    .formula-card {
        background: linear-gradient(135deg, #e8eaf6 0%, #f3e5f5 100%);
        border: 1px solid #c5cae9;
        border-radius: 10px;
        padding: 1rem;
        margin-top: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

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
    except httpx.HTTPError:
        return {"error": "API unreachable"}


def post_copilot_query(question: str, client_id: str | None) -> dict:
    """Call the governed copilot query endpoint on the FastAPI backend."""
    payload = {"question": question, "client_id": client_id or None}
    response = httpx.post(
        f"{API_BASE}/api/v1/copilot/query",
        json=payload,
        headers=_auth_headers(),
        timeout=120.0,
    )
    response.raise_for_status()
    return response.json()


def get_tool_badge_class(tool_name: str) -> str:
    """Map tool name to CSS badge class."""
    mapping = {
        "search_prospectus": "tool-badge-search",
        "python_exec": "tool-badge-python",
        "execute_sql": "tool-badge-sql",
        "propose_rebalancing_trade": "tool-badge-trade",
    }
    return mapping.get(tool_name, "tool-badge-python")


def _build_flow_html(tools: list[dict]) -> str:
    """Build a vertical sequence diagram based on tools invoked."""
    if not tools:
        return ""

    tool_names = {t.get("tool", "") for t in tools}

    def _step(num: int, msg: str) -> str:
        return (
            f'<div class="seq-step">'
            f'<span class="seq-num">{num}</span>'
            f'<span class="seq-msg">{msg}</span>'
            f'</div>'
        )

    # Build tool-specific sequence steps
    sequences: list[str] = []

    if "search_prospectus" in tool_names:
        steps = [
            _step(1, "👤 User → 🧠 Supervisor Agent: question about fund/prospectus"),
            _step(2, "🧠 Supervisor → 🔍 search_prospectus(): invoke Vector Search tool"),
            _step(3, "🔍 VS Retriever → 📐 Vector Search Index: similarity search on Silver chunks"),
            _step(4, "📐 VS Index → 🔍 VS Retriever: return top-k matching prospectus chunks"),
            _step(5, "🔍 VS Retriever → 🧠 Supervisor: RAG context (chunked text)"),
            _step(6, "🧠 Supervisor → 🤖 LLM (Llama 3.3 70B): synthesize answer from chunks"),
            _step(7, "🤖 LLM → 🧠 Supervisor → 👤 User: governed response"),
        ]
        participants = (
            '<span class="seq-participant seq-p-user">👤 User</span>'
            '<span class="seq-participant seq-p-agent">🧠 Supervisor</span>'
            '<span class="seq-participant seq-p-tool">🔍 VS Retriever</span>'
            '<span class="seq-participant seq-p-data">📐 VS Index</span>'
            '<span class="seq-participant seq-p-llm">🤖 LLM</span>'
        )
        sequences.append((participants, steps))

    if "execute_sql" in tool_names:
        steps = [
            _step(1, "👤 User → 🧠 Supervisor Agent: question about client/portfolio data"),
            _step(2, "🧠 Supervisor → 📊 execute_sql(): generate & run SQL query"),
            _step(3, "📊 SQL Tool → 🥇 Gold Tables (UC): query via Serverless SQL Warehouse"),
            _step(4, "🥇 Gold Tables → 📊 SQL Tool: return result rows"),
            _step(5, "📊 SQL Tool → 🧠 Supervisor: structured query results"),
            _step(6, "🧠 Supervisor → 🤖 LLM (Llama 3.3 70B): interpret results"),
            _step(7, "🤖 LLM → 🧠 Supervisor → 👤 User: governed response"),
        ]
        participants = (
            '<span class="seq-participant seq-p-user">👤 User</span>'
            '<span class="seq-participant seq-p-agent">🧠 Supervisor</span>'
            '<span class="seq-participant seq-p-tool">📊 SQL Tool</span>'
            '<span class="seq-participant seq-p-data">🥇 Gold Tables</span>'
            '<span class="seq-participant seq-p-llm">🤖 LLM</span>'
        )
        sequences.append((participants, steps))

    if "python_exec" in tool_names:
        steps = [
            _step(1, "👤 User → 🧠 Supervisor Agent: calculation request"),
            _step(2, "🧠 Supervisor → 🐍 python_exec(): generate & execute code"),
            _step(3, "🐍 Python Sandbox → 🧠 Supervisor: execution results"),
            _step(4, "🧠 Supervisor → 🤖 LLM (Llama 3.3 70B): interpret results"),
            _step(5, "🤖 LLM → 🧠 Supervisor → 👤 User: governed response"),
        ]
        participants = (
            '<span class="seq-participant seq-p-user">👤 User</span>'
            '<span class="seq-participant seq-p-agent">🧠 Supervisor</span>'
            '<span class="seq-participant seq-p-tool">🐍 Python</span>'
            '<span class="seq-participant seq-p-llm">🤖 LLM</span>'
        )
        sequences.append((participants, steps))

    if "propose_rebalancing_trade" in tool_names:
        steps = [
            _step(1, "👤 User → 🧠 Supervisor Agent: rebalancing request"),
            _step(2, "🧠 Supervisor → 📋 propose_trade(): build trade order"),
            _step(3, "📋 Trade Tool → 📦 OMS (Mock): submit proposed order"),
            _step(4, "📦 OMS → 📋 Trade Tool: order confirmation (PROPOSED)"),
            _step(5, "📋 Trade Tool → 🧠 Supervisor: trade details"),
            _step(6, "🧠 Supervisor → 🤖 LLM (Llama 3.3 70B): format response"),
            _step(7, "🤖 LLM → 🧠 Supervisor → 👤 User: governed response"),
        ]
        participants = (
            '<span class="seq-participant seq-p-user">👤 User</span>'
            '<span class="seq-participant seq-p-agent">🧠 Supervisor</span>'
            '<span class="seq-participant seq-p-tool">📋 Trade</span>'
            '<span class="seq-participant seq-p-data">📦 OMS</span>'
            '<span class="seq-participant seq-p-llm">🤖 LLM</span>'
        )
        sequences.append((participants, steps))

    if not sequences:
        return ""

    html = '<div class="seq-diagram"><div class="seq-title">📋 Sequence Diagram — End-to-End Flow</div>'
    for participants, steps in sequences:
        html += f'<div class="seq-participants">{participants}</div>'
        html += '<div style="border-top: 1px solid #e0e0e0; margin: 0.4rem 0;"></div>'
        for s in steps:
            html += s
        if len(sequences) > 1:
            html += '<div style="border-top: 1px dashed #bdbdbd; margin: 0.5rem 0;"></div>'
    html += '</div>'
    return html


# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "selected_client" not in st.session_state:
    st.session_state.selected_client = "EJ-00001"


# ---------------------------------------------------------------------------
# Main layout
# ---------------------------------------------------------------------------

def main() -> None:
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>💼 Intelligent Wealth Co-Pilot</h1>
        <p>Governed AI Assistant for Financial Advisors • Databricks Data Intelligence Platform</p>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar
    with st.sidebar:
        st.markdown("[![Databricks](https://img.shields.io/badge/Databricks-Serverless-FF3621?logo=databricks&logoColor=white&style=for-the-badge)](https://databricks.com)")
        st.markdown("---")

        # Connection status
        st.markdown("### 🔌 System Status")
        config = fetch_runtime_config()
        if "error" not in config:
            st.markdown(f'<span class="status-dot status-online"></span> **API Connected**', unsafe_allow_html=True)
            st.caption(f"Unity Catalog: `{config.get('catalog')}.{config.get('schema')}`")
        else:
            st.markdown(f'<span class="status-dot status-offline"></span> **API Offline**', unsafe_allow_html=True)
            st.caption("Start: `uv run uvicorn apps.api.main:app --reload`")

        st.markdown("---")

        # Client selector — all 25 clients
        st.markdown("### 👤 Client Context")
        _RISK_CYCLE = ["Conservative", "Moderate", "Aggressive"]
        _RISK_META = {
            "Conservative": ("50%", "🟢"),
            "Moderate": ("65%", "🟡"),
            "Aggressive": ("80%", "🔴"),
        }
        client_options = {}
        for _i in range(1, 26):
            _cid = f"EJ-{_i:05d}"
            _risk = _RISK_CYCLE[_i % 3]
            client_options[_cid] = f"{_cid} — {_risk}"
        selected = st.selectbox(
            "Select Client",
            options=list(client_options.keys()),
            format_func=lambda x: client_options[x],
            index=0,
            key="client_selector",
        )
        st.session_state.selected_client = selected

        # Client info card
        _sel_idx = int(selected.split("-")[1])
        risk = _RISK_CYCLE[_sel_idx % 3]
        max_eq, emoji = _RISK_META[risk]
        st.info(f"{emoji} **Risk Tolerance:** {risk}\n\n📊 **Max Equity:** {max_eq}\n\n🎯 **Model:** 65/35 Balanced")

        st.markdown("---")

        # Tools legend
        st.markdown("### 🛠️ Available Tools")
        st.markdown("""
        - 🔍 **Prospectus Search** — Vector Search RAG
        - 📊 **SQL Query** — Gold Table Analytics
        - 🐍 **Python Exec** — Calculations
        - 📋 **Trade Proposal** — OMS Integration
        """)

        st.markdown("---")

        # Drift Formula Explanation
        st.markdown("### 📐 Drift Formula")
        st.markdown("""
        <div class="formula-card">
        <b>Portfolio Drift %</b> measures how far a client's
        actual allocation has moved from the target model.<br><br>
        <code>drift_pct = |actual_equity% − target_equity%|</code><br><br>
        <b>Example:</b> If target is 65% equity and actual
        is 68.3%, then drift = <b>3.3%</b>.<br><br>
        <b>Alert Rule:</b> drift_pct ≥ <code>threshold</code>
        (default <b>5%</b>) triggers a rebalancing alert.
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        if st.button("🗑️ Clear Chat History", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

    # Main content area
    col_main, col_suggestions = st.columns([3, 1])

    with col_suggestions:
        st.markdown("### 💡 Quick Queries")
        st.caption("Click to auto-fill")

        for idx, sq in enumerate(SUGGESTED_QUESTIONS):
            if st.button(
                f"{sq['icon']} {sq['label']}",
                key=f"suggestion_{idx}",
                use_container_width=True,
            ):
                st.session_state.selected_client = sq["client_id"]
                st.session_state["prefill_question"] = sq["question"]
                st.rerun()

    with col_main:
        # Chat history display
        if st.session_state.chat_history:
            st.markdown("### 💬 Conversation")
            for entry in st.session_state.chat_history:
                # User message
                with st.chat_message("user"):
                    st.markdown(f"**[{entry.get('client_id', 'N/A')}]** {entry['question']}")

                # Assistant response
                with st.chat_message("assistant"):
                    st.markdown(entry["answer"])

                    # Show tools used
                    tools = entry.get("tools_used", [])
                    if tools:
                        tool_html = ""
                        for t in tools:
                            badge_class = get_tool_badge_class(t.get("tool", ""))
                            tool_html += f'<span class="tool-badge {badge_class}">{t.get("icon", "⚙️")} {t.get("label", "Tool")}</span>'
                        st.markdown(f"**Tools invoked:** {tool_html}", unsafe_allow_html=True)

                    # End-to-end flow visualization
                    flow_html = _build_flow_html(tools)
                    if flow_html:
                        st.markdown(flow_html, unsafe_allow_html=True)

                    # Sources
                    sources = entry.get("sources", [])
                    if sources:
                        st.caption(f"📎 Sources: {' • '.join(sources)}")

            st.markdown("---")

        # Input area
        st.markdown("### 🎯 Ask the Wealth Co-Pilot")

        # Handle prefilled question from suggestion
        prefill = st.session_state.get("prefill_question", "")

        question = st.text_area(
            "Your question",
            value=prefill,
            placeholder="e.g., What is the portfolio drift for client EJ-00001? Is rebalancing needed?",
            height=100,
            label_visibility="collapsed",
            key="question_input",
        )

        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])
        with col_btn1:
            submit = st.button("🚀 Get Insights", type="primary", use_container_width=True)
        with col_btn2:
            st.caption(f"Client: **{st.session_state.selected_client}**")

        # Use the prefill value if user hasn't typed anything new
        effective_question = question.strip() if question.strip() else prefill.strip()
        # Clear the prefill after we've captured the effective question
        if "prefill_question" in st.session_state and submit:
            del st.session_state["prefill_question"]

        if submit and effective_question:
            client_id = st.session_state.selected_client

            # Show processing status with tool indicators
            with st.status("🤖 Processing your query...", expanded=True) as status:
                st.write("📡 Connecting to Wealth Co-Pilot Agent...")
                time.sleep(0.3)
                st.write(f"👤 Client context: **{client_id}**")
                st.write("🔄 Agent is analyzing and selecting tools...")

                try:
                    result = post_copilot_query(effective_question, client_id)

                    # Show which tools were called
                    tools_used = result.get("tools_used", [])
                    if tools_used:
                        for t in tools_used:
                            st.write(f"  {t.get('icon', '⚙️')} Called: **{t.get('label', 'Tool')}**")

                    st.write("✅ Response received!")
                    status.update(label="✅ Analysis complete!", state="complete", expanded=False)

                    # Store in chat history
                    st.session_state.chat_history.append({
                        "question": effective_question,
                        "client_id": client_id,
                        "answer": result.get("answer", "No answer received."),
                        "sources": result.get("sources", []),
                        "tools_used": tools_used,
                    })
                    st.rerun()

                except httpx.HTTPError as exc:
                    status.update(label="❌ Request failed", state="error")
                    st.error(f"Request failed: {exc}")

        elif submit:
            st.warning("⚠️ Please enter a question first.")


if __name__ == "__main__":
    main()
