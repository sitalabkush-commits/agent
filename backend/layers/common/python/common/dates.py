"""Date helpers. Never let the model compute or infer dates.

All date arithmetic for the agent happens here. Returns ISO strings plus
human labels per locale.
"""
from __future__ import annotations

from datetime import datetime, date, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def now_ist() -> datetime:
    return datetime.now(IST)


def today_ist_str() -> str:
    return now_ist().date().isoformat()          # YYYY-MM-DD


def month_ist_str() -> str:
    return now_ist().strftime("%Y-%m")           # YYYY-MM


def parse_date(value: str) -> date:
    """Accepts YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY."""
    if not isinstance(value, str):
        raise ValueError("date must be a string")
    s = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognised date format: {value!r}")


def days_between(a: str, b: str) -> int:
    """Signed days: a - b."""
    return (parse_date(a) - parse_date(b)).days


def add_days(day: str, delta: int) -> str:
    return (parse_date(day) + timedelta(days=delta)).isoformat()


def is_due_today(due_date: str) -> bool:
    return parse_date(due_date) <= now_ist().date()


def humanize(day: str, locale: str = "en") -> str:
    """e.g. 'Today', 'Tomorrow', '3 days ago'. English only (locale is ignored)."""
    d = parse_date(day)
    delta = (d - now_ist().date()).days
    if delta == 0:
        return "Today"
    if delta == 1:
        return "Tomorrow"
    if delta == -1:
        return "Yesterday"
    if delta > 1:
        return f"In {delta} days"
    return f"{abs(delta)} days ago"
