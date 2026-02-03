# Sheet Q&A (Agno + Gemini) — CSV/XLSX Upload with Cell Citations

A production-ready starter template to **upload a CSV/XLSX in Streamlit** and ask questions using an **Agno agent powered by Google Gemini**, returning answers with **cell-level citations only** (e.g., `Sheet1!B12`).

This README corresponds to the earlier “sheet_chat” solution (upload `.csv/.xlsx`, create `A1` citations, answer with citations).

---

## [Agno](https://github.com/agno-agi/agno) + [Gemini](https://docs.agno.com/models/providers/native/google/overview)

This app uses:
- **Streamlit chat UI** (`st.chat_input`, `st.chat_message`) for conversation UX [Streamlit Chat Tutorial](https://docs.streamlit.io/develop/tutorials/chat-and-llm-apps/build-conversational-apps)
- **Agno Agent** for tool-using agent orchestration [Agno docs](https://github.com/agno-agi/agno)
- **Google Gemini model integration** via Agno [Gemini - Agno](https://docs.agno.com/models/providers/native/google/overview)
- **Async tools** capability in Agno (we keep tools async-ready) [Async Tools - Agno](https://docs.agno.com/concepts/tools/async-tools)
- **Cell-reference citations only** (no web grounding / no external citations)

---

## Features

- Upload **CSV** or **Excel (.xlsx/.xls)** in Streamlit.
- Converts the file into a “cell index” with:
  - `sheet`, `row`, `col`, `header`, `value`
  - A1 reference like `Sheet1!C14` (used as citations)
- Agent answers questions **only using spreadsheet evidence**.
- Returns:
  - A natural language answer
  - A list of `A1` citations that support the answer
- Token-safe design (do **not** send entire sheet to the model).

---

## Project Structure

```text
sheet-chat/
  streamlit_app.py
  agent.py
  sheet_store.py
  requirements.txt
  .streamlit/
    secrets.toml

Install
Create and activate a virtual environment, then install dependencies:

pip install -r requirements.txt
Configure Gemini API Key
Option A) Streamlit secrets (recommended)
Create:

.streamlit/secrets.toml

GOOGLE_API_KEY = "YOUR_GEMINI_API_KEY"
Option B) Environment variable
export GOOGLE_API_KEY="YOUR_GEMINI_API_KEY"
Agno’s Gemini integration supports Google AI Studio key usage via GOOGLE_API_KEY Gemini - Agno.

Run
streamlit run streamlit_app.py
Open the local URL Streamlit prints.

How Citations Work (Cell References Only)
For every data cell, we compute its Excel-style A1 reference:

Column letters: A, B, C, ..., Z, AA, AB, ...
Row numbers: start at 1 in spreadsheet terms
Citation format: "{sheet_name}!{col_letter}{row_number}"
Example citation:

Sales!F18 → "12400000"
The agent is instructed:

Every factual statement must be supported by at least one A1 citation
If not supported, it must say: "I don’t know based on the sheet."
Notes on Async + Low Latency
Agno supports async tool patterns for concurrent tool execution Async Tools - Agno.
In this template, the retrieval tools are defined as async-ready, and you can evolve retrieval into:

concurrent searches across sheets
parallel aggregation tools
background indexing
For lowest latency, start with gemini-2.0-flash Gemini - Agno.

Troubleshooting
1) Token limit / “input token count exceeds maximum”
This happens if you accidentally include too much sheet data in the prompt (e.g., full dataframe dump).
Fix:

Never send the whole sheet to the model.
Use retrieval tools to select top-k relevant cells, then answer from those.
2) Structured output parsing errors
If the provider returns an error payload, do not parse it as AnswerWithCitations.
Make sure your Streamlit app:

wraps agent.run() in try/except
detects and displays provider errors cleanly
3) Excel upload issues
Ensure openpyxl is installed (required for .xlsx) and that your file is not password-protected.

Security / Data Handling
Uploaded files live in memory (Streamlit backend) unless you explicitly persist them.
Keep secrets in .streamlit/secrets.toml or environment variables.
This template does not send your full dataset to the LLM—only a small evidence subset.
References
Streamlit chat apps tutorial: Streamlit Chat Tutorial
Agno Gemini integration (models + setup): Gemini - Agno
Agno Async Tools: Async Tools - Agno
Agno GitHub: agno-agi/agno
Next Enhancements (Recommended)
Row-aware citations: cite entire row ranges (e.g., Sheet1!A12:G12) for stronger evidence.
Numeric tools: add safe aggregation tools (sum/avg/groupby) that also emit cell citations.
Hybrid retrieval: add BM25/FTS + embeddings retrieval for large CSVs (still cite row/cell refs).
Caching: cache indexing and schema summaries using st.cache_data for fast reruns.
If you want, I can update the code to:

support XLSX multi-sheet citations as ranges,
add a “top-k evidence viewer” panel,
and enforce “no answer without citations” with an Agno guardrail.