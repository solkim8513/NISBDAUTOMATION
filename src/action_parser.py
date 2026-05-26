from __future__ import annotations

import re

from src.date_utils import DATE_PATTERN, parse_date
from src.models import ActionEvent


def classify_action_text(text: str) -> ActionEvent:
    raw = (text or "").strip()
    lowered = raw.lower()
    event_type = "Unknown"
    confidence = "Low"

    if "no-bid" in lowered or "no bid" in lowered:
        event_type = "No-Bid"
        confidence = "High"
    elif "watch for rfp" in lowered:
        event_type = "Watch for RFP"
        confidence = "High"
    elif "proceed" in lowered:
        event_type = "Proceed"
        confidence = "High"
    elif "proposal development" in lowered:
        event_type = "Proposal Development"
        confidence = "High"
    elif "gate" in lowered:
        event_type = "Gate Review"
        confidence = "High"
    elif "continue research" in lowered:
        event_type = "Continue Research"
        confidence = "High"
    elif "continue monitor" in lowered:
        event_type = "Continue Research"
        confidence = "Medium"
    elif "follow-up" in lowered or "follow up" in lowered or "check status" in lowered:
        event_type = "Follow-up"
        confidence = "High"

    return ActionEvent(
        event_date=parse_date(raw),
        event_type=event_type,
        raw_text=raw,
        normalized_note=normalize_note(raw),
        confidence=confidence,
    )


def parse_action_history(text: str) -> list[ActionEvent]:
    if not text or not str(text).strip():
        return []

    events: list[ActionEvent] = []
    lines = [line.strip() for line in str(text).splitlines() if line.strip()]
    buffer: list[str] = []

    for line in lines:
        if DATE_PATTERN.search(line):
            if buffer:
                prior = " ".join(buffer)
                if DATE_PATTERN.search(prior):
                    events.append(classify_action_text(prior))
                buffer = []
            buffer.append(line)
        elif buffer:
            buffer.append(line)

    if buffer and DATE_PATTERN.search(" ".join(buffer)):
        events.append(classify_action_text(" ".join(buffer)))

    if not events and DATE_PATTERN.search(str(text)):
        for part in re.split(r"\n{2,}|;", str(text)):
            if DATE_PATTERN.search(part):
                events.append(classify_action_text(part))

    return sorted(events, key=lambda event: event.event_date or __import__("datetime").date.max)


def normalize_note(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())
