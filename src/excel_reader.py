from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from rapidfuzz import fuzz, process

from src.models import OpportunityRow
from src.normalizer import normalize_row


TARGET_COLUMNS = {
    "item_number": ["Item", "Item #", "No.", "Number", "#"],
    "date_added": ["Date Added"],
    "action": ["Follow-up Action (Date)", "Follow-up Action", "Action", "Comments", "Notes", "Director Comments"],
    "capture": ["Capture"],
    "name": ["Name", "Opportunity Name", "Title"],
    "source": ["Source"],
    "status": ["Status"],
    "summary": ["Quick Summary", "Summary"],
    "link": ["SharePoint Link", "Link"],
    "rfi_link": ["RFI Link"],
    "due_date": ["Due Date", "Response Due Date", "Deadline"],
}


def read_summary_rows(excel_path: str | Path, sheet: str = "Summary") -> tuple[list[OpportunityRow], dict[str, str], list[str]]:
    df = pd.read_excel(excel_path, sheet_name=sheet, header=0, dtype=object)
    df = df.dropna(how="all")
    original_columns = [str(col) if not str(col).startswith("Unnamed:") else "" for col in df.columns]
    df.columns = _dedupe_columns(original_columns)

    mapping, warnings = infer_column_mapping(df.columns.tolist(), df)
    rows: list[OpportunityRow] = []
    for index, record in df.iterrows():
        raw = {str(k): v for k, v in record.to_dict().items()}
        if not any(str(value).strip() for value in raw.values() if value is not None):
            continue
        row = normalize_row(int(index) + 2, raw, mapping)
        if row.name or row.status:
            rows.append(row)
    return rows, mapping, warnings


def infer_column_mapping(columns: list[str], df: pd.DataFrame) -> tuple[dict[str, str], list[str]]:
    mapping: dict[str, str] = {}
    warnings: list[str] = []

    for field, candidates in TARGET_COLUMNS.items():
        exact = next((col for col in columns if col and any(col.strip().lower() == cand.lower() for cand in candidates)), None)
        if exact:
            mapping[field] = exact
            continue
        if field in {"due_date", "item_number"}:
            continue
        fuzzy_choices = [col for col in columns if col]
        best = process.extractOne(" ".join(candidates), fuzzy_choices, scorer=fuzz.WRatio) if fuzzy_choices else None
        if best and best[1] >= 75:
            mapping[field] = best[0]
            warnings.append(f"Mapped {field} to '{best[0]}' by fuzzy score {best[1]:.0f}.")

    unnamed_comment_columns = [col for col in columns if col.startswith("Column_")]
    if "item_number" not in mapping and "Column_1" in columns:
        mapping["item_number"] = "Column_1"
    action_words = ("proceed", "no-bid", "no bid", "gate", "watch", "follow", "capture", "research")
    count = 1
    for col in unnamed_comment_columns:
        values = " ".join(str(value) for value in df[col].dropna().head(40).tolist()).lower()
        if any(word in values for word in action_words):
            mapping[f"comment_{count}"] = col
            count += 1

    return mapping, warnings


def _dedupe_columns(columns: list[str]) -> list[str]:
    result: list[str] = []
    seen: dict[str, int] = {}
    for idx, column in enumerate(columns):
        base = column.strip() if column.strip() else f"Column_{idx + 1}"
        seen[base] = seen.get(base, 0) + 1
        result.append(base if seen[base] == 1 else f"{base}_{seen[base]}")
    return result
