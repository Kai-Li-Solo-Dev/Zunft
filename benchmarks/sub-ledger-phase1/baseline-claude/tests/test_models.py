from datetime import date
from decimal import Decimal

import pytest

from subtracker.models import Cycle, ValidationError, parse_subscription

VALID = {"id": "a1", "name": "Netflix", "amount": "15.49", "cycle": "monthly", "next_due": "2026-01-15"}


def make(**overrides):
    data = {**VALID, **overrides}
    return parse_subscription({k: v for k, v in data.items() if v is not _DROP})


_DROP = object()


def test_valid_with_defaults():
    s = make()
    assert s.amount == Decimal("15.49")
    assert s.cycle is Cycle.MONTHLY
    assert s.next_due == date(2026, 1, 15)
    assert s.category == "general"
    assert s.active is True


def test_normalises_values():
    s = make(name="  Spotify ", cycle=" Yearly", category=" Music ", amount=10)
    assert (s.name, s.cycle, s.category, s.amount) == ("Spotify", Cycle.YEARLY, "music", Decimal("10.00"))


def test_float_amount_is_converted_without_float_error():
    assert make(amount=0.1).amount == Decimal("0.10")


def test_blank_category_defaults():
    assert make(category="   ").category == "general"


def test_round_trip_to_dict():
    s = make(active=False, category="video")
    assert parse_subscription(s.to_dict()) == s


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", ""),
        ("name", "   "),
        ("name", 123),
        ("name", "x" * 101),
        ("amount", "-1"),
        ("amount", "abc"),
        ("amount", "1.999"),
        ("amount", "NaN"),
        ("amount", "Infinity"),
        ("amount", float("inf")),
        ("amount", True),
        ("amount", None),
        ("amount", [1]),
        ("amount", "10000000000"),
        ("cycle", "daily"),
        ("cycle", 1),
        ("next_due", "2026-02-30"),
        ("next_due", "15/01/2026"),
        ("next_due", "2026-1-5"),
        ("next_due", 20260115),
        ("category", 5),
        ("active", "yes"),
        ("active", 1),
        ("id", ""),
        ("id", 7),
    ],
)
def test_rejects_bad_field(field, value):
    with pytest.raises(ValidationError) as exc:
        make(**{field: value})
    assert field in exc.value.errors


@pytest.mark.parametrize("field", ["id", "name", "amount", "cycle", "next_due"])
def test_required_fields(field):
    with pytest.raises(ValidationError) as exc:
        make(**{field: _DROP})
    assert exc.value.errors[field] == "is required"


def test_unknown_field_rejected():
    with pytest.raises(ValidationError) as exc:
        make(ammount="1")
    assert exc.value.errors == {"ammount": "unknown field"}


def test_collects_all_errors():
    with pytest.raises(ValidationError) as exc:
        parse_subscription({"id": "x", "name": "", "amount": "-1", "cycle": "hourly", "next_due": "nope"})
    assert set(exc.value.errors) == {"name", "amount", "cycle", "next_due"}


def test_non_mapping_rejected():
    with pytest.raises(ValidationError):
        parse_subscription(["not", "a", "dict"])


def test_zero_amount_allowed():
    assert make(amount="0").amount == Decimal("0.00")
