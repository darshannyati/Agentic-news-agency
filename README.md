# Agentic News Agency -- LLM-Orchestrated Newsletter Pipeline

## Project Description

Agentic News Agency is a Streamlit-based multi-agent news automation
system powered by Groq's LLaMA 3.3 70B model and LangGraph.

The application implements a dynamic, LLM-driven orchestration pipeline
that: 1. Fetches live news headlines from Google News RSS. 2. Classifies
headlines into structured categories using an LLM. 3. Generates a
professional HTML newsletter. 4. Broadcasts the newsletter to
subscribers via SMTP.

The system uses a structured state object (`NewsState`) and a
conditional routing mechanism powered by an Orchestrator prompt.\
LangGraph manages execution flow through agent nodes until the system
reaches a termination state (`END`).

This project demonstrates practical implementation of: - LLM-based agent
routing and control flow - Stateful graph-based orchestration
(LangGraph) - Robust JSON parsing for unreliable LLM outputs - Automated
email broadcasting pipeline - Real-time workflow visualization using
Streamlit

------------------------------------------------------------------------

## Features

-   **Graph-Based Multi-Agent Architecture**
    -   Built using LangGraph `StateGraph`
    -   Dynamic conditional routing between agents
    -   Controlled termination using `END` state
-   **LLM-Orchestrated Decision Engine**
    -   Central router analyzes state flags
    -   Selects next agent: FETCH_AGENT, CLASSIFIER_AGENT,
        SUMMARIZER_AGENT, MAIL_AGENT
-   **Live News Ingestion**
    -   RSS feed parsing using `feedparser`
    -   Extracts top headlines from Google News
-   **LLM-Powered News Classification**
    -   Categorizes headlines into:
        -   World
        -   Sports
        -   Business
        -   Sci/Tech
    -   Uses robust JSON parsing with fallback mechanisms
-   **Automated HTML Newsletter Generation**
    -   Professional HTML email formatting
    -   Structured category-based presentation
-   **SMTP Email Broadcasting**
    -   Sends newsletter to subscribers listed in `subscribers.txt`
    -   Secure Gmail SMTP SSL integration
-   **Robust Parsing Engine**
    -   Regex-based JSON extraction
    -   LangChain fallback parser
    -   Safe default response to prevent runtime failures
-   **Audit Logging System**
    -   Tracks agent execution steps
    -   Displays execution logs in UI
