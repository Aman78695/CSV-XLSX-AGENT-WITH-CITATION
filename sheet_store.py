from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Dict, List, Tuple

import pandas as pd


def col_idx_to_excel_letters(idx0: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA"""
    idx = idx0 + 1
    letters = ""
    while idx:
        idx, rem = divmod(idx - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


@dataclass(frozen=True)
class CellRecord:
    sheet: str
    a1: str
    row: int
    col: str
    header: str
    value: str


def _df_to_cells(df: pd.DataFrame, sheet_name: str, header_row_number: int = 1) -> List[CellRecord]:
    # We will treat the first dataframe row as row 2 in Excel if headers are row 1.
    # Column letters from A...
    headers: List[str] = [str(c) for c in df.columns.tolist()]

    cells: List[CellRecord] = []
    for r_idx, row in enumerate(df.itertuples(index=False), start=header_row_number + 1):
        for c_idx, v in enumerate(row, start=0):
            col_letter = col_idx_to_excel_letters(c_idx)
            a1 = f"{sheet_name}!{col_letter}{r_idx}"
            header = headers[c_idx] if c_idx < len(headers) else col_letter
            value = "" if pd.isna(v) else str(v)
            cells.append(
                CellRecord(
                    sheet=sheet_name,
                    a1=a1,
                    row=r_idx,
                    col=col_letter,
                    header=header,
                    value=value,
                )
            )
    return cells


def load_uploaded_file_to_sheets(uploaded_bytes: bytes, filename: str) -> Dict[str, pd.DataFrame]:
    name = filename.lower()
    bio = BytesIO(uploaded_bytes)

    if name.endswith(".csv"):
        df = pd.read_csv(bio)
        return {"Sheet1": df}

    if name.endswith(".xlsx") or name.endswith(".xls"):
        # sheet_name=None returns dict of DataFrames (all sheets)
        sheets = pd.read_excel(bio, sheet_name=None)
        # Ensure string keys
        return {str(k): v for k, v in sheets.items()}

    raise ValueError("Unsupported file type. Upload .csv or .xlsx")


def build_cell_index(sheets: Dict[str, pd.DataFrame]) -> Tuple[pd.DataFrame, str]:
    """
    Returns:
      - cells_df: long table of all cells with A1 refs (used for retrieval + citations)
      - schema_text: compact schema summary for the agent prompt
    """
    all_cells: List[CellRecord] = []
    schema_lines: List[str] = []

    for sheet_name, df in sheets.items():
        df = df.copy()

        # basic schema summary
        cols = [str(c) for c in df.columns.tolist()]
        schema_lines.append(f"- {sheet_name}: {len(df)} rows, {len(cols)} cols; columns={cols}")

        all_cells.extend(_df_to_cells(df, sheet_name=sheet_name, header_row_number=1))

    cells_df = pd.DataFrame([c.__dict__ for c in all_cells])
    schema_text = "\n".join(schema_lines)
    return cells_df, schema_text