# Product Brief: `log-pulse` (Phase 1)

Build **`log-pulse`**, a lightweight, zero-external-dependency, 3-language log diagnostic tool with three pure core modules sharing one canonical JSON contract, plus a thin end-to-end runner/verification script.

- **Languages**: **Rust** (`parse_core`) + **Python** (`metrics_core`) + **TypeScript** (`view_core`, Node.js native `--experimental-strip-types` / Node 22+ `.ts` compatible)
- **Constraints**: Standard library only in all three languages. Zero disk/network I/O inside the three pure core modules. Strict fail-closed validation on invalid inputs.

---

## Shared Data Contract

### `LogEntry` (output of Rust `parse_core`, JSON input to Python `metrics_core`)
- `timestamp`: strict 20-char UTC ISO-8601 string `YYYY-MM-DDTHH:MM:SSZ` (month `01..=12`, day `01..=31`, hour `00..=23`, minute `00..=59`, second `00..=59`)
- `level`: exact uppercase string in `{"DEBUG", "INFO", "WARN", "ERROR"}` (case-sensitive)
- `service`: non-empty trimmed string containing no whitespace
- `status`: integer in `100..=599`
- `latency_ms`: integer `>= 0`

### `ServiceMetric` (output of Python `metrics_core`, JSON input to TypeScript `view_core`)
- `service`: `string`
- `total`: `integer` (`> 0`)
- `error_count`: `integer` (`>= 0`)
- `error_rate_bps`: `integer` in `0..=10000` (basis points: `round(error_count * 10000 / total)`, e.g. 5.00% = `500`)
- `p50_ms`: `integer` (`>= 0`)
- `p95_ms`: `integer` (`>= 0`)

---

## Module 1: `parse_core` (Rust)

Shared struct:
```rust
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LogEntry {
    pub timestamp: String,
    pub level: String,
    pub service: String,
    pub status: u16,
    pub latency_ms: u32,
}
```

Required public functions:
1. `pub fn parse_log_line(line: &str) -> Result<LogEntry, String>`
   - Splits `line` on `|` into **exactly 5** fields (`timestamp|level|service|status|latency_ms`), trimming surrounding whitespace on each field.
   - Validates all 5 fields against the `LogEntry` contract above.
   - Returns `Ok(LogEntry)` or `Err(message)` on any violation.
2. `pub fn is_error_entry(entry: &LogEntry) -> bool`
   - Returns `true` if `entry.level == "ERROR"` OR `entry.status >= 500`; otherwise `false`.
3. `pub fn filter_valid_logs(lines: &[&str]) -> (Vec<LogEntry>, usize)`
   - Skips blank / whitespace-only lines (counted as neither valid nor invalid).
   - For each non-blank line, calls `parse_log_line`: collects `Ok(entry)` in order and increments `invalid_count` on `Err(_)`.
   - Returns `(entries, invalid_count)`.

---

## Module 2: `metrics_core` (Python)

Required public functions:
1. `percentile_ms(latencies: list[int], pct: int) -> int`
   - Validates `latencies` is a non-empty list of ints `>= 0` (reject `bool`) and `pct` is an `int` (reject `bool`) with `1 <= pct <= 100`; otherwise raises `ValueError`.
   - Uses exact nearest-rank method on sorted `latencies`: `idx = math.ceil(pct / 100 * len(sorted_vals)) - 1`, clamped to `[0, len - 1]`. Returns `sorted_vals[idx]`.
2. `compute_service_metrics(entries: list[dict]) -> list[dict]`
   - Validates `entries` is a `list` of `dict`s; each dict must have valid `service` (non-empty `str`), `level` in `{"DEBUG", "INFO", "WARN", "ERROR"}`, `status` (`int` in `100..=599`, reject `bool`), and `latency_ms` (`int >= 0`, reject `bool`); otherwise raises `ValueError`.
   - Groups entries by `service`, sorted ascending by `service`.
   - For each service computes `total`, `error_count` (`level == "ERROR"` or `status >= 500`), `error_rate_bps` (`round(error_count * 10000 / total)`), `p50_ms` (`percentile_ms(latencies, 50)`), and `p95_ms` (`percentile_ms(latencies, 95)`).
   - Returns `[]` when `entries` is empty.
3. `detect_latency_spikes(entries: list[dict], multiplier_x10: int) -> list[dict]`
   - Validates `multiplier_x10` is an `int` (reject `bool`) `>= 10` (e.g. `20` = `2.0x` P50, `15` = `1.5x` P50); otherwise raises `ValueError`.
   - Reuses `compute_service_metrics(entries)` to obtain each service's `p50_ms`.
   - Returns a new list of copied entry dicts where `latency_ms * 10 > p50_ms * multiplier_x10` (when `p50_ms == 0`, any `latency_ms > 0` counts as a spike), each with an added `"p50_ms": int` field, sorted by `(-latency_ms, service, timestamp)`.

---

## Module 3: `view_core` (TypeScript)

Shared interface:
```ts
export interface ServiceMetric {
  service: string;
  total: number;
  error_count: number;
  error_rate_bps: number;
  p50_ms: number;
  p95_ms: number;
}
```

Required public functions:
1. `export function classifyHealth(metric: ServiceMetric): "healthy" | "degraded" | "critical"`
   - Validates `metric.total > 0`, `metric.error_rate_bps >= 0 && metric.error_rate_bps <= 10000`, `metric.p95_ms >= 0` (and finite numbers); otherwise throws `Error`.
   - `"critical"` if `error_rate_bps >= 500` OR `p95_ms >= 1000`.
   - `"degraded"` if `error_rate_bps >= 100` OR `p95_ms >= 400`.
   - Otherwise `"healthy"`.
2. `export function buildServiceCards(metrics: ServiceMetric[], onlyUnhealthy: boolean): Array<ServiceMetric & { health: "healthy" | "degraded" | "critical"; error_rate_pct: string }>`
   - Uses `classifyHealth(m)` for each metric, sets `error_rate_pct` to `(m.error_rate_bps / 100).toFixed(2) + "%"` (e.g. `500` -> `"5.00%"`).
   - If `onlyUnhealthy` is `true`, retains only `"critical"` and `"degraded"` items.
   - Sorts by severity (`"critical"` < `"degraded"` < `"healthy"`), then descending `error_rate_bps`, then ascending `service`.
3. `export function summarizeDashboard(metrics: ServiceMetric[]): { total_services: number; total_requests: number; critical_count: number; degraded_count: number; healthy_count: number; overall_health: "healthy" | "degraded" | "critical" }`
   - Uses `classifyHealth(m)` on each metric.
   - Computes `total_services`, `total_requests` (sum of `total`), and counts per health level.
   - `overall_health`: `"critical"` if `critical_count > 0`, else `"degraded"` if `degraded_count > 0`, else `"healthy"` (including empty input).

---

## End-to-End Deliverable
- Unit tests passing in all 3 languages (Rust, Python, TypeScript).
- A thin end-to-end driver feeding sample pipe-delimited log lines through Rust `parse_core` -> Python `metrics_core` -> TypeScript `view_core` and verifying the final dashboard summary.
