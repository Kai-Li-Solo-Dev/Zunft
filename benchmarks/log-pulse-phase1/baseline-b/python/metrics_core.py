"""metrics_core: pure per-service metrics over validated LogEntry dicts.

Standard library only, no I/O. See ``metrics_cli.py`` for the stdin/stdout adapter.
"""

from __future__ import annotations

LEVELS = frozenset({"DEBUG", "INFO", "WARN", "ERROR"})
STATUS_MIN = 100
STATUS_MAX = 599
BPS_SCALE = 10_000


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def _is_int(value: object) -> bool:
    """True for real ints only (``bool`` is a subclass of ``int`` and is rejected)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_entry(entry: object, index: int) -> None:
    if not isinstance(entry, dict):
        raise ValueError(f"entries[{index}] must be a dict, got {type(entry).__name__}")

    service = entry.get("service")
    if not isinstance(service, str) or not service:
        raise ValueError(f"entries[{index}].service must be a non-empty str")

    level = entry.get("level")
    if not isinstance(level, str) or level not in LEVELS:
        raise ValueError(f"entries[{index}].level must be one of {sorted(LEVELS)}")

    status = entry.get("status")
    if not _is_int(status) or not STATUS_MIN <= status <= STATUS_MAX:
        raise ValueError(f"entries[{index}].status must be an int in {STATUS_MIN}..={STATUS_MAX}")

    latency = entry.get("latency_ms")
    if not _is_int(latency) or latency < 0:
        raise ValueError(f"entries[{index}].latency_ms must be an int >= 0")


def _validate_entries(entries: object) -> None:
    if not isinstance(entries, list):
        raise ValueError(f"entries must be a list, got {type(entries).__name__}")
    for i, entry in enumerate(entries):
        _validate_entry(entry, i)


def _is_error(entry: dict) -> bool:
    return entry["level"] == "ERROR" or entry["status"] >= 500


def _round_ratio(numerator: int, denominator: int) -> int:
    """Exact ``round(numerator / denominator)`` for non-negative ints.

    Matches Python's ``round`` (half-to-even) on the exact rational value while
    avoiding any float-precision drift for large inputs.
    """
    quotient, remainder = divmod(numerator, denominator)
    twice = 2 * remainder
    if twice > denominator or (twice == denominator and quotient % 2 == 1):
        quotient += 1
    return quotient


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def percentile_ms(latencies: list[int], pct: int) -> int:
    """Nearest-rank percentile of ``latencies``.

    ``idx = ceil(pct / 100 * n) - 1`` clamped to ``[0, n - 1]``, computed with
    exact integer arithmetic (``ceil(pct * n / 100)``) so that e.g. pct=7, n=100
    is not pushed one rank too high by float rounding.
    """
    if not isinstance(latencies, list) or not latencies:
        raise ValueError("latencies must be a non-empty list")
    for i, value in enumerate(latencies):
        if not _is_int(value) or value < 0:
            raise ValueError(f"latencies[{i}] must be an int >= 0")
    if not _is_int(pct) or not 1 <= pct <= 100:
        raise ValueError("pct must be an int in 1..=100")

    sorted_vals = sorted(latencies)
    n = len(sorted_vals)
    rank = -(-pct * n // 100)  # integer ceil(pct * n / 100)
    idx = min(max(rank - 1, 0), n - 1)
    return sorted_vals[idx]


def compute_service_metrics(entries: list[dict]) -> list[dict]:
    """Group entries by service and compute ServiceMetric dicts, sorted by service."""
    _validate_entries(entries)

    groups: dict[str, list[dict]] = {}
    for entry in entries:
        groups.setdefault(entry["service"], []).append(entry)

    metrics = []
    for service in sorted(groups):
        group = groups[service]
        total = len(group)
        error_count = sum(1 for e in group if _is_error(e))
        latencies = [e["latency_ms"] for e in group]
        metrics.append(
            {
                "service": service,
                "total": total,
                "error_count": error_count,
                "error_rate_bps": _round_ratio(error_count * BPS_SCALE, total),
                "p50_ms": percentile_ms(latencies, 50),
                "p95_ms": percentile_ms(latencies, 95),
            }
        )
    return metrics


def detect_latency_spikes(entries: list[dict], multiplier_x10: int) -> list[dict]:
    """Return copies of entries whose latency exceeds ``multiplier_x10 / 10`` x service P50.

    Each returned dict gains a ``"p50_ms"`` field; results are sorted by
    ``(-latency_ms, service, timestamp)``.
    """
    if not _is_int(multiplier_x10) or multiplier_x10 < 10:
        raise ValueError("multiplier_x10 must be an int >= 10")

    p50_by_service = {m["service"]: m["p50_ms"] for m in compute_service_metrics(entries)}

    # timestamp is a sort key here, so require it on every entry (fail closed
    # instead of leaking KeyError/TypeError, independent of which entries spike).
    for i, entry in enumerate(entries):
        if not isinstance(entry.get("timestamp"), str):
            raise ValueError(f"entries[{i}].timestamp must be a str")

    spikes = []
    for entry in entries:
        p50 = p50_by_service[entry["service"]]
        # With p50 == 0 this reduces to latency_ms > 0, as the brief requires.
        if entry["latency_ms"] * 10 > p50 * multiplier_x10:
            spikes.append({**entry, "p50_ms": p50})

    spikes.sort(key=lambda e: (-e["latency_ms"], e["service"], e["timestamp"]))
    return spikes
