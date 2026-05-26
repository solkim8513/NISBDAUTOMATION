from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from dateutil import parser

DATE_PATTERN = re.compile(
    r"\b(?P<num>\d{1,2}[./-]\d{1,2}[./-](?:\d{2}|\d{4}))\b|"
    r"\b(?P<month>[A-Za-z]+\.?\s+\d{1,2},?\s+\d{4})\b"
)


def parse_date(value: object) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value

    text = str(value).strip()
    if not text:
        return None

    match = DATE_PATTERN.search(text)
    candidate = match.group(0) if match else text

    numeric = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{2}|\d{4})", candidate)
    if numeric:
        month, day, year = numeric.groups()
        year_int = int(year)
        if year_int < 100:
            year_int += 2000
        return date(year_int, int(month), int(day))

    try:
        return parser.parse(candidate, fuzzy=True, dayfirst=False).date()
    except (ValueError, OverflowError, TypeError):
        return None


def extract_dates(text: str) -> list[date]:
    dates: list[date] = []
    for match in DATE_PATTERN.finditer(text or ""):
        parsed = parse_date(match.group(0))
        if parsed and parsed not in dates:
            dates.append(parsed)
    return dates


def business_days_remaining(start: date, due: date) -> int:
    if due == start:
        return 0

    step = 1 if due > start else -1
    current = start
    count = 0

    while current != due:
        current = current + timedelta(days=step)
        if current.weekday() < 5:
            count += step

    return count


def add_business_days(start: date, days: int) -> date:
    current = start
    remaining = days
    while remaining > 0:
        current += timedelta(days=1)
        if current.weekday() < 5:
            remaining -= 1
    return current


def previous_weekday(reference: date, weekday: int) -> date:
    days_back = (reference.weekday() - weekday) % 7
    if days_back == 0:
        days_back = 7
    return reference - timedelta(days=days_back)


def next_weekday(reference: date, weekday: int) -> date:
    days_forward = (weekday - reference.weekday()) % 7
    if days_forward == 0:
        days_forward = 7
    return reference + timedelta(days=days_forward)
