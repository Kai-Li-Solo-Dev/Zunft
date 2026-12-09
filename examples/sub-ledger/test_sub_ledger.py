from __future__ import annotations

import pytest

from core import ledger_core as LC
import app


def test_subscription_validation_and_monthly_normalization():
    s = LC.validate_subscription({
        "id": " vps ",
        "name": " VPS Box ",
        "amount_cents": 1200,
        "cycle": "yearly",
        "next_due": "2026-01-31",
        "category": " infra ",
        "active": True,
    })
    assert s["id"] == "vps" and s["category"] == "infra"
    assert LC.monthly_cost_cents(s) == 100
    assert LC.advance_next_due("2026-01-31", "monthly", "2026-02-15") == "2026-02-28"


def test_upcoming_and_summary_and_shell_state(tmp_path):
    subs = app._load_db(tmp_path / "subs.json")
    state = app.build_state(subs)
    assert state["summary"]["active_count"] == 2
    assert state["summary"]["monthly_total_cents"] == 1320
    assert len(state["upcoming"]) == 2


def test_fail_closed_invalid_subscription():
    with pytest.raises(ValueError):
        LC.validate_subscription({"id": "x", "name": "X", "amount_cents": True, "cycle": "monthly", "next_due": "2026-01-01"})
    with pytest.raises(ValueError):
        LC.advance_next_due("2026-02-30", "monthly", "2026-03-01")
