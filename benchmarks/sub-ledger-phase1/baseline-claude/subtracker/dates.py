"""Calendar helpers. Month arithmetic clamps to the last day of the month."""

from __future__ import annotations

import calendar
from datetime import date


def add_months(start: date, months: int) -> date:
    """Return ``start`` shifted by ``months`` calendar months.

    If the target month is shorter than ``start.day`` the result is clamped
    to that month's last day (Jan 31 + 1 month -> Feb 28/29).
    """
    index = start.year * 12 + (start.month - 1) + months
    year, month0 = divmod(index, 12)
    month = month0 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(start.day, last_day))


def months_between(earlier: date, later: date) -> int:
    """Whole calendar-month difference by year/month only (ignores days)."""
    return (later.year - earlier.year) * 12 + (later.month - earlier.month)
