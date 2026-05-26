from __future__ import annotations

import math
from typing import Any

from src.action_parser import parse_action_history
from src.date_utils import parse_date
from src.models import OpportunityRow


def normalize_row(row_number: int, raw: dict[str, Any], mapping: dict[str, str]) -> OpportunityRow:
    def get(field: str) -> str:
        column = mapping.get(field, "")
        value = raw.get(column, "") if column else ""
        if value is None:
            return ""
        if isinstance(value, float) and math.isnan(value):
            return ""
        return str(value).strip()

    primary_action_text = get("action")
    action_parts = [primary_action_text]
    for key in sorted(k for k in mapping if k.startswith("comment_")):
        value = get(key)
        if value:
            action_parts.append(value)
    action_text = "\n".join(part for part in action_parts if part)
    status = get("status")
    due_date = parse_date(get("due_date")) or parse_date(status)
    combined_text = " ".join([get("name"), get("source"), status, get("summary"), action_text])

    return OpportunityRow(
        row_number=row_number,
        item_number=get("item_number"),
        name=get("name"),
        source=get("source"),
        status=status,
        summary=get("summary"),
        action_text=action_text,
        primary_action_text=primary_action_text,
        due_date=due_date,
        date_added=parse_date(get("date_added")),
        link=get("link") or get("rfi_link"),
        combined_text=combined_text,
        raw=raw,
        events=parse_action_history(primary_action_text),
    )
