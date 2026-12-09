# log-pulse (Phase 1)

Pipeline: pipe-delimited log lines -> **Rust `parse_core`** -> `LogEntry` JSON -> **Python `metrics_core`** -> `ServiceMetric` JSON -> **TypeScript `view_core`** -> dashboard.

| Module | Pure core | I/O adapter | Tests |
|---|---|---|---|
| parse_core (Rust) | `rust/parse_core/src/lib.rs` | `rust/parse_core/src/main.rs` (`parse_cli`) | in `lib.rs` (`#[cfg(test)]`) |
| metrics_core (Python) | `python/metrics_core.py` | `python/metrics_cli.py` | `python/tests/test_metrics_core.py` |
| view_core (TypeScript) | `ts/view_core.ts` | `ts/view_cli.ts` | `ts/view_core.test.ts` |

Core modules use the standard library only and do no I/O; adapters only move JSON over stdin/stdout.

## Running

```sh
(cd rust/parse_core && cargo test --offline)
(cd python && python3 -m pytest -q)
(cd ts && node --experimental-strip-types --test view_core.test.ts)
python3 e2e/run_e2e.py        # builds parse_cli, runs e2e/sample.log through all three stages
```

## Interpretation notes (where the brief is ambiguous)

- **Percentile rank** uses exact integer `ceil(pct * n / 100)`; the literal float formula gives the wrong rank for e.g. `pct=7, n=100`.
- **`error_rate_bps`** follows Python `round()` (half-to-even) on the exact ratio, computed with integers.
- **Timestamp day** is range-checked `01..=31` only, per contract (no calendar check, so `02-31` is accepted).
- **Numeric fields** in `parse_core` must be plain ASCII digits (no `+`/`-` sign); latency must fit `u32`.
- **`detect_latency_spikes`** additionally requires `timestamp: str` on every entry, since it is a sort key.
- **`view_core` string ordering** uses code-unit comparison, not `localeCompare`, to match Python's ordering.
