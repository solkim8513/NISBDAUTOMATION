from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class AppConfig(BaseModel):
    short_duration_business_days: int = 5
    bd_review_weekday: int = 1
    review_due_grace_business_days: int = 1
    followup_lookahead_business_days: int = 3
    stale_watch_days: int = 14
    include_normal_short_duration: bool = False
    short_duration_keywords: list[str] = Field(
        default_factory=lambda: [
            "RFI",
            "MRAS",
            "Sources Sought",
            "Source Sought",
            "Market Research",
            "SSN",
            "Request for Information",
        ]
    )
    watch_keywords: list[str] = Field(
        default_factory=lambda: [
            "Watch for RFP",
            "Revisit Later",
            "Continue Research",
            "Continue Monitor",
            "Follow-up",
            "Follow up",
            "Check Status",
        ]
    )
    closed_keywords: list[str] = Field(
        default_factory=lambda: ["Closed", "Cancelled", "Canceled", "Do Not Proceed", "No-Bid", "No Bid", "Not Pursuing"]
    )
    proceed_keywords: list[str] = Field(default_factory=lambda: ["Proceed", "Proposal Development", "RFI Submitted"])
    gate_keywords: list[str] = Field(default_factory=lambda: ["Gate", "Gate Review", "Schedule a gate review"])
    suppressed_keywords: list[str] = Field(default_factory=lambda: ["Suppress", "Suppressed", "Ignore", "Duplicate"])


def load_config(path: str | Path = "config.yaml") -> AppConfig:
    config_path = Path(path)
    if not config_path.exists():
        return AppConfig()
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return AppConfig(**data)
