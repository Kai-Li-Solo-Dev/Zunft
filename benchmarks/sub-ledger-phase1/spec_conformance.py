"""Neutral behaviour tests derived only from examples/sub-ledger/units/ledger_core/spec.md.

Run: IMPL=impl_a pytest spec_conformance.py   (or IMPL=impl_b)
The implementation under test is loaded from the module named by the IMPL env var.
That module must expose the five spec functions with the spec's signatures
(an adapter is used for implementations with a different public API).
Tests that hinge on an ambiguous spec reading are marked `policy` and reported
separately, not counted as hard failures.
"""
import importlib
import os
import sys

import pytest
from hypothesis import given, settings, strategies as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
L = importlib.import_module(os.environ.get("IMPL", "impl_a"))

# Normalized shape (spec R2/R4/R5 take normalized subscriptions).
BASE = {"id": "a", "name": "A", "amount_cents": 1000, "cycle": "monthly", "next_due": "2026-01-15", "category": "general", "active": True}


def sub(**kw):
    d = dict(BASE)
    d.update(kw)
    return d


# ---------- R1 validate_subscription ----------
class TestValidate:
    def test_valid_normalizes_and_defaults(self):
        raw = sub(id=" a ", name=" A ")
        del raw["category"], raw["active"]
        s = L.validate_subscription(raw)
        assert s["id"] == "a" and s["name"] == "A"
        assert s["category"] == "general" and s["active"] is True

    def test_blank_category_defaults(self):
        assert L.validate_subscription(sub(category="   "))["category"] == "general"

    def test_does_not_mutate_input(self):
        raw = sub(id=" a ")
        L.validate_subscription(raw)
        assert raw["id"] == " a "

    @pytest.mark.parametrize("bad", [
        {"id": ""}, {"id": "   "}, {"name": ""}, {"amount_cents": 0}, {"amount_cents": -5},
        {"amount_cents": True}, {"amount_cents": 9.99}, {"amount_cents": "100"},
        {"cycle": "daily"}, {"cycle": "Monthly"}, {"next_due": "2026-02-30"},
        {"next_due": "2026-1-5"}, {"next_due": "15/01/2026"}, {"next_due": 20260115},
        {"active": "yes"}, {"category": 5},
    ])
    def test_rejects_invalid(self, bad):
        with pytest.raises(ValueError):
            L.validate_subscription(sub(**bad))

    @pytest.mark.parametrize("missing", ["id", "name", "amount_cents", "cycle", "next_due"])
    def test_rejects_missing_required(self, missing):
        d = sub()
        del d[missing]
        with pytest.raises(ValueError):
            L.validate_subscription(d)


# ---------- R2 monthly_cost_cents ----------
class TestMonthlyCost:
    @pytest.mark.parametrize("cycle,amount,expected", [
        ("monthly", 1000, 1000), ("yearly", 1200, 100), ("yearly", 1000, 83),
        ("weekly", 1000, 4333), ("weekly", 300, 1300),
    ])
    def test_normalization(self, cycle, amount, expected):
        assert L.monthly_cost_cents(sub(cycle=cycle, amount_cents=amount)) == expected

    def test_inactive_is_zero(self):
        assert L.monthly_cost_cents(sub(active=False)) == 0

    def test_invalid_cycle(self):
        with pytest.raises(ValueError):
            L.monthly_cost_cents(sub(cycle="daily"))


# ---------- R3 advance_next_due ----------
class TestAdvance:
    def test_single_month_clamps_to_month_end(self):
        assert L.advance_next_due("2026-01-31", "monthly", "2026-02-15") == "2026-02-28"

    def test_rolls_forward_until_not_before_as_of_weekly(self):
        # 2026-01-01 + 7k >= 2026-03-01  ->  2026-03-05
        assert L.advance_next_due("2026-01-01", "weekly", "2026-03-01") == "2026-03-05"

    def test_rolls_forward_multiple_months(self):
        assert L.advance_next_due("2026-01-10", "monthly", "2026-04-20") == "2026-05-10"

    def test_already_due_on_or_after_as_of_is_unchanged(self):
        assert L.advance_next_due("2026-03-10", "monthly", "2026-03-01") == "2026-03-10"
        assert L.advance_next_due("2026-03-01", "weekly", "2026-03-01") == "2026-03-01"

    def test_yearly_leap_day_clamps(self):
        assert L.advance_next_due("2024-02-29", "yearly", "2024-03-01") == "2025-02-28"

    def test_yearly_multiple_years(self):
        assert L.advance_next_due("2020-06-01", "yearly", "2026-01-01") == "2026-06-01"

    @pytest.mark.parametrize("args", [
        ("2026-02-30", "monthly", "2026-03-01"), ("2026-01-01", "monthly", "2026-13-01"),
        ("2026-01-01", "daily", "2026-02-01"), ("2026-1-1", "monthly", "2026-02-01"),
    ])
    def test_invalid(self, args):
        with pytest.raises(ValueError):
            L.advance_next_due(*args)

    @pytest.mark.policy
    def test_month_end_policy_after_clamp(self):
        # Spec says "preserving the original day-of-month clamped". Reading A: day-of-month of
        # the *original* next_due is preserved across steps (Jan31 -> Feb28 -> Mar31).
        assert L.advance_next_due("2026-01-31", "monthly", "2026-03-01") == "2026-03-31"

    @settings(max_examples=200, deadline=None)
    @given(st.dates(min_value=__import__("datetime").date(2000, 1, 1), max_value=__import__("datetime").date(2030, 12, 31)),
           st.integers(min_value=0, max_value=800), st.sampled_from(["weekly", "monthly", "yearly"]))
    def test_property_result_not_before_as_of_and_minimal(self, start, gap, cycle):
        import datetime as dt
        as_of = start + dt.timedelta(days=gap)
        out = dt.date.fromisoformat(L.advance_next_due(start.isoformat(), cycle, as_of.isoformat()))
        assert out >= as_of
        if start >= as_of:
            assert out == start


# ---------- R4 upcoming_renewals ----------
class TestUpcoming:
    SUBS = [
        sub(id="b", next_due="2026-01-20"), sub(id="a", next_due="2026-01-20"),
        sub(id="c", next_due="2026-01-15"), sub(id="d", next_due="2026-02-20"),
        sub(id="e", next_due="2026-01-10"), sub(id="f", next_due="2026-01-16", active=False),
    ]

    def test_window_sort_and_days_until(self):
        out = L.upcoming_renewals([dict(s) for s in self.SUBS], "2026-01-15", 10)
        assert [o["id"] for o in out] == ["c", "a", "b"]
        assert [o["days_until"] for o in out] == [0, 5, 5]

    def test_does_not_mutate_input(self):
        subs = [dict(s) for s in self.SUBS]
        L.upcoming_renewals(subs, "2026-01-15", 10)
        assert all("days_until" not in s for s in subs)

    @pytest.mark.parametrize("args", [("2026-13-01", 5), ("2026-01-15", -1), ("2026-01-15", True), ("2026-01-15", 2.5)])
    def test_invalid(self, args):
        with pytest.raises(ValueError):
            L.upcoming_renewals([], *args)


# ---------- R5 summarize_ledger ----------
class TestSummary:
    def test_mixed_cycles_match_monthly_cost(self):
        subs = [sub(id="w", cycle="weekly", amount_cents=1000, category="x"),
                sub(id="y", cycle="yearly", amount_cents=1000, category="x"),
                sub(id="m", cycle="monthly", amount_cents=500, category="a"),
                sub(id="off", cycle="monthly", amount_cents=999, active=False, category="z")]
        s = L.summarize_ledger(subs)
        assert s["active_count"] == 3
        assert s["monthly_total_cents"] == 4333 + 83 + 500
        assert s["yearly_total_cents"] == (4333 + 83 + 500) * 12
        assert s["by_category"] == {"a": 500, "x": 4416}
        assert list(s["by_category"]) == ["a", "x"]

    def test_empty(self):
        assert L.summarize_ledger([]) == {"active_count": 0, "monthly_total_cents": 0, "yearly_total_cents": 0, "by_category": {}}

    @settings(max_examples=200, deadline=None)
    @given(st.lists(st.tuples(st.sampled_from(["weekly", "monthly", "yearly"]), st.integers(1, 10**7), st.booleans(), st.sampled_from(["a", "b", "c"])), max_size=8))
    def test_property_total_is_sum_of_monthly_cost(self, rows):
        subs = [sub(id=str(i), cycle=c, amount_cents=a, active=on, category=cat) for i, (c, a, on, cat) in enumerate(rows)]
        s = L.summarize_ledger(subs)
        assert s["monthly_total_cents"] == sum(L.monthly_cost_cents(x) for x in subs)
        assert sum(s["by_category"].values()) == s["monthly_total_cents"]
