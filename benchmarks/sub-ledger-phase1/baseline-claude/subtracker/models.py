"""Subscription data model and input validation.

Money is represented as ``decimal.Decimal`` with at most 2 decimal places and
serialised to JSON as a string (e.g. ``"9.99"``) so no float rounding ever
touches stored amounts.
"""

from __future__ import annotations

import enum
import math
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

DEFAULT_CATEGORY = "general"
MAX_NAME_LEN = 100
MAX_CATEGORY_LEN = 50
MAX_AMOUNT = Decimal("1000000000")  # sanity cap
CENT = Decimal("0.01")

ALLOWED_FIELDS = {"id", "name", "amount", "cycle", "next_due", "category", "active"}


class Cycle(str, enum.Enum):
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class ValidationError(ValueError):
    """Raised for invalid subscription input. ``errors`` maps field -> message."""

    def __init__(self, errors: dict[str, str]):
        self.errors = dict(errors)
        detail = "; ".join(f"{k}: {v}" for k, v in sorted(self.errors.items()))
        super().__init__(f"invalid subscription: {detail}")


@dataclass(frozen=True)
class Subscription:
    id: str
    name: str
    amount: Decimal
    cycle: Cycle
    next_due: date
    category: str = DEFAULT_CATEGORY
    active: bool = True

    def to_dict(self) -> dict[str, Any]:
        """JSON-safe representation (amount as string, date as ISO)."""
        return {
            "id": self.id,
            "name": self.name,
            "amount": f"{self.amount:.2f}",
            "cycle": self.cycle.value,
            "next_due": self.next_due.isoformat(),
            "category": self.category,
            "active": self.active,
        }


# --- field parsers: each returns the clean value or raises ValueError(msg) ---

def _parse_id(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("must be a non-empty string")
    return value.strip()


def _parse_name(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("must be a string")
    value = value.strip()
    if not value:
        raise ValueError("must not be empty")
    if len(value) > MAX_NAME_LEN:
        raise ValueError(f"must be at most {MAX_NAME_LEN} characters")
    return value


def _parse_amount(value: Any) -> Decimal:
    # bool is a subclass of int; reject it explicitly.
    if isinstance(value, bool) or value is None:
        raise ValueError("must be a number")
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("must be a finite number")
        value = repr(value)  # shortest round-trip repr, e.g. 9.99 -> "9.99"
    if isinstance(value, (int, Decimal)):
        value = str(value)
    if not isinstance(value, str):
        raise ValueError("must be a number")
    try:
        amount = Decimal(value.strip())
    except InvalidOperation:
        raise ValueError("must be a number") from None
    if not amount.is_finite():
        raise ValueError("must be a finite number")
    if amount < 0:
        raise ValueError("must not be negative")
    if amount > MAX_AMOUNT:
        raise ValueError(f"must be at most {MAX_AMOUNT}")
    if amount != amount.quantize(CENT):
        raise ValueError("must have at most 2 decimal places")
    return amount.quantize(CENT)


def _parse_cycle(value: Any) -> Cycle:
    if isinstance(value, Cycle):
        return value
    if isinstance(value, str):
        try:
            return Cycle(value.strip().lower())
        except ValueError:
            pass
    allowed = ", ".join(c.value for c in Cycle)
    raise ValueError(f"must be one of: {allowed}")


def parse_date(value: Any) -> date:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            # strict YYYY-MM-DD
            if len(value.strip()) == 10:
                return date.fromisoformat(value.strip())
        except ValueError:
            pass
    raise ValueError("must be a date in YYYY-MM-DD format")


def _parse_category(value: Any) -> str:
    if value is None:
        return DEFAULT_CATEGORY
    if not isinstance(value, str):
        raise ValueError("must be a string")
    value = value.strip().lower()
    if not value:
        return DEFAULT_CATEGORY
    if len(value) > MAX_CATEGORY_LEN:
        raise ValueError(f"must be at most {MAX_CATEGORY_LEN} characters")
    return value


def _parse_active(value: Any) -> bool:
    if value is None:
        return True
    if not isinstance(value, bool):
        raise ValueError("must be true or false")
    return value


_REQUIRED = {
    "id": _parse_id,
    "name": _parse_name,
    "amount": _parse_amount,
    "cycle": _parse_cycle,
    "next_due": parse_date,
}
_OPTIONAL = {
    "category": _parse_category,
    "active": _parse_active,
}


def parse_subscription(data: Mapping[str, Any]) -> Subscription:
    """Validate raw input (e.g. decoded JSON) and build a ``Subscription``.

    All problems are collected and raised together as one ``ValidationError``.
    Unknown fields are rejected so typos (``"ammount"``) don't pass silently.
    """
    if not isinstance(data, Mapping):
        raise ValidationError({"_": "expected an object"})

    errors: dict[str, str] = {}
    clean: dict[str, Any] = {}

    for key in sorted(set(data) - ALLOWED_FIELDS, key=str):
        errors[str(key)] = "unknown field"

    for key, parser in _REQUIRED.items():
        if key not in data:
            errors[key] = "is required"
            continue
        try:
            clean[key] = parser(data[key])
        except ValueError as exc:
            errors[key] = str(exc)

    for key, parser in _OPTIONAL.items():
        try:
            clean[key] = parser(data.get(key))
        except ValueError as exc:
            errors[key] = str(exc)

    if errors:
        raise ValidationError(errors)
    return Subscription(**clean)
