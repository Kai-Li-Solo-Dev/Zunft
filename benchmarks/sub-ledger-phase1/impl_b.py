"""Adapter: maps the spec's cents-based function API onto B's Decimal/dataclass API.
Pure translation only — every decision (validation, rounding, dates) is B's own code."""
import sys
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
sys.path.insert(0, str(Path(__file__).resolve().parent / "baseline-claude"))
from subtracker import models as M, logic as LG

def _to_b(d):
    d = dict(d)
    if "amount_cents" in d:
        v = d.pop("amount_cents")
        d["amount"] = (Decimal(v) / 100) if (type(v) is int) else v
    return d

def _cents(x):
    return int((x * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))

def _to_spec(s):
    return {"id": s.id, "name": s.name, "amount_cents": _cents(s.amount), "cycle": s.cycle.value,
            "next_due": s.next_due.isoformat(), "category": s.category, "active": s.active}

def validate_subscription(sub):
    if not isinstance(sub, dict):
        raise ValueError("not a dict")
    return _to_spec(M.parse_subscription(_to_b(sub)))

def monthly_cost_cents(sub):
    s = M.parse_subscription(_to_b(sub))
    return _cents(LG.monthly_cost(s)) if s.active else 0

def advance_next_due(next_due, cycle, as_of):
    a = M.parse_date(next_due); t = M.parse_date(as_of)
    return LG.next_occurrence(a, M._parse_cycle(cycle), t).isoformat()

def upcoming_renewals(subs, as_of, within_days):
    t = M.parse_date(as_of)
    out = []
    for r in LG.upcoming_renewals([M.parse_subscription(_to_b(s)) for s in subs], within_days, today=t):
        d = _to_spec(r.subscription); d["next_due"] = r.due.isoformat(); d["days_until"] = r.days_until
        out.append(d)
    return out

def summarize_ledger(subs):
    s = LG.summary([M.parse_subscription(_to_b(x)) for x in subs])
    return {"active_count": s.active_count, "monthly_total_cents": _cents(s.monthly_total),
            "yearly_total_cents": _cents(s.monthly_total) * 12,
            "by_category": {k: _cents(v) for k, v in s.monthly_by_category.items()}}
