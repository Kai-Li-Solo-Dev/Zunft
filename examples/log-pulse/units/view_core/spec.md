# view_core Specification

## Goal
- Provide the pure, deterministic TypeScript health classification, service card builder, and dashboard summary core for `log-pulse`.

## Requirements
1. **`classifyHealth(metric: ServiceMetric): "healthy" | "degraded" | "critical"`**: Validate `metric` is a non-null object with finite numbers `total > 0`, `0 <= error_rate_bps <= 10000`, `p95_ms >= 0`; else throw `Error`. Return `"critical"` if `error_rate_bps >= 500` or `p95_ms >= 1000`; return `"degraded"` if `error_rate_bps >= 100` or `p95_ms >= 400`; otherwise return `"healthy"`.
2. **`buildServiceCards(metrics: ServiceMetric[], onlyUnhealthy: boolean): ServiceCard[]`**: Call `classifyHealth(m)` on each metric, producing a new object `{ ...m, health, error_rate_pct }` where `error_rate_pct` is `(m.error_rate_bps / 100).toFixed(2) + "%"`. If `onlyUnhealthy` is `true`, retain only `"critical"` and `"degraded"` items. Sort by severity (`"critical"` = 0, `"degraded"` = 1, `"healthy"` = 2), then descending `error_rate_bps`, then ascending `service`.
3. **`summarizeDashboard(metrics: ServiceMetric[]): DashboardSummary`**: Call `classifyHealth(m)` on each metric. Compute `total_services`, `total_requests` (sum of `m.total`), `critical_count`, `degraded_count`, `healthy_count`, and `overall_health` (`"critical"` if `critical_count > 0`, else `"degraded"` if `degraded_count > 0`, else `"healthy"`, including empty input).

## Scope & Boundaries
- Pure TypeScript compatible with Node.js native `--experimental-strip-types` (no enums, no namespaces, no external npm imports).
- Shared types `ServiceMetric`, `HealthStatus`, `ServiceCard`, `DashboardSummary` defined in `types.ts`.
- Zero disk/network I/O, zero mutation of input arrays or objects.
