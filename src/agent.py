from __future__ import annotations

from datetime import date
from pathlib import Path

from src.alert_log import AlertLog
from src.config import AppConfig
from src.email_writer import write_outputs
from src.excel_reader import read_summary_rows
from src.models import Alert, RunResult
from src.row_matcher import find_related_rows
from src.rules import detect_short_duration, detect_watchlist_followup


def run_agent(
    excel_path: str,
    sheet: str,
    today: date,
    config: AppConfig,
    output_dir: str | Path = "output",
    log_path: str | Path = "logs/alert_log.csv",
    use_alert_log: bool = True,
) -> RunResult:
    rows, column_mapping, warnings = read_summary_rows(excel_path, sheet)
    alert_log = AlertLog(log_path) if use_alert_log else None
    existing_keys = set(alert_log.keys) if alert_log else set()

    short_all: list[Alert] = []
    followup_all: list[Alert] = []
    duplicate_alerts_skipped = 0

    for row in rows:
        short_candidate = detect_short_duration(row, config, today, existing_keys=set())
        if short_candidate and short_candidate.alert_key in existing_keys:
            duplicate_alerts_skipped += 1
        elif short_candidate:
            short_all.append(short_candidate)
            existing_keys.add(short_candidate.alert_key)

        followup_candidate = detect_watchlist_followup(row, config, today, existing_keys=set())
        if followup_candidate and followup_candidate.alert_key in existing_keys:
            duplicate_alerts_skipped += 1
        elif followup_candidate:
            followup_all.append(followup_candidate)
            existing_keys.add(followup_candidate.alert_key)

    action_events = []
    for row in rows:
        for event in row.events:
            action_events.append(
                {
                    "row_number": row.row_number,
                    "opportunity_name": row.name,
                    "event_date": event.event_date.isoformat() if event.event_date else "",
                    "event_type": event.event_type,
                    "raw_text": event.raw_text,
                    "normalized_note": event.normalized_note,
                    "confidence": event.confidence,
                }
            )

    related_rows = find_related_rows(rows)
    new_alerts = short_all + followup_all
    if alert_log:
        alert_log.record_alerts(new_alerts, run_date=today)
    output_files = write_outputs(
        output_dir=output_dir,
        run_date=today,
        excel_path=excel_path,
        sheet=sheet,
        rows_scanned=len(rows),
        column_mapping=column_mapping,
        short_alerts=short_all,
        followup_alerts=followup_all,
        action_events=action_events,
        related_rows=related_rows,
        new_alert_count=len(new_alerts),
        duplicate_alerts_skipped=duplicate_alerts_skipped,
        warnings=warnings,
    )

    return RunResult(
        rows_scanned=len(rows),
        column_mapping=column_mapping,
        short_duration_alerts=short_all,
        followup_alerts=followup_all,
        action_events=action_events,
        related_rows=related_rows,
        new_alerts=new_alerts,
        duplicate_alerts_skipped=duplicate_alerts_skipped,
        output_files=output_files,
        warnings=warnings,
    )
