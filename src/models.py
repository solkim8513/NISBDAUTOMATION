from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class ActionEvent(BaseModel):
    event_date: date | None = None
    event_type: str
    raw_text: str
    normalized_note: str
    confidence: str = "Medium"


class OpportunityRow(BaseModel):
    row_number: int
    item_number: str = ""
    name: str = ""
    source: str = ""
    status: str = ""
    summary: str = ""
    action_text: str = ""
    primary_action_text: str = ""
    due_date: date | None = None
    date_added: date | None = None
    link: str = ""
    combined_text: str = ""
    raw: dict[str, Any] = Field(default_factory=dict)
    events: list[ActionEvent] = Field(default_factory=list)


class Alert(BaseModel):
    alert_key: str
    alert_type: str
    alert_level: str
    row_number: int
    item_number: str = ""
    opportunity_name: str
    source: str
    relevant_date: date | None = None
    reason: str
    confidence: str = "Medium"
    matched_text: str = ""


class RelatedRowMatch(BaseModel):
    row_a: int
    row_b: int
    item_a: str = ""
    item_b: str = ""
    similarity_score: float
    confidence: str
    reasons: str


class RunResult(BaseModel):
    rows_scanned: int
    column_mapping: dict[str, str]
    short_duration_alerts: list[Alert]
    followup_alerts: list[Alert]
    action_events: list[dict[str, Any]]
    related_rows: list[RelatedRowMatch]
    new_alerts: list[Alert]
    duplicate_alerts_skipped: int
    output_files: list[str]
    warnings: list[str] = Field(default_factory=list)
