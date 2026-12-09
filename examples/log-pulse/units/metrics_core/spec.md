# metrics_core Specification

## Goal
- Provide the pure, deterministic Python statistical aggregation and latency spike detection core for `log-pulse`.

## Requirements
1. **`percentile_ms(latencies: list[int], pct: int) -> int`**: Validate `latencies` is a non-empty list of ints `>= 0` (reject `bool`) and `pct` is an `int` (reject `bool`) with `1 <= pct <= 100`; else raise `ValueError`. Sort `latencies` ascending and return `sorted_vals[idx]` using exact nearest-rank formula `idx = max(0, min(len(sorted_vals) - 1, math.ceil(pct / 100 * len(sorted_vals)) - 1))`.
2. **`compute_service_metrics(entries: list[dict]) -> list[dict]`**: Validate `entries` is a `list` of `dict`s; each dict must have `service` (non-empty `str` after strip), `level` in `{"DEBUG", "INFO", "WARN", "ERROR"}`, `status` (`int` in `100..=599`, reject `bool`), and `latency_ms` (`int >= 0`, reject `bool`); else raise `ValueError`. Return `[]` if `entries` is empty. Group by `service` sorted ascending by `service`; for each service compute `service`, `total`, `error_count` (`level == "ERROR"` or `status >= 500`), `error_rate_bps` (`round(error_count * 10000 / total)`), `p50_ms` (`percentile_ms(latencies, 50)`), and `p95_ms` (`percentile_ms(latencies, 95)`).
3. **`detect_latency_spikes(entries: list[dict], multiplier_x10: int) -> list[dict]`**: Validate `multiplier_x10` is an `int` (reject `bool`) `>= 10`; else raise `ValueError`. Reuse `compute_service_metrics(entries)` to obtain each service's `p50_ms`. Return a new list of copied entry dicts where `latency_ms * 10 > p50_ms * multiplier_x10` (when `p50_ms == 0`, any `latency_ms > 0` counts as a spike), each copied with `"p50_ms": int`, sorted by `(-latency_ms, service, timestamp)`.

## Scope & Boundaries
- Pure Python standard library only (`math`).
- Zero disk/network I/O, zero mutation of input lists or dicts.
- Strict fail-closed validation: all invalid inputs raise `ValueError`.
