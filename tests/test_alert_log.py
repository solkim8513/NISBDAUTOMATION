from datetime import date

from src.alert_log import AlertLog, build_alert_key
from src.models import Alert, OpportunityRow


def test_build_alert_key_is_stable():
    row = OpportunityRow(row_number=3, name=" RFI1792165 - DOJ DERP ", source="GSA_MAS", status="", action_text="", combined_text="", link="https://example.com/rfi")

    key_a = build_alert_key(row, "short_duration", date(2026, 5, 29))
    key_b = build_alert_key(row, "short_duration", date(2026, 5, 29))

    assert key_a == key_b
    assert "short_duration" in key_a


def test_alert_log_skips_prior_alert(tmp_path):
    log = AlertLog(tmp_path / "alert_log.csv")
    row = OpportunityRow(row_number=3, name="DOJ DERP", source="GSA_MAS", status="", action_text="", combined_text="")
    alert = Alert(
        alert_key=build_alert_key(row, "short_duration", date(2026, 5, 29)),
        alert_type="short_duration",
        alert_level="Critical",
        row_number=3,
        opportunity_name=row.name,
        source=row.source,
        relevant_date=date(2026, 5, 29),
        reason="test",
        confidence="High",
    )

    assert log.is_duplicate(alert.alert_key) is False
    log.record_alerts([alert], run_date=date(2026, 5, 26))

    reloaded = AlertLog(tmp_path / "alert_log.csv")
    assert reloaded.is_duplicate(alert.alert_key) is True
