from datetime import date
from decimal import Decimal

import pytest

from subtracker.dates import add_months
from subtracker.logic import monthly_cost, roll_due_date, summary, upcoming_renewals
from subtracker.models import parse_subscription


def sub(id="s", amount="10.00", cycle="monthly", next_due="2026-01-01", **kw):
    return parse_subscription(
        {"id": id, "name": kw.pop("name", id), "amount": amount, "cycle": cycle, "next_due": next_due, **kw}
    )


# ---- monthly_cost ---------------------------------------------------------

@pytest.mark.parametrize(
    "amount,cycle,expected",
    [
        ("10.00", "monthly", "10.00"),
        ("120.00", "yearly", "10.00"),
        ("100.00", "yearly", "8.33"),
        ("10.00", "weekly", "43.33"),  # 10 * 52 / 12 = 43.333...
        ("0.00", "weekly", "0.00"),
        ("0.06", "yearly", "0.01"),    # 0.005 rounds half-up
    ],
)
def test_monthly_cost(amount, cycle, expected):
    assert monthly_cost(sub(amount=amount, cycle=cycle)) == Decimal(expected)


# ---- add_months / roll_due_date ------------------------------------------

@pytest.mark.parametrize(
    "start,months,expected",
    [
        (date(2026, 1, 31), 1, date(2026, 2, 28)),
        (date(2028, 1, 31), 1, date(2028, 2, 29)),
        (date(2026, 1, 31), 3, date(2026, 4, 30)),
        (date(2026, 11, 15), 2, date(2027, 1, 15)),
        (date(2028, 2, 29), 12, date(2029, 2, 28)),
        (date(2028, 2, 29), 48, date(2032, 2, 29)),
    ],
)
def test_add_months(start, months, expected):
    assert add_months(start, months) == expected


def test_roll_monthly_month_end_does_not_drift():
    s = sub(next_due="2026-01-31")
    assert roll_due_date(s, date(2026, 2, 1)).next_due == date(2026, 2, 28)
    assert roll_due_date(s, date(2026, 3, 1)).next_due == date(2026, 3, 31)
    assert roll_due_date(s, date(2026, 4, 15)).next_due == date(2026, 4, 30)


def test_roll_is_noop_when_not_due():
    s = sub(next_due="2026-05-10")
    assert roll_due_date(s, date(2026, 5, 10)).next_due == date(2026, 5, 10)
    assert roll_due_date(s, date(2026, 1, 1)).next_due == date(2026, 5, 10)


def test_roll_weekly():
    s = sub(cycle="weekly", next_due="2026-01-01")
    assert roll_due_date(s, date(2026, 1, 2)).next_due == date(2026, 1, 8)
    assert roll_due_date(s, date(2026, 1, 8)).next_due == date(2026, 1, 8)
    assert roll_due_date(s, date(2026, 3, 1)).next_due == date(2026, 3, 5)


def test_roll_yearly_leap_day():
    s = sub(cycle="yearly", next_due="2028-02-29")
    assert roll_due_date(s, date(2028, 3, 1)).next_due == date(2029, 2, 28)
    assert roll_due_date(s, date(2031, 6, 1)).next_due == date(2032, 2, 29)


def test_roll_far_past_monthly():
    s = sub(next_due="2000-01-15")
    assert roll_due_date(s, date(2026, 12, 10)).next_due == date(2026, 12, 15)
    assert roll_due_date(s, date(2026, 12, 16)).next_due == date(2027, 1, 15)


def test_roll_returns_new_object_and_defaults_to_today():
    s = sub(next_due="2000-01-01")
    rolled = roll_due_date(s)
    assert s.next_due == date(2000, 1, 1)
    assert rolled.next_due >= date.today()


# ---- upcoming_renewals ----------------------------------------------------

def test_upcoming_filters_sorts_and_rolls():
    today = date(2026, 6, 1)
    subs = [
        sub("late", next_due="2026-06-20"),
        sub("soon", next_due="2026-06-03"),
        sub("today", next_due="2026-06-01"),
        sub("edge", next_due="2026-06-15"),
        sub("far", next_due="2026-07-15"),
        sub("off", next_due="2026-06-02", active=False),
        sub("stale", next_due="2026-04-05"),  # rolls to 2026-06-05
    ]
    result = upcoming_renewals(subs, 14, today)
    assert [r.subscription.id for r in result] == ["today", "soon", "stale", "edge"]
    assert [r.days_until for r in result] == [0, 2, 4, 14]
    assert result[2].due == date(2026, 6, 5)


def test_upcoming_zero_days():
    r = upcoming_renewals([sub(next_due="2026-06-01")], 0, date(2026, 6, 1))
    assert len(r) == 1


@pytest.mark.parametrize("days", [-1, 1.5, "7", True])
def test_upcoming_rejects_bad_days(days):
    with pytest.raises(ValueError):
        upcoming_renewals([], days, date(2026, 1, 1))


# ---- summary --------------------------------------------------------------

def test_summary():
    subs = [
        sub("a", "10.00", "monthly", category="video"),
        sub("b", "120.00", "yearly", category="video"),
        sub("c", "1.00", "weekly", category="food"),
        sub("d", "999.00", "monthly", active=False, category="video"),
        sub("e", "5.00", "monthly"),
    ]
    s = summary(subs)
    assert s.active_count == 4
    # 10 + 10 + 52/12 (4.333..) + 5 = 29.333...
    assert s.monthly_total == Decimal("29.33")
    # yearly from exact values: 120 + 120 + 52 + 60
    assert s.yearly_total == Decimal("352.00")
    assert s.monthly_by_category == {
        "food": Decimal("4.33"),
        "general": Decimal("5.00"),
        "video": Decimal("20.00"),
    }
    assert s.to_dict()["monthly_total"] == "29.33"


def test_summary_empty():
    s = summary([])
    assert (s.active_count, s.monthly_total, s.yearly_total, s.monthly_by_category) == (
        0, Decimal("0.00"), Decimal("0.00"), {}
    )
