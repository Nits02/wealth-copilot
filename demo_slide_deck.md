# Intelligent Wealth Co-Pilot: Slide Deck & Demo Guide

This document contains the suggested content for a slide deck to present the "Intelligent Wealth Co-Pilot" built on the Databricks Data Intelligence Platform. You can use these sections directly as slides for your presentation.

---

## Slide 1: Title Slide
**Title:** Intelligent Wealth Co-Pilot
**Subtitle:** Building Enterprise AI Agents with Databricks
**Presenter:** [Your Name / Title]
**Key Visual:** Databricks Data Intelligence Platform logo / High-level architectural diagram of an AI agent.

**Speaker Notes:**
*   Welcome everyone. Today, I'll be walking you through how we can build robust, enterprise-ready AI agents using Databricks.
*   We will use a real-world use case: an "Intelligent Wealth Co-Pilot" designed for financial advisors to interact with portfolio data and prospectuses in natural language.

---

## Slide 2: The Databricks AI Platform
**Title:** A Unified Data & AI Platform
**Bullet Points:**
*   **Unified Ecosystem:** Break down silos between data engineering, analytics, and AI.
*   **Databricks Apps:** Deploy scalable, governed applications directly within the workspace (e.g., our Streamlit UI and FastAPI backend).
*   **Security & Governance:** Built-in compliance and access control at every layer.

**Speaker Notes:**
*   The Databricks AI platform provides everything you need—from raw data ingestion to deploying a fully governed AI application.
*   In our demo, both our backend (FastAPI) and frontend (Streamlit) run as Databricks Apps, inheriting all the platform's security benefits.

---

## Slide 3: Unity Catalog – The Foundation of Trust
**Title:** Unity Catalog: Governed Data & AI Assets
**Bullet Points:**
*   **Centralized Governance:** Manage tables, unstructured data, ML models, and AI tools in one place.
*   **Secure Access:** Grant explicit access to specific service principals or user tokens.
*   **Lineage & Auditing:** Track data usage and tool invocations across the entire lifecycle.

**Speaker Notes:**
*   For our Wealth Co-Pilot, all data—client portfolios, risk profiles, and prospectus documents—lives in the `wealth_copilot_poc` schema in Unity Catalog.
*   This ensures that our AI agent can only access the data it is explicitly authorized to read, which is crucial in financial services.

---

## Slide 4: Foundation Models & Model Serving
**Title:** Intelligent Model Serving
**Bullet Points:**
*   **Databricks AI Gateway:** Centrally manage API keys, enforce rate limits, and monitor costs (e.g., alerting when budget thresholds are hit).
*   **Payload Logging:** Automatically log all LLM requests and responses into Unity Catalog inference tables for compliance.
*   **High Availability:** Serverless endpoints providing low latency and auto-scaling.

**Speaker Notes:**
*   Our agent uses the Llama 3 70B model via Databricks Model Serving.
*   We've configured the AI Gateway to capture all interactions in inference tables, ensuring we have a complete audit trail of what the advisor asked and what the model responded.

---

## Slide 5: Mosaic AI Agent Framework
**Title:** Building Governed AI Agents
**Bullet Points:**
*   **Agentic Workflows:** The Agent uses LLMs to dynamically select and execute tools based on user intent.
*   **MLflow Integration:** Use `mlflow.pyfunc.ResponsesAgent` to trace execution and evaluate agent performance with built-in LLM judges.
*   **Seamless Deployment:** Package and deploy agents via Databricks Asset Bundles.

**Speaker Notes:**
*   The core of our Co-Pilot is a Supervisor Agent wrapped in MLflow.
*   It orchestrates complex tasks by breaking down natural language questions and calling the right tools at the right time.
*   We use MLflow's LLM judges (Relevance, Retrieval, Safety) to evaluate the agent before it ever hits production.

---

## Slide 6: Vector Search & RAG
**Title:** Mosaic AI Vector Search
**Bullet Points:**
*   **Real-time Indexing:** Automatically syncs unstructured data (like PDF chunks) from Delta tables.
*   **Enterprise Search:** Provides highly relevant semantic search capabilities.
*   **RAG (Retrieval-Augmented Generation):** Ground LLM responses in proprietary enterprise data.

**Speaker Notes:**
*   To answer questions about mutual funds, we ingest 25 prospectus PDFs, chunk them, and index them using Mosaic AI Vector Search.
*   When an advisor asks about "risk factors for a specific fund", the agent uses the `search_prospectus` tool to retrieve exactly the right context.

---

## Slide 7: Unity Catalog Functions & Tooling
**Title:** Empowering Agents with UC Functions
**Bullet Points:**
*   **Governed Execution:** Register tools as Unity Catalog functions to strictly control what an agent can do.
*   **SQL Execution:** Agents can query Gold tables dynamically (e.g., portfolio drift analysis).
*   **Python Sandboxing & MCP:** Securely execute mathematical calculations (fractional shares) or connect to external systems (Mock Order Management System via MCP).

**Speaker Notes:**
*   The magic happens with the tools we give the agent.
*   We provide an `execute_sql` tool to read Delta tables, a `python_exec` tool for math, and a tool to propose rebalancing trades via the Model Context Protocol (MCP).
*   Because these are registered in Unity Catalog, we can govern exactly who (or what agent) is allowed to execute them.

---

## Slide 8: Live Demonstration
**Title:** Wealth Co-Pilot in Action
**Bullet Points:**
*   **Scenario 1:** Advisor asks: *"What is the portfolio drift for client EJ-00001?"*
    *   *Action:* Agent uses `execute_sql` and `python_exec` to analyze the Gold Delta tables.
*   **Scenario 2:** Advisor asks: *"What are the risk factors for the Edward Jones Large Cap Index Fund?"*
    *   *Action:* Agent uses Vector Search to retrieve insights from the ingested prospectus.
*   **Scenario 3:** Advisor asks: *"Propose a rebalancing trade for client EJ-00002."*
    *   *Action:* Agent analyzes the drift and calls the Mock OMS system via the `propose_rebalancing_trade` tool.

**Speaker Notes:**
*   [Switch screen to the Streamlit UI deployed on Databricks Apps.]
*   Watch as I interact with the Wealth Co-Pilot using natural language. Notice how the UI highlights exactly which tools the agent is invoking behind the scenes.

---

## Slide 9: Conclusion & Q&A
**Title:** Summary
**Bullet Points:**
*   End-to-End lifecycle on one platform.
*   Built-in security and governance with Unity Catalog.
*   Rapid development of LLM applications using Mosaic AI.

**Speaker Notes:**
*   Thank you for your time. Are there any questions about the architecture or the Databricks components used today?
