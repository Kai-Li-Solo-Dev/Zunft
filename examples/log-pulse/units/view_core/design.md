### classifyHealth
- 拿到：metric: ServiceMetric
- 交出："healthy" | "degraded" | "critical"
- 要做的事：Validate metric is non-null object with finite numbers total > 0, 0 <= error_rate_bps <= 10000, p95_ms >= 0; else throw Error; Return "critical" if error_rate_bps >= 500 or p95_ms >= 1000; Return "degraded" if error_rate_bps >= 100 or p95_ms >= 400; Otherwise return "healthy".
- 例子：
  - {service: "auth", total: 1, error_count: 1, error_rate_bps: 10000, p50_ms: 1200, p95_ms: 1200} -> "critical"
  - {service: "auth", total: 1, error_count: 1, error_rate_bps: 400, p50_ms: 800, p95_ms: 800} -> "degraded"
  - {service: "auth", total: 1, error_count: 0, error_rate_bps: 0, p50_ms: 200, p95_ms: 300} -> "healthy"
- compare：路數 8、巢狀 0、行數 12（勝出：B）

### buildServiceCards
- 拿到：metrics: ServiceMetric[], onlyUnhealthy: boolean
- 交出：ServiceCard[]
- 要做的事：For each metric, call classifyHealth(m) to get health status; Create new object { ...m, health, error_rate_pct } where error_rate_pct is (m.error_rate_bps / 100).toFixed(2) + "%"; If onlyUnhealthy is true, filter to keep only "critical" and "degraded" items; Sort by severity ("critical" = 0, "degraded" = 1, "healthy" = 2), then descending error_rate_bps, then ascending service.
- 例子：
  - [{service: "auth", total: 1, error_count: 1, error_rate_bps: 10000, p50_ms: 1200, p95_ms: 1200}], true -> [{...}]
  - [{service: "auth", total: 1, error_count: 1, error_rate_bps: 10000, p50_ms: 1200, p95_ms: 1200}, {service: "billing", total: 1, error_count: 0, error_rate_bps: 0, p50_ms: 200, p95_ms: 300}], false -> [{service: "auth", ...}, {service: "billing", ...}]

### summarizeDashboard
- 拿到：metrics: ServiceMetric[]
- 交出：DashboardSummary
- 要做的事：Call classifyHealth(m) on each metric; Compute total_services as metrics.length; Compute total_requests as sum of m.total; Count critical_count, degraded_count, healthy_count based on health status; Determine overall_health as "critical" if critical_count > 0, else "degraded" if degraded_count > 0, else "healthy" (including empty input).
- 例子：
  - [{service: "auth", total: 1, error_count: 1, error_rate_bps: 10000, p50_ms: 1200, p95_ms: 1200}] -> {total_services: 1, total_requests: 1, critical_count: 1, degraded_count: 0, healthy_count: 0, overall_health: "critical"}
  - [] -> {total_services: 0, total_requests: 0, critical_count: 0, degraded_count: 0, healthy_count: 0, overall_health: "healthy"}

## Requirement Coverage
- 1: classifyHealth
- 2: buildServiceCards
- 3: summarizeDashboard
