from __future__ import annotations

import argparse
import os
from datetime import date
from pathlib import Path

from src.agent import run_agent
from src.config import load_config
from src.date_utils import parse_date


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local BD Risk Alert Agent.")
    parser.add_argument("--excel", default=None, help="Path to the local Excel workbook.")
    parser.add_argument("--sheet", default="Summary", help="Worksheet name to scan.")
    parser.add_argument("--today", default=None, help="Optional run date, YYYY-MM-DD or MM.DD.YY.")
    parser.add_argument("--config", default="config.yaml", help="Config YAML path.")
    parser.add_argument("--demo-mode", action="store_true", help="Show all current findings without reading or writing the duplicate-alert log.")
    parser.add_argument("--daily", action="store_true", help="Daily HITL mode for scheduled runs. Uses alert memory and writes a Sol review draft.")
    parser.add_argument("--demo-real", action="store_true", help="Demo mode for the provided January workbook. Ignores alert memory and uses 2026-01-26.")
    args = parser.parse_args()

    if args.demo_real:
        args.excel = args.excel or r"C:\Users\kimso\OneDrive\바탕 화면\BD-Agent-Demo\GSA Seaport PIEE Daily Update - Jan 2026_agent.xlsx"
        args.today = args.today or "2026-01-26"
        args.demo_mode = True

    excel_path = args.excel or os.getenv("BD_AGENT_EXCEL")
    if not excel_path:
        raise SystemExit("Provide --excel or set BD_AGENT_EXCEL to the local workbook path.")

    today = parse_date(args.today) if args.today else date.today()
    if not today:
        raise SystemExit(f"Could not parse --today value: {args.today}")

    config = load_config(args.config)
    result = run_agent(
        excel_path=excel_path,
        sheet=args.sheet,
        today=today,
        config=config,
        output_dir=Path("output"),
        log_path=Path("logs") / "alert_log.csv",
        use_alert_log=not args.demo_mode,
    )

    review_file = Path("output") / "today_review_email_for_sol.html"
    print("BD Risk Alert Agent completed its check.")
    print("")
    print(f"I reviewed {result.rows_scanned} Summary rows from the local workbook.")
    print(f"I found {len(result.new_alerts)} item(s) that may need Sol's review:")
    print(f"- {len(result.short_duration_alerts)} short-duration RFI/MRAS/Sources Sought item(s)")
    print(f"- {len(result.followup_alerts)} watchlist/follow-up item(s)")
    print(f"- {len(result.related_rows)} possible related row pair(s) for analyst review")
    print("")
    print("Nothing was sent automatically.")
    print(f"Review draft: {review_file}")
    print(f"Run summary: {Path('output') / 'today_agent_run_summary.txt'}")
    print("")
    print(f"Duplicate alerts skipped from prior runs: {result.duplicate_alerts_skipped}")
    if args.demo_mode:
        print("Demo mode: duplicate-alert memory was ignored and not updated.")
    if args.daily:
        print("Daily mode: this run is safe for Windows Task Scheduler.")
    print("")
    print("Audit files:")
    for file in result.output_files:
        print(f"- {file}")


if __name__ == "__main__":
    main()
