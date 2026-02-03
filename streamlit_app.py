from __future__ import annotations

import asyncio
import json
import os
import streamlit as st

from sheet_store import load_uploaded_file_to_sheets, build_cell_index
from agent import build_agent, AnswerWithCitations


st.set_page_config(page_title="Sheet Q&A (Agno + Gemini)", layout="wide")
st.title("Sheet Q&A (Agno + Gemini) — cell citations only")

# Streamlit chat patterns: https://docs.streamlit.io/develop/tutorials/chat-and-llm-apps/build-conversational-apps
if "messages" not in st.session_state:
    st.session_state.messages = []

if "cells_df" not in st.session_state:
    st.session_state.cells_df = None
    st.session_state.schema_text = None
    st.session_state.agent = None
    st.session_state.filename = None

with st.sidebar:
    st.subheader("1) Upload data")
    up = st.file_uploader("Upload CSV or XLSX", type=["csv", "xlsx", "xls"])

    if up is not None:
        uploaded_bytes = up.getvalue()
        sheets = load_uploaded_file_to_sheets(uploaded_bytes, up.name)
        cells_df, schema_text = build_cell_index(sheets)

        st.session_state.cells_df = cells_df
        st.session_state.schema_text = schema_text
        st.session_state.agent = build_agent(cells_df=cells_df, schema_text=schema_text)
        st.session_state.filename = up.name

        st.success(f"Loaded: {up.name}")
        st.caption(schema_text)

    st.divider()
    if st.button("Clear chat"):
        st.session_state.messages = []

# show chat history
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

prompt = st.chat_input("Ask a question about your uploaded sheet…")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    if st.session_state.agent is None:
        with st.chat_message("assistant"):
            st.error("Upload a CSV/XLSX first.")
        st.stop()

    with st.chat_message("assistant"):
        with st.spinner("Analyzing sheet…"):
            # run agent (structured output) - use arun() for async tools
            run = asyncio.run(st.session_state.agent.arun(prompt))
            
            # Handle structured output - check if content is already the structured object
            # or if we need to access it differently
            if isinstance(run.content, AnswerWithCitations):
                result: AnswerWithCitations = run.content
            elif hasattr(run, 'response') and isinstance(run.response, AnswerWithCitations):
                result: AnswerWithCitations = run.response
            elif isinstance(run.content, str):
                # If content is a string, try to parse it as JSON
                try:
                    content_dict = json.loads(run.content)
                    result = AnswerWithCitations(**content_dict)
                except (json.JSONDecodeError, TypeError):
                    # Fallback: treat the string as the answer with no citations
                    result = AnswerWithCitations(answer=run.content, citations=[])
            else:
                # Fallback: try to access as dict or create from content
                try:
                    if isinstance(run.content, dict):
                        result = AnswerWithCitations(**run.content)
                    else:
                        result = AnswerWithCitations(answer=str(run.content), citations=[])
                except Exception:
                    result = AnswerWithCitations(answer=str(run.content), citations=[])

        # render answer
        st.markdown(result.answer)

        # render citations
        if result.citations:
            st.markdown("**Citations (cell references):**")
            for c in result.citations:
                st.markdown(f"- `{c.a1}` → `{c.quote}`")

    st.session_state.messages.append({"role": "assistant", "content": result.answer})