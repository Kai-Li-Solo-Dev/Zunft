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
