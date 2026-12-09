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
