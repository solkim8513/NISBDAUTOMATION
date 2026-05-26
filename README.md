# BD Risk Alert Agent

Local human-in-the-loop demo that scans an existing BD Excel workbook and prepares a review-ready timing and follow-up risk email draft for Sol.

## What it does

- Reads a local Excel workbook.
- Scans the `Summary` tab.
- Detects short-duration RFI/MRAS/Sources Sought/Market Research items.
- Detects watchlist and follow-up risks.
- Parses free-form action history into timeline events.
- Reports possible related or duplicate rows.
- Creates a local HTML review email draft and CSV audit files.
- Maintains a local alert log to avoid repeated alerts.

## What it does not do

- Does not connect to SharePoint, Outlook, Microsoft Graph, Teams, or company systems.
- Does not send emails.
- Does not modify the source workbook.
- Does not make bid/no-bid recommendations.
- Does not replace BD judgment or proposal strategy.

## Setup

```powershell
cd bd-risk-alert-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run the demo

```powershell
python -m src.main --excel "data/BD_Update.xlsx" --sheet "Summary" --today "2026-05-26" --demo-mode
```

If `--today` is omitted, the agent uses today's local date.

To use your local workbook:

```powershell
python -m src.main --excel "C:\path\to\your\workbook.xlsx" --sheet "Summary" --daily
```

To run the January real-format demo workbook:

```powershell
python -m src.main --demo-real
```

## Outputs

Files are written locally:

- `output/today_review_email_for_sol.html`
- `output/review_email_for_sol_YYYYMMDD.html`
- `output/today_agent_run_summary.txt`
- `output/agent_run_summary_YYYYMMDD.txt`
- `output/short_duration_items_YYYYMMDD.csv`
- `output/watchlist_followups_YYYYMMDD.csv`
- `output/action_timeline_events_YYYYMMDD.csv`
- `output/possible_related_rows_YYYYMMDD.csv`
- `logs/alert_log.csv`

## Agent framing

This is a BD Operations Risk Alert Agent. It observes the existing Summary tab, interprets messy text, applies deterministic timing rules, remembers prior alerts, and drafts review outputs.

This alert does not make bid/no-bid recommendations. It only flags timing and follow-up risks for review.

## Human-in-the-loop daily automation

The intended operating flow is:

1. Windows Task Scheduler runs the agent every weekday morning.
2. The agent scans the local Summary tab.
3. The agent creates `output\today_review_email_for_sol.html`.
4. Nothing is sent automatically.
5. Sol reviews, edits, and decides whether to forward anything to CEO/VP.

Run the daily check manually:

```powershell
.\scripts\run_daily_agent.ps1 -WorkbookPath "C:\path\to\your\workbook.xlsx"
```

Install the weekday scheduled task:

```powershell
.\scripts\install_daily_task.ps1 -WorkbookPath "C:\path\to\your\workbook.xlsx" -Time "08:00"
```

The scheduled task runs Monday-Friday and prepares the local review draft. It does not send email.

## Limitations

- The parser is designed for common free-form BD notes, not every possible wording.
- Related-row detection is suggestive and should be reviewed by a person.
- Business-day logic does not include federal holidays in v1.
- The OpenAI API is not used in v1; the demo works fully offline.

## Future MVP path

1. Connect to official SharePoint Summary tab with IT approval.
2. Create Outlook drafts instead of HTML files.
3. Add official alert recipient list.
4. Add persistent database instead of CSV alert log.
5. Add human approval workflow.
6. Add Microsoft Graph integration only after approval.
