from __future__ import annotations

import csv
from datetime import date
from html import escape
from pathlib import Path
from typing import Any

from src.models import Alert, RelatedRowMatch


EMAIL_TEMPLATE = """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>BD Risk Alert Draft for Sol Review</title>
  <style>
    body {{ font-family: Arial, sans-serif; color: #1f2937; line-height: 1.45; max-width: 1120px; margin: 24px auto; padding: 0 20px; }}
    h1, h2 {{ color: #111827; }}
    table {{ border-collapse: collapse; width: 100%; margin-bottom: 24px; }}
    th, td {{ border: 1px solid #d1d5db; padding: 8px; text-align: left; vertical-align: top; }}
    th {{ background: #f3f4f6; }}
    .note {{ background: #f9fafb; border-left: 4px solid #6b7280; padding: 12px; }}
    .callout {{ background: #eef6ff; border-left: 4px solid #2563eb; padding: 12px; }}
    .subject {{ font-weight: bold; margin-bottom: 16px; }}
    .small {{ color: #4b5563; font-size: 13px; }}
  </style>
</head>
<body>
  <h1>Draft BD Timing Risk Alert for Sol Review</h1>
  <p class="subject">Subject: Draft BD Timing Risk Alert for Review - {run_date}</p>
  <p class="note">Nothing has been sent. This draft is for Sol's review before sharing anything with CEO, VP, or other leadership.</p>

  <p>Sol,</p>
  <p>I reviewed the Summary tab in the BD tracker and found {total_alerts} item(s) that may be worth confirming before the next BD review cycle.</p>
  <p>This alert does not make bid/no-bid recommendations. It only flags timing and follow-up risks for review.</p>

  <h2>Run Summary</h2>
  <ul>
    <li>Rows reviewed: {rows_scanned}</li>
    <li>Short-duration timing risks before the next Tuesday review window: {short_count}</li>
    <li>Watchlist / follow-up risks: {followup_count}</li>
    <li>Possible related-row pairs found for analyst review: {related_count}</li>
    <li>Duplicate alerts skipped from prior runs: {duplicate_alerts_skipped}</li>
  </ul>

  <h2>Suggested Leadership Note</h2>
  <div class="callout">
    We reviewed the active BD Summary tracker and identified several timing risks where short-duration RFI/MRAS/Sources Sought items or watchlist follow-ups may require confirmation. These are not bid/no-bid recommendations. They are timing and follow-up checks to help prevent items from slipping between review cycles.
  </div>

  <h2>Short-duration Items Before Next Tuesday Review</h2>
  <p>These items may require review because they appear to have arrived after the prior Tuesday BD review and are due before or near the next Tuesday review window.</p>
  {short_alert_table}

  <h2>Watchlist / Follow-up Items</h2>
  <p>These items may require review because the action history indicates an overdue, upcoming, stale, or timeline-risk follow-up.</p>
  {followup_alert_table}

  <h2>Possible Related or Duplicate Rows</h2>
  <p>The rows below appear to be related and should be confirmed before anyone treats them as separate opportunities.</p>
  {related_table}

  <h2>What I Checked</h2>
  <ul>
    <li>Looked for short-duration RFI, MRAS, Sources Sought, and Market Research items.</li>
    <li>Parsed free-form follow-up notes and action history.</li>
    <li>Checked for stale Watch for RFP, Gate, Proceed, and Proposal Development timelines.</li>
    <li>Compared rows that may describe the same opportunity.</li>
    <li>Prepared this draft locally without sending email.</li>
  </ul>

  <h2>Notes and Limitations</h2>
  <p>These findings may require review and should be confirmed by the BD team. Possible related rows are not merged automatically. The agent reads local files only and does not send email.</p>
  <p class="small">Audit files were also created locally for detailed review.</p>
</body>
</html>"""


def write_outputs(
    output_dir: str | Path,
    run_date: date,
    excel_path: str,
    sheet: str,
    rows_scanned: int,
    column_mapping: dict[str, str],
    short_alerts: list[Alert],
    followup_alerts: list[Alert],
    action_events: list[dict[str, Any]],
    related_rows: list[RelatedRowMatch],
    new_alert_count: int,
    duplicate_alerts_skipped: int,
    warnings: list[str],
) -> list[str]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    stamp = run_date.strftime("%Y%m%d")
    files: list[str] = []

    files.append(str(_write_alert_csv(output / f"short_duration_items_{stamp}.csv", short_alerts)))
    files.append(str(_write_alert_csv(output / f"watchlist_followups_{stamp}.csv", followup_alerts)))
    files.append(str(_write_dict_csv(output / f"action_timeline_events_{stamp}.csv", action_events)))
    files.append(str(_write_related_csv(output / f"possible_related_rows_{stamp}.csv", related_rows)))
    files.append(str(_write_email(output / f"review_email_for_sol_{stamp}.html", run_date, rows_scanned, short_alerts, followup_alerts, related_rows, new_alert_count, duplicate_alerts_skipped)))
    files.append(str(_write_email(output / "today_review_email_for_sol.html", run_date, rows_scanned, short_alerts, followup_alerts, related_rows, new_alert_count, duplicate_alerts_skipped)))
    files.append(
        str(
            _write_summary(
                output / f"agent_run_summary_{stamp}.txt",
                excel_path,
                sheet,
                rows_scanned,
                column_mapping,
                short_alerts,
                followup_alerts,
                action_events,
                related_rows,
                new_alert_count,
                duplicate_alerts_skipped,
                files,
                warnings,
            )
        )
    )
    files.append(
        str(
            _write_summary(
                output / "today_agent_run_summary.txt",
                excel_path,
                sheet,
                rows_scanned,
                column_mapping,
                short_alerts,
                followup_alerts,
                action_events,
                related_rows,
                new_alert_count,
                duplicate_alerts_skipped,
                files,
                warnings,
            )
        )
    )
    return files


def _write_alert_csv(path: Path, alerts: list[Alert]) -> Path:
    fields = ["alert_key", "alert_type", "alert_level", "item_number", "row_number", "opportunity_name", "source", "relevant_date", "reason", "confidence", "matched_text"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for alert in alerts:
            data = alert.model_dump()
            data["relevant_date"] = alert.relevant_date.isoformat() if alert.relevant_date else ""
            writer.writerow(data)
    return path


def _write_dict_csv(path: Path, rows: list[dict[str, Any]]) -> Path:
    fields = sorted({key for row in rows for key in row.keys()}) if rows else ["row_number", "event_date", "event_type", "raw_text", "normalized_note", "confidence"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def _write_related_csv(path: Path, matches: list[RelatedRowMatch]) -> Path:
    fields = ["item_a", "item_b", "row_a", "row_b", "similarity_score", "confidence", "reasons"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for match in matches:
            writer.writerow(match.model_dump())
    return path


def _write_email(
    path: Path,
    run_date: date,
    rows_scanned: int,
    short_alerts: list[Alert],
    followup_alerts: list[Alert],
    related_rows: list[RelatedRowMatch],
    new_alert_count: int,
    duplicate_alerts_skipped: int,
) -> Path:
    html = EMAIL_TEMPLATE.format(
        run_date=run_date.strftime("%B %d, %Y"),
        rows_scanned=rows_scanned,
        total_alerts=len(short_alerts) + len(followup_alerts),
        short_count=len(short_alerts),
        followup_count=len(followup_alerts),
        related_count=len(related_rows),
        new_alert_count=new_alert_count,
        duplicate_alerts_skipped=duplicate_alerts_skipped,
        short_alert_table=_alert_table(short_alerts),
        followup_alert_table=_alert_table(followup_alerts),
        related_table=_related_table(related_rows),
    )
    path.write_text(html, encoding="utf-8")
    return path


def _alert_table(alerts: list[Alert]) -> str:
    if not alerts:
        return "<p>No items detected.</p>"
    rows = ["<table><tr><th>Level</th><th>Item #</th><th>Opportunity</th><th>Date</th><th>Plain-language reason</th></tr>"]
    for alert in alerts:
        item_number = alert.item_number or str(alert.row_number)
        rows.append(
            f"<tr><td>{escape(alert.alert_level)}</td><td>{escape(item_number)}</td><td>{escape(alert.opportunity_name)}</td><td>{alert.relevant_date or ''}</td><td>{escape(_friendly_reason(alert))}</td></tr>"
        )
    rows.append("</table>")
    return "\n".join(rows)


def _friendly_reason(alert: Alert) -> str:
    if alert.alert_type == "short_duration":
        return f"This item appears to have a near-term response deadline. {alert.reason} Please confirm whether the current BD disposition and owner are up to date."
    if alert.alert_type in {"followup", "stale_watch", "timeline_risk"}:
        return f"This item may have follow-up risk. {alert.reason} Please confirm whether a next action is still needed."
    return alert.reason


def _related_table(related_rows: list[RelatedRowMatch], limit: int = 5) -> str:
    if not related_rows:
        return "<p>No likely related rows were detected.</p>"
    rows = [
        """
  <table>
    <tr><th>Item A</th><th>Item B</th><th>Score</th><th>Confidence</th><th>Reasons</th></tr>"""
    ]
    for item in related_rows[:limit]:
        item_a = item.item_a or str(item.row_a)
        item_b = item.item_b or str(item.row_b)
        rows.append(
            f"<tr><td>{escape(item_a)}</td><td>{escape(item_b)}</td><td>{item.similarity_score}</td><td>{escape(item.confidence)}</td><td>{escape(item.reasons)}</td></tr>"
        )
    rows.append("</table>")
    if len(related_rows) > limit:
        rows.append(f'<p class="small">Showing top {limit} of {len(related_rows)} possible related-row pairs. See the CSV output for the full audit list.</p>')
    return "\n".join(rows)


def _write_summary(
    path: Path,
    excel_path: str,
    sheet: str,
    rows_scanned: int,
    column_mapping: dict[str, str],
    short_alerts: list[Alert],
    followup_alerts: list[Alert],
    action_events: list[dict[str, Any]],
    related_rows: list[RelatedRowMatch],
    new_alert_count: int,
    duplicate_alerts_skipped: int,
    output_files: list[str],
    warnings: list[str],
) -> Path:
    lines = [
        f"Excel file scanned: {excel_path}",
        f"Sheet scanned: {sheet}",
        f"Number of rows scanned: {rows_scanned}",
        f"Column mapping used: {column_mapping}",
        f"Short-duration candidates found: {len(short_alerts)}",
        f"Watchlist/follow-up items found: {len(followup_alerts)}",
        f"Parsed action events found: {len(action_events)}",
        f"Possible related row pairs found: {len(related_rows)}",
        f"New alerts generated: {new_alert_count}",
        f"Duplicate alerts skipped: {duplicate_alerts_skipped}",
        "Output files created:",
        *[f"- {file}" for file in output_files],
        "Errors/warnings:",
        *([f"- {warning}" for warning in warnings] if warnings else ["- None"]),
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
