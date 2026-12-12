from __future__ import annotations

from datetime import date, datetime, timedelta


def resolve_start_date(value: str | None, today: date | None = None) -> date:
    today = today or date.today()
    next_day = today + timedelta(days=1)
    if not value:
        return next_day
    try:
        parsed = datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return next_day
    return parsed if parsed > today else next_day


def parse_time(value: str, on: date | None = None) -> datetime:
    parsed = datetime.strptime(value.strip(), "%H:%M").time()
    return datetime.combine(on or date.today(), parsed)


def add_hours(base: datetime, hours: float) -> datetime:
    return base + timedelta(hours=hours)


def format_time(value: datetime) -> str:
    return value.strftime("%H:%M")


def format_datetime(value: datetime) -> str:
    return value.strftime("%a %d %b %Y, %H:%M")


def day_offset_label(start: datetime, end: datetime) -> str:
    days = (end.date() - start.date()).days
    if days <= 0:
        return "same day"
    return f"+{days} day" if days == 1 else f"+{days} days"


def rupees(amount: float) -> str:
    return f"Rs. {amount:,.2f}"


def approx_rupees(amount: float) -> str:
    return f"~Rs. {amount:,.0f}"
