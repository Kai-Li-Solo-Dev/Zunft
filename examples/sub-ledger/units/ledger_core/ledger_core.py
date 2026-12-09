from datetime import datetime, date, timedelta
from calendar import monthrange
from typing import Dict, List


def validate_subscription(sub):
    if not isinstance(sub, dict):
        raise ValueError("invalid subscription")
    sid, name = sub.get("id"), sub.get("name")
    amt, cycle, due = sub.get("amount_cents"), sub.get("cycle"), sub.get("next_due")
    cat, active = sub.get("category", "general"), sub.get("active", True)
    ok = (
        isinstance(sid, str) and bool(sid.strip()) and isinstance(name, str) and bool(name.strip())
        and type(amt) is int and amt > 0 and cycle in ("weekly", "monthly", "yearly")
        and isinstance(due, str) and len(due) == 10 and isinstance(cat, str) and isinstance(active, bool)
    )
    if not ok:
        raise ValueError("invalid subscription")
    date.fromisoformat(due)
    return {
        "id": sid.strip(), "name": name.strip(), "amount_cents": amt, "cycle": cycle,
        "next_due": due, "category": cat.strip() or "general", "active": active,
    }


def monthly_cost_cents(sub):
    if not sub.get("active", True):
        return 0
    cycle = sub["cycle"]
    amount_cents = sub["amount_cents"]
    if cycle == "weekly":
        return round(amount_cents * 52 / 12)
    if cycle == "monthly":
        return amount_cents
    if cycle == "yearly":
        return round(amount_cents / 12)
    raise ValueError("invalid cycle")


def advance_next_due(next_due, cycle, as_of):
    for s in (next_due, as_of):
        if not (isinstance(s, str) and len(s) == 10 and s[4] == '-' and s[7] == '-' and s[:4].isdigit() and s[5:7].isdigit() and s[8:].isdigit()):
            raise ValueError("invalid date")
    if cycle not in ("weekly", "monthly", "yearly"):
        raise ValueError("invalid cycle")
    due = date.fromisoformat(next_due)
    target = date.fromisoformat(as_of)
    orig_day = due.day
    while due < target:
        if cycle == "weekly":
            due += timedelta(days=7)
            continue
        total_m = due.year * 12 + (due.month - 1) + (1 if cycle == "monthly" else 12)
        y, m = divmod(total_m, 12)
        due = date(y, m + 1, min(orig_day, monthrange(y, m + 1)[1]))
    return due.isoformat()


def upcoming_renewals(subs, as_of, within_days):
    if not (isinstance(as_of, str) and len(as_of) == 10 and type(within_days) is int and within_days >= 0):
        raise ValueError("invalid input")
    as_of_date = date.fromisoformat(as_of)
    out = [
        {**sub, "days_until": (date.fromisoformat(sub["next_due"]) - as_of_date).days}
        for sub in subs
        if sub.get("active") is True and 0 <= (date.fromisoformat(sub["next_due"]) - as_of_date).days <= within_days
    ]
    return sorted(out, key=lambda x: (x["next_due"], x["id"]))


def summarize_ledger(subs):
    active_subs = [s for s in subs if s.get("active") is True]
    active_count = len(active_subs)
    monthly_total_cents = 0
    by_category = {}
    for s in active_subs:
        cost = monthly_cost_cents(s)
        monthly_total_cents += cost
        category = s.get("category", "general")
        by_category[category] = by_category.get(category, 0) + cost
    yearly_total_cents = monthly_total_cents * 12
    by_category = {k: by_category[k] for k in sorted(by_category)}
    return {
        "active_count": active_count,
        "monthly_total_cents": monthly_total_cents,
        "yearly_total_cents": yearly_total_cents,
        "by_category": by_category,
    }
