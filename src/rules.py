from __future__ import annotations

from datetime import date

from src.alert_log import build_alert_key
from src.config import AppConfig
from src.date_utils import add_business_days, business_days_remaining, extract_dates, next_weekday, previous_weekday
from src.models import Alert, OpportunityRow


def detect_short_duration(row: OpportunityRow, config: AppConfig, today: date, existing_keys: set[str]) -> Alert | None:
    text = row.combined_text or " ".join([row.name, row.source, row.status, row.summary, row.action_text])
    if _contains_any(text, config.closed_keywords + config.suppressed_keywords):
        return None
    if not _contains_any(text, config.short_duration_keywords):
        return None

    due_date = row.due_date or _first_date(text)
    if not due_date:
        return None

    days = business_days_remaining(today, due_date)
    prior_review = previous_weekday(today, config.bd_review_weekday)
    next_review = next_weekday(today, config.bd_review_weekday)
    review_window_end = add_business_days(next_review, config.review_due_grace_business_days)
    added_after_prior_review = row.date_added is None or row.date_added > prior_review
    due_in_review_window = due_date <= review_window_end

    if not added_after_prior_review or not due_in_review_window:
        return None

    if days < 0:
        level = "Critical"
    elif 0 <= days <= 3:
        level = "Critical"
    elif 4 <= days:
        level = "High"
    elif config.include_normal_short_duration:
        level = "Normal"
    else:
        return None

    alert_key = build_alert_key(row, "short_duration", due_date)
    if alert_key in existing_keys:
        return None

    return Alert(
        alert_key=alert_key,
        alert_type="short_duration",
        alert_level=level,
        row_number=row.row_number,
        item_number=row.item_number,
        opportunity_name=row.name,
        source=row.source,
        relevant_date=due_date,
        reason=(
            f"{_matched_keyword(text, config.short_duration_keywords)} item was added after the prior Tuesday BD review "
            f"and is due {due_date.isoformat()}, which is before or near the next Tuesday review window ending {review_window_end.isoformat()}. "
            f"It has {days} business days remaining."
        ),
        confidence="High",
        matched_text=text[:500],
    )


def detect_watchlist_followup(row: OpportunityRow, config: AppConfig, today: date, existing_keys: set[str]) -> Alert | None:
    text = row.combined_text or " ".join([row.name, row.status, row.action_text])
    primary_text = row.primary_action_text or row.action_text
    if _contains_any(primary_text, ["No-Bid", "No Bid"]):
        return None
    if _contains_any(text, config.closed_keywords + config.suppressed_keywords):
        return None

    events = row.events
    watch_like_events = [event for event in events if event.event_type in {"Watch for RFP", "Continue Research", "Follow-up", "Gate Review", "Proceed"}]
    if not watch_like_events and not _contains_any(text, config.watch_keywords + config.gate_keywords + config.proceed_keywords):
        return None

    dated_events = [event for event in watch_like_events if event.event_date]
    lookahead_date = add_business_days(today, config.followup_lookahead_business_days)
    due_events = [event for event in dated_events if event.event_type == "Follow-up" and event.event_date and event.event_date <= lookahead_date]

    latest_closing = _latest_event_date(events, {"No-Bid"})
    latest_proceed = _latest_event_date(events, {"Proceed"})
    latest_gate = _latest_event_date(events, {"Gate Review"})
    latest_watch = _latest_event_date(events, {"Watch for RFP", "Continue Research"})

    has_later_resolution_signal = (
        (latest_proceed and latest_watch and latest_proceed >= latest_watch)
        or (latest_gate and latest_watch and latest_gate >= latest_watch)
        or _text_after_watch_contains_resolution(primary_text)
        or _text_after_watch_contains_resolution(text)
    )

    if latest_watch and has_later_resolution_signal:
        return None
    if latest_watch and not has_later_resolution_signal and (today - latest_watch).days > config.stale_watch_days:
        level = "Stale"
        alert_type = "stale_watch"
        event = next(e for e in dated_events if e.event_date == latest_watch)
        reason = f"Watchlist action from {latest_watch.isoformat()} is older than {config.stale_watch_days} days with no later proceed/no-bid action."
    elif due_events:
        event = sorted(due_events, key=lambda item: item.event_date or date.max)[0]
        if latest_closing and event.event_date and latest_closing >= event.event_date:
            return None
        level = "Critical" if event.event_date and event.event_date < today else "High"
        alert_type = "followup"
        reason = f"{event.event_type} action date {event.event_date.isoformat()} is {'overdue' if level == 'Critical' else 'due soon'}."
    elif _has_timeline_risk(events, text):
        level = "Timeline Risk"
        alert_type = "timeline_risk"
        event = events[-1] if events else None
        reason = "Timeline suggests Watch/Gate/Proceed activity and may need confirmation of owner or next follow-up."
    else:
        return None

    relevant_date = event.event_date if event else None
    alert_key = build_alert_key(row, alert_type, relevant_date)
    if alert_key in existing_keys:
        return None

    return Alert(
        alert_key=alert_key,
        alert_type=alert_type,
        alert_level=level,
        row_number=row.row_number,
        item_number=row.item_number,
        opportunity_name=row.name,
        source=row.source,
        relevant_date=relevant_date,
        reason=reason,
        confidence=event.confidence if event else "Medium",
        matched_text=(event.raw_text if event else text)[:500],
    )


def _contains_any(text: str, keywords: list[str]) -> bool:
    lowered = (text or "").lower()
    return any(keyword.lower() in lowered for keyword in keywords)


def _matched_keyword(text: str, keywords: list[str]) -> str:
    lowered = (text or "").lower()
    for keyword in keywords:
        if keyword.lower() in lowered:
            return keyword
    return "Matching"


def _first_date(text: str) -> date | None:
    dates = extract_dates(text)
    return dates[0] if dates else None


def _latest_event_date(events, event_types: set[str]) -> date | None:
    dates = [event.event_date for event in events if event.event_type in event_types and event.event_date]
    return max(dates) if dates else None


def _has_timeline_risk(events, text: str) -> bool:
    types = [event.event_type for event in events]
    has_sequence = "Watch for RFP" in types and "Gate Review" in types and "Proceed" in types
    missing_owner = not any(word in (text or "").lower() for word in ["owner", "capture", "assigned", "submitted", "no-bid", "no bid"])
    return has_sequence and missing_owner


def _text_after_watch_contains_resolution(text: str) -> bool:
    lowered = (text or "").lower()
    watch_index = lowered.find("watch")
    if watch_index < 0:
        return False
    later = lowered[watch_index:]
    return any(keyword in later for keyword in ["gate", "proceed", "no-bid", "no bid", "moved to"])
