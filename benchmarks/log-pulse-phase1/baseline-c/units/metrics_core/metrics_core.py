"""metrics_core: pure, stdlib-only aggregation of LogEntry dicts into ServiceMetric dicts.

No disk or network I/O happens in this module. Invalid input fails closed with ValueError.
"""

from __future__ import annotations

LEVELS = frozenset({"DEBUG", "INFO", "WARN", "ERROR"})


def _is_int(value: object) -> bool:
    """True for real ints; bool is rejected even though it subclasses int."""
    return isinstance(value, int) and not isinstance(value, bool)


def percentile_ms(latencies: list[int], pct: int) -> int:
    """Exact nearest-rank percentile of non-negative integer latencies."""
    if not isinstance(latencies, list) or not latencies:
        raise ValueError("latencies must be a non-empty list")
    if not all(_is_int(v) and v >= 0 for v in latencies):
        raise ValueError("latencies must contain only ints >= 0")
    if not _is_int(pct) or not 1 <= pct <= 100:
        raise ValueError("pct must be an int in 1..=100")
    sorted_vals = sorted(latencies)
    # Integer form of ceil(pct / 100 * n) - 1, avoiding float error (e.g. 0.07 * 100 = 7.000000000000001).
    idx = -(-pct * len(sorted_vals) // 100) - 1
    idx = min(max(idx, 0), len(sorted_vals) - 1)
    return sorted_vals[idx]


def _validate_entry(entry: object) -> None:
    if not isinstance(entry, dict):
        raise ValueError("each entry must be a dict")
    service = entry.get("service")
    if not isinstance(service, str) or not service:
        raise ValueError(f"invalid service: {service!r}")
    if entry.get("level") not in LEVELS:
        raise ValueError(f"invalid level: {entry.get('level')!r}")
    status = entry.get("status")
    if not _is_int(status) or not 100 <= status <= 599:
        raise ValueError(f"invalid status: {status!r}")
    latency = entry.get("latency_ms")
    if not _is_int(latency) or latency < 0:
        raise ValueError(f"invalid latency_ms: {latency!r}")


def _is_error(entry: dict) -> bool:
    return entry["level"] == "ERROR" or entry["status"] >= 500


def _service_metric(service: str, group: list[dict]) -> dict:
    total = len(group)
    error_count = sum(1 for e in group if _is_error(e))
    latencies = [e["latency_ms"] for e in group]
    return {
        "service": service,
        "total": total,
        "error_count": error_count,
        "error_rate_bps": round(error_count * 10000 / total),
        "p50_ms": percentile_ms(latencies, 50),
        "p95_ms": percentile_ms(latencies, 95),
    }


def compute_service_metrics(entries: list[dict]) -> list[dict]:
    """Group entries by service (ascending) and compute one ServiceMetric per service."""
    if not isinstance(entries, list):
        raise ValueError("entries must be a list")
    groups: dict[str, list[dict]] = {}
    for entry in entries:
        _validate_entry(entry)
        groups.setdefault(entry["service"], []).append(entry)
    return [_service_metric(svc, groups[svc]) for svc in sorted(groups)]


def _is_spike(latency_ms: int, p50_ms: int, multiplier_x10: int) -> bool:
    # With p50_ms == 0 this reduces to latency_ms > 0, as the brief requires.
    return latency_ms * 10 > p50_ms * multiplier_x10


def detect_latency_spikes(entries: list[dict], multiplier_x10: int) -> list[dict]:
    """Return copies of entries slower than multiplier_x10/10 x their service's P50."""
    if not _is_int(multiplier_x10) or multiplier_x10 < 10:
        raise ValueError("multiplier_x10 must be an int >= 10")
    p50_by_service = {m["service"]: m["p50_ms"] for m in compute_service_metrics(entries)}
    if not all(isinstance(e.get("timestamp"), str) for e in entries):
        raise ValueError("every entry needs a str timestamp (used for spike ordering)")
    spikes = []
    for entry in entries:
        p50 = p50_by_service[entry["service"]]
        if _is_spike(entry["latency_ms"], p50, multiplier_x10):
            spikes.append({**entry, "p50_ms": p50})
    spikes.sort(key=lambda e: (-e["latency_ms"], e["service"], e["timestamp"]))
    return spikes
