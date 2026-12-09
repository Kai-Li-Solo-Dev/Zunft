"""Pure business logic: cost normalisation, due-date rolling, renewals, summary.

Nothing here does I/O, so it is trivial to test and reuse (CLI, web, etc.).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable

from .dates import add_months, months_between
from .models import CENT, Cycle, Subscription

# How many of each cycle fit in a year. Monthly cost = amount * per_year / 12.
# Weekly uses 52 weeks/year (the common convention for budgeting).
PERIODS_PER_YEAR: dict[Cycle, int] = {
    Cycle.WEEKLY: 52,
    Cycle.MONTHLY: 12,
    Cycle.YEARLY: 1,
}


def round_money(value: Decimal) -> Decimal:
    """Round to cents, half-up (the convention people expect for money)."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _exact_monthly(sub: Subscription) -> Decimal:
    return sub.amount * PERIODS_PER_YEAR[sub.cycle] / Decimal(12)


def monthly_cost(sub: Subscription) -> Decimal:
    """Cost of ``sub`` per month normalised across cycles, rounded to cents."""
    return round_money(_exact_monthly(sub))


def next_occurrence(anchor: date, cycle: Cycle, on_or_after: date) -> date:
    """First date in the series ``anchor, anchor+1 cycle, ...`` that is >= ``on_or_after``.

    Monthly/yearly steps are always computed from ``anchor`` (anchor + k
    months), never step-by-step, so a Jan 31 subscription goes
    Feb 28 -> Mar 31 -> Apr 30 instead of drifting to the 28th forever.
    If ``anchor`` is already >= ``on_or_after`` it is returned unchanged.
    """
    if anchor >= on_or_after:
        return anchor
    if cycle is Cycle.WEEKLY:
        weeks = -(-(on_or_after - anchor).days // 7)  # ceil division
        return anchor + timedelta(weeks=weeks)

    step = 1 if cycle is Cycle.MONTHLY else 12
    # Start from a close estimate, then nudge forward (at most a step or two).
    k = max(1, months_between(anchor, on_or_after) // step)
    candidate = add_months(anchor, k * step)
    while candidate < on_or_after:
        k += 1
        candidate = add_months(anchor, k * step)
    return candidate


def roll_due_date(sub: Subscription, today: date | None = None) -> Subscription:
    """Return a copy of ``sub`` whose ``next_due`` is advanced by whole cycles
    until it is on or after ``today`` (default: the real current date).

    A due date already on/after ``today`` is left as is.
    """
    target = today or date.today()
    return replace(sub, next_due=next_occurrence(sub.next_due, sub.cycle, target))


@dataclass(frozen=True)
class Renewal:
    subscription: Subscription
    due: date  # effective next due date (rolled forward if stale)
    days_until: int


def upcoming_renewals(
    subs: Iterable[Subscription], days: int, today: date | None = None
) -> list[Renewal]:
    """Active subscriptions renewing within ``[today, today + days]``, soonest first.

    Stale due dates (in the past) are rolled forward first, so a forgotten
    subscription still shows its real next renewal.
    """
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        raise ValueError("days must be a non-negative integer")
    start = today or date.today()
    end = start + timedelta(days=days)
    result = []
    for sub in subs:
        if not sub.active:
            continue
        due = next_occurrence(sub.next_due, sub.cycle, start)
        if due <= end:
            result.append(Renewal(sub, due, (due - start).days))
    result.sort(key=lambda r: (r.due, r.subscription.name.lower(), r.subscription.id))
    return result


@dataclass(frozen=True)
class Summary:
    active_count: int
    monthly_total: Decimal
    yearly_total: Decimal
    monthly_by_category: dict[str, Decimal]

    def to_dict(self) -> dict:
        return {
            "active_count": self.active_count,
            "monthly_total": f"{self.monthly_total:.2f}",
            "yearly_total": f"{self.yearly_total:.2f}",
            "monthly_by_category": {
                k: f"{v:.2f}" for k, v in self.monthly_by_category.items()
            },
        }


def summary(subs: Iterable[Subscription]) -> Summary:
    """Totals over *active* subscriptions only.

    Totals are summed from exact (unrounded) values and rounded once at the
    end, so e.g. the yearly total of a weekly sub is exactly amount * 52.
    """
    active = [s for s in subs if s.active]
    exact_by_cat: dict[str, Decimal] = {}
    for s in active:
        exact_by_cat[s.category] = exact_by_cat.get(s.category, Decimal(0)) + _exact_monthly(s)
    exact_month = sum(exact_by_cat.values(), Decimal(0))
    return Summary(
        active_count=len(active),
        monthly_total=round_money(exact_month),
        yearly_total=round_money(exact_month * 12),
        monthly_by_category={k: round_money(v) for k, v in sorted(exact_by_cat.items())},
    )
