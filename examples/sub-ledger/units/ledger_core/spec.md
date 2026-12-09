# ledger_core Specification

## Goal
- Provide the pure, deterministic core logic for `sub-ledger`, a personal subscription & recurring expense tracker modeled after Wallos's core billing invariants (strict cycle validation, integer-cent math, safe date rollover, upcoming renewals, and category totals).

## Requirements
1. **`validate_subscription(sub: dict) -> dict`**: Validate and normalize a subscription dict with keys `id` (non-empty str after strip), `name` (non-empty str after strip), `amount_cents` (int > 0, reject bool), `cycle` (exact str in `{"weekly", "monthly", "yearly"}`), `next_due` (strict ISO date `YYYY-MM-DD`, calendar-valid), `category` (str, strip whitespace, default `"general"` if omitted or blank), `active` (bool, default `True` if omitted). Raise `ValueError` on any invalid or missing required field. Return a new normalized dict without mutating input.
2. **`monthly_cost_cents(sub: dict) -> int`**: Given a normalized subscription dict, return `0` if `not sub.get("active", True)`. Otherwise validate `cycle` in `{"weekly", "monthly", "yearly"}` (raise `ValueError` if invalid) and return normalized monthly cost in integer cents: `weekly` -> `round(amount_cents * 52 / 12)`, `monthly` -> `amount_cents`, `yearly` -> `round(amount_cents / 12)`.
3. **`advance_next_due(next_due: str, cycle: str, as_of: str) -> str`**: Validate `next_due` and `as_of` as strict calendar-valid ISO `YYYY-MM-DD` strings and `cycle` in `{"weekly", "monthly", "yearly"}` (raise `ValueError` otherwise). While `d < as_of_date`: if `cycle == "weekly"` add 7 days; if `cycle == "monthly"` add 1 month preserving the original day-of-month clamped to the target month's last day (`calendar.monthrange`); if `cycle == "yearly"` add 1 year clamping Feb 29 to Feb 28 on non-leap years. Return the resulting ISO `YYYY-MM-DD` string.
4. **`upcoming_renewals(subs: list[dict], as_of: str, within_days: int) -> list[dict]`**: Validate `as_of` (ISO date) and `within_days` (int >= 0, not bool; else raise `ValueError`). Return a new list of dicts for all active subscriptions whose `next_due` satisfies `0 <= (due_date - as_of_date).days <= within_days`, each copied with an added `"days_until": int` field, sorted by `(next_due, id)`.
5. **`summarize_ledger(subs: list[dict]) -> dict`**: Given a list of normalized subscriptions, compute `active_count` (count of subs with `active is True`), `monthly_total_cents` (sum of `monthly_cost_cents(s)`), `yearly_total_cents` (`monthly_total_cents * 12`), and `by_category` (dict mapping each active category to its summed `monthly_cost_cents`, sorted by category key).

## Scope & Boundaries
- Pure Python standard library only (`calendar`, `datetime`).
- Zero disk I/O, zero network calls, zero global mutable state.
- Strict Fail-Closed validation: all invalid inputs raise `ValueError`.
