from typing import List, Dict
import math


def percentile_ms(latencies, pct):
    if not isinstance(latencies, list) or len(latencies) == 0:
        raise ValueError
    if not isinstance(pct, int) or isinstance(pct, bool) or pct < 1 or pct > 100:
        raise ValueError
    for value in latencies:
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError
    sorted_vals = sorted(latencies)
    idx = max(0, min(len(sorted_vals) - 1, math.ceil(pct / 100 * len(sorted_vals)) - 1))
    return sorted_vals[idx]


def compute_service_metrics(entries):
    if not isinstance(entries, list):
        raise ValueError("invalid entries")
    if not entries:
        return []
    by_svc = {}
    for e in entries:
        ok = (isinstance(e, dict) and isinstance(e.get("service"), str) and bool(e["service"].strip())
              and e.get("level") in ("DEBUG", "INFO", "WARN", "ERROR")
              and type(e.get("status")) is int and 100 <= e["status"] <= 599
              and type(e.get("latency_ms")) is int and e["latency_ms"] >= 0)
        if not ok:
            raise ValueError("invalid entry")
        by_svc.setdefault(e["service"], []).append(e)
    return [
        {"service": svc, "total": len(g),
         "error_count": (errs := sum(1 for x in g if x["level"] == "ERROR" or x["status"] >= 500)),
         "error_rate_bps": round(errs * 10000 / len(g)),
         "p50_ms": percentile_ms([x["latency_ms"] for x in g], 50),
         "p95_ms": percentile_ms([x["latency_ms"] for x in g], 95)}
        for svc, g in sorted(by_svc.items())
    ]


def detect_latency_spikes(entries, multiplier_x10):
    if isinstance(multiplier_x10, bool) or not isinstance(multiplier_x10, int) or multiplier_x10 < 10:
        raise ValueError("multiplier_x10 must be an int >= 10")
    metrics = compute_service_metrics(entries)
    p50_by_service = {m["service"]: m["p50_ms"] for m in metrics}
    spikes = []
    for entry in entries:
        p50 = p50_by_service[entry["service"]]
        latency = entry["latency_ms"]
        if p50 == 0:
            is_spike = latency > 0
        else:
            is_spike = latency * 10 > p50 * multiplier_x10
        if is_spike:
            item = dict(entry)
            item["p50_ms"] = p50
            spikes.append(item)
    spikes.sort(key=lambda d: (-d["latency_ms"], d["service"], d["timestamp"]))
    return spikes
