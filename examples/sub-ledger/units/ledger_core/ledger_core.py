from datetime import datetime, timedelta
from calendar import monthrange
from typing import Dict, List, Optional


def validate_subscription(sub):
    if not isinstance(sub, dict):
        raise ValueError("invalid subscription")
    sid, name, amt, cycle, due = sub.get("id"), sub.get("name"), sub.get("amount_cents"), sub.get("cycle"), sub.get("next_due")
    cat, active = sub.get("category", "general"), sub.get("active", True)
    if not (isinstance(sid, str) and sid.strip() and isinstance(name, str) and name.strip() and type(amt) is int and amt > 0 and cycle in ("weekly", "monthly", "yearly") and isinstance(due, str) and len(due) == 10 and isinstance(cat, str) and isinstance(active, bool)):
        raise ValueError("invalid subscription")
    datetime.fromisoformat(due)
    return {"id": sid.strip(), "name": name.strip(), "amount_cents": amt, "cycle": cycle, "next_due": due, "category": cat.strip() or "general", "active": active}


def monthly_cost_cents(sub):
    if not sub["active"]:
        return 0
    cycle = sub["cycle"]
    amount = sub["amount_cents"]
    if cycle == "weekly":
        return round(amount * 52 / 12)
    elif cycle == "monthly":
        return amount
    elif cycle == "yearly":
        return round(amount / 12)
    else:
        raise ValueError("invalid cycle")


def advance_next_due(next_due, cycle, as_of):
    try:
        due = datetime.strptime(next_due, "%Y-%m-%d")
    except (ValueError, TypeError):
        raise ValueError("invalid next_due")
    try:
        datetime.strptime(as_of, "%Y-%m-%d")
    except (ValueError, TypeError):
        raise ValueError("invalid as_of")
    if cycle not in ("weekly", "monthly", "yearly"):
        raise ValueError("invalid cycle")
    if cycle == "weekly":
        updated = due + timedelta(days=7)
    elif cycle == "monthly":
        year = due.year + (due.month // 12)
        month = due.month % 12 + 1
        last_day = monthrange(year, month)[1]
        updated = due.replace(year=year, month=month, day=min(due.day, last_day))
    else:
        year = due.year + 1
        last_day = monthrange(year, due.month)[1]
        updated = due.replace(year=year, day=min(due.day, last_day))
    return updated.strftime("%Y-%m-%d")


def upcoming_renewals(subs, as_of, within_days):
    if not isinstance(within_days, int) or isinstance(within_days, bool) or within_days < 0:
        raise ValueError("within_days must be a non-negative integer")
    try:
        as_of_date = datetime.fromisoformat(as_of).date()
    except Exception as exc:
        raise ValueError("as_of must be a valid ISO date") from exc
    result = []
    for sub in subs:
        if sub.get("active") is not True:
            continue
        due_date = datetime.fromisoformat(sub["next_due"]).date()
        days_until = (due_date - as_of_date).days
        if 0 <= days_until <= within_days:
            item = dict(sub)
            item["days_until"] = days_until
            result.append(item)
    result.sort(key=lambda x: (x["next_due"], x["id"]))
    return result


def summarize_ledger(subs):
    active_count = 0
    monthly_total_cents = 0
    by_category = {}
    for sub in subs:
        if not sub.get("active"):
            continue
        active_count += 1
        amount = sub["amount_cents"]
        cycle = sub.get("cycle", "monthly")
        if cycle == "yearly":
            monthly = amount // 12
        else:
            monthly = amount
        monthly_total_cents += monthly
        cat = sub.get("category")
        by_category[cat] = by_category.get(cat, 0) + monthly
    yearly_total_cents = monthly_total_cents * 12
    by_category = {k: by_category[k] for k in sorted(by_category)}
    return {
        "active_count": active_count,
        "monthly_total_cents": monthly_total_cents,
        "yearly_total_cents": yearly_total_cents,
        "by_category": by_category,
    }
