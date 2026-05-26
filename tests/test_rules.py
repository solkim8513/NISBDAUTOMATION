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
    assert "next Tuesday review window" in alert.reason


def test_detect_review_cycle_risk_like_abcd_fake_row():
    config = AppConfig()
    row = OpportunityRow(
        row_number=302,
        item_number="302",
        name="ABCD",
        source="GSA 8(a) STARS III",
        status="MRAS - Due 06.01.26",
        action_text="",
        date_added=date(2026, 5, 26),
        combined_text="ABCD GSA 8(a) STARS III MRAS - Due 06.01.26",
    )

    alert = detect_short_duration(row, config, date(2026, 5, 26), existing_keys=set())

    assert alert is not None
    assert alert.alert_level == "High"
    assert alert.item_number == "302"
    assert alert.opportunity_name == "ABCD"
    assert "prior Tuesday BD review" in alert.reason


def test_short_duration_excludes_items_from_prior_review_cycle():
    config = AppConfig()
    row = OpportunityRow(
        row_number=40,
        name="Older MRAS",
        source="GSA_MAS",
        status="Status : MRAS - Due 05.29.26",
        action_text="",
        date_added=date(2026, 5, 18),
        combined_text="Status : MRAS - Due 05.29.26",
    )

    assert detect_short_duration(row, config, date(2026, 5, 26), existing_keys=set()) is None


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


def test_detect_overdue_and_upcoming_followups_only_for_explicit_followup():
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
            "action_text": "Follow-up - 05.28.26",
            "combined_text": "Follow-up - 05.28.26",
            "events": parse_action_history("Follow-up - 05.28.26"),
        }
    )

    assert detect_watchlist_followup(overdue, config, date(2026, 5, 26), existing_keys=set()).alert_level == "Critical"
    assert detect_watchlist_followup(upcoming, config, date(2026, 5, 26), existing_keys=set()).alert_level == "High"


def test_watch_for_rfp_action_date_is_not_due_soon():
    config = AppConfig()
    row = OpportunityRow(
        row_number=404,
        item_number="300",
        name="RFI1812982 - DOE - Professional and Business Mgmt Support Services- MRAS",
        source="GSA OASIS+ UR",
        status="MRAS - Due 05.28.26",
        primary_action_text="Watch for RFP (No Response to MRAS) - 05.26.26",
        action_text="Watch for RFP (No Response to MRAS) - 05.26.26",
        combined_text="MRAS - Due 05.28.26 Watch for RFP (No Response to MRAS) - 05.26.26",
        events=parse_action_history("Watch for RFP (No Response to MRAS) - 05.26.26"),
    )

    assert detect_watchlist_followup(row, config, date(2026, 5, 26), existing_keys=set()) is None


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


def test_watchlist_excludes_no_bid_in_primary_action_column():
    config = AppConfig()
    row = OpportunityRow(
        row_number=90,
        name="Killed Watch",
        source="GSA_MAS",
        status="",
        primary_action_text="Watch for RFP - 05.01.26\n\nNo-Bid - 05.10.26",
        action_text="Watch for RFP - 05.01.26\n\nNo-Bid - 05.10.26",
        combined_text="Watch for RFP - 05.01.26 No-Bid - 05.10.26",
        events=parse_action_history("Watch for RFP - 05.01.26\n\nNo-Bid - 05.10.26"),
    )

    assert detect_watchlist_followup(row, config, date(2026, 5, 26), existing_keys=set()) is None


def test_watchlist_does_not_treat_old_gate_history_as_overdue_key_item():
    config = AppConfig()
    row = OpportunityRow(
        row_number=91,
        name="Old Gate",
        source="GSA_MAS",
        status="",
        primary_action_text="Gate - 02.03.26",
        action_text="Gate - 02.03.26",
        combined_text="Gate - 02.03.26",
        events=parse_action_history("Gate - 02.03.26"),
    )

    assert detect_watchlist_followup(row, config, date(2026, 5, 26), existing_keys=set()) is None


def test_stale_watch_suppressed_when_later_gate_or_proceed_is_in_note():
    config = AppConfig()
    row = OpportunityRow(
        row_number=92,
        name="Watch Resolved",
        source="GSA_MAS",
        status="",
        primary_action_text="Watch for RFP - 02.26.26 Gate Proceed",
        action_text="Watch for RFP - 02.26.26 Gate Proceed",
        combined_text="Watch for RFP - 02.26.26 Gate Proceed",
        events=parse_action_history("Watch for RFP - 02.26.26 Gate Proceed"),
    )

    assert detect_watchlist_followup(row, config, date(2026, 5, 26), existing_keys=set()) is None
