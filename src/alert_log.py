from __future__ import annotations

import csv
import hashlib
import re
from datetime import date, datetime
from pathlib import Path

from src.models import Alert, OpportunityRow


def normalize_key_part(value: object) -> str:
    text = re.sub(r"\s+", " ", str(value or "").strip().lower())
    return re.sub(r"[^a-z0-9:/._ -]", "", text)


def build_alert_key(row: OpportunityRow, alert_type: str, relevant_date: date | None) -> str:
    parts = [
        normalize_key_part(row.name),
        normalize_key_part(row.source),
        normalize_key_part(alert_type),
        relevant_date.isoformat() if relevant_date else "",
        normalize_key_part(row.link),
    ]
    digest = hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:12]
    return f"{normalize_key_part(alert_type)}:{digest}"


class AlertLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.keys = self._load_keys()

    def _load_keys(self) -> set[str]:
        if not self.path.exists():
            return set()
        with self.path.open("r", newline="", encoding="utf-8") as handle:
            return {row["alert_key"] for row in csv.DictReader(handle) if row.get("alert_key")}

    def is_duplicate(self, alert_key: str) -> bool:
        return alert_key in self.keys

    def record_alerts(self, alerts: list[Alert], run_date: date | None = None) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        exists = self.path.exists()
        fields = ["run_date", "alert_key", "alert_type", "alert_level", "row_number", "opportunity_name", "source", "relevant_date", "reason"]
        with self.path.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            if not exists:
                writer.writeheader()
            for alert in alerts:
                writer.writerow(
                    {
                        "run_date": (run_date or datetime.now().date()).isoformat(),
                        "alert_key": alert.alert_key,
                        "alert_type": alert.alert_type,
                        "alert_level": alert.alert_level,
                        "row_number": alert.row_number,
                        "opportunity_name": alert.opportunity_name,
                        "source": alert.source,
                        "relevant_date": alert.relevant_date.isoformat() if alert.relevant_date else "",
                        "reason": alert.reason,
                    }
                )
                self.keys.add(alert.alert_key)
