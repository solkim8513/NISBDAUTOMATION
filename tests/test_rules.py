from datetime import date

from src.action_parser import parse_action_history
from src.config import AppConfig
from src.models import OpportunityRow
from src.rules import detect_short_duration, detect_watchlist_followup


def test_detect_short_duration_mras_item():
    config = AppConfig()
    row = OpportunityRow(
        row_number=2,
        name="RFI1792165 - DOJ DERP - MRAS",
        source="GSA_MAS",
        status="Status : MRAS - Due 05.29.26",
        action_text="",
        combined_text="Status : MRAS - Due 05.29.26",
    )

    alert = detect_short_duration(row, config, date(2026, 5, 26), existing_keys=set())

    assert alert is not None
    assert alert.alert_level == "Critical"
    assert "business days remaining" in alert.reason


def test_short_duration_excludes_no_bid_and_duplicate():
    config = AppConfig()
    row = OpportunityRow(
        row_number=2,
        name="RFI1792165 - DOJ DERP - MRAS",
        source="GSA_MAS",
        status="Status : MRAS - Due 05.29.26",
        action_text="No-Bid - 05.26.26",
        combined_text="Status : MRAS - Due 05.29.26 No-Bid - 05.26.26",
    )

    assert detect_short_duration(row, config, date(2026, 5, 26), existing_keys=set()) is None

    active_row = row.model_copy(update={"action_text": "", "combined_text": "Status : MRAS - Due 05.29.26"})
    first = detect_short_duration(active_row, config, date(2026, 5, 26), existing_keys=set())
    assert first is not None
    assert detect_short_duration(active_row, config, date(2026, 5, 26), existing_keys={first.alert_key}) is None


def test_detect_overdue_and_upcoming_followups():
    config = AppConfig()
    overdue = OpportunityRow(
        row_number=10,
        name="Watch Item",
        source="PIEE",
        status="",
        action_text="Follow-up - 05.25.26",
        combined_text="Follow-up - 05.25.26",
        events=parse_action_history("Follow-up - 05.25.26"),
    )
    upcoming = overdue.model_copy(
        update={
            "row_number": 11,
            "name": "Upcoming Watch",
            "action_text": "Watch for RFP - 05.28.26",
            "combined_text": "Watch for RFP - 05.28.26",
            "events": parse_action_history("Watch for RFP - 05.28.26"),
        }
    )

    assert detect_watchlist_followup(overdue, config, date(2026, 5, 26), existing_keys=set()).alert_level == "Critical"
    assert detect_watchlist_followup(upcoming, config, date(2026, 5, 26), existing_keys=set()).alert_level == "High"


def test_detect_stale_watchlist_item():
    config = AppConfig()
    row = OpportunityRow(
        row_number=12,
        name="Stale Watch",
        source="GSA_MAS",
        status="",
        action_text="Watch for RFP - 05.01.26",
        combined_text="Watch for RFP - 05.01.26",
        events=parse_action_history("Watch for RFP - 05.01.26"),
    )

    alert = detect_watchlist_followup(row, config, date(2026, 5, 26), existing_keys=set())

    assert alert is not None
    assert alert.alert_level == "Stale"
