from __future__ import annotations

import re
from typing import List, Optional

import pandas as pd
from pydantic import BaseModel, Field

from agno.agent import Agent
from agno.models.google import Gemini
from agno.tools import tool
import os



class Citation(BaseModel):
    a1: str = Field(..., description="A1 cell reference like Sheet1!B12")
    quote: str = Field(..., description="Exact value or short snippet from that cell")


class AnswerWithCitations(BaseModel):
    answer: str
    citations: List[Citation]


def _compact_df_preview(cells_df: pd.DataFrame, limit: int = 30) -> str:
    # Small preview to help the model orient; avoid dumping everything
    sample = cells_df.head(limit)[["a1", "header", "value"]]
    return sample.to_markdown(index=False)


def build_agent(cells_df: pd.DataFrame, schema_text: str) -> Agent:
    # --- Async tools (Agno supports async tools) ---
    # Docs: https://docs.agno.com/concepts/tools/async-tools
    @tool(name="search_cells", description="Search relevant spreadsheet cells and return top matches with A1 refs.", show_result=False)
    async def search_cells(query: str, max_results: int = 20) -> List[dict]:
        """
        Very fast baseline retrieval:
          - keyword contains match over header + value
        For production you can upgrade this to embeddings, bm25, or hybrid.
        """
        q = (query or "").strip().lower()
        if not q:
            return []

        # simple tokenization
        tokens = [t for t in re.split(r"\W+", q) if t]
        if not tokens:
            return []

        df = cells_df.copy()
        hay = (df["header"].astype(str) + " " + df["value"].astype(str)).str.lower()

        score = 0
        for t in tokens:
            score = score + hay.str.count(re.escape(t))

        df = df.assign(score=score)
        df = df[df["score"] > 0].sort_values("score", ascending=False).head(max_results)

        out = []
        for _, r in df.iterrows():
            out.append({"a1": r["a1"], "quote": str(r["value"]), "header": str(r["header"])})
        return out

    @tool(name="get_cells_by_a1", description="Fetch exact cells by A1 references.", show_result=False)
    async def get_cells_by_a1(a1_list: List[str]) -> List[dict]:
        if not a1_list:
            return []
        df = cells_df[cells_df["a1"].isin(a1_list)][["a1", "header", "value"]]
        return [{"a1": r["a1"], "quote": str(r["value"]), "header": str(r["header"])} for _, r in df.iterrows()]

    # --- Agent ---
    # Gemini usage via Agno: https://docs.agno.com/models/providers/native/google/overview
    model = Gemini(
        id="gemini-2.0-flash",
        # IMPORTANT: we are NOT enabling search grounding; citations must be sheet-only.
        search=False,
        grounding=False,
        max_output_tokens=700,
    )

    system_instructions = f"""
You are a spreadsheet Q&A agent.

Rules:
- Answer ONLY using the uploaded spreadsheet.
- Every factual statement must be supported by at least 1 cell citation in A1 format.
- If you cannot find support in the sheet, say you don't know and ask what to look for.
- Do NOT use web knowledge. Do NOT invent citations.

Spreadsheet schema:
{schema_text}

Preview of first cells:
{_compact_df_preview(cells_df)}
""".strip()

    agent = Agent(
        model=model,
        description=system_instructions,
        tools=[search_cells, get_cells_by_a1],
        output_schema=AnswerWithCitations,   # structured output for reliability
        markdown=True,
    )
    return agent