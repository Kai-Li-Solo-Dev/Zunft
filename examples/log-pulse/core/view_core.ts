export interface ServiceMetric {
  service: string;
  total: number;
  error_count: number;
  error_rate_bps: number;
  p50_ms: number;
  p95_ms: number;
}

export type HealthStatus = "healthy" | "degraded" | "critical";

export interface ServiceCard extends ServiceMetric {
  health: HealthStatus;
  error_rate_pct: string;
}

export interface DashboardSummary {
  total_services: number;
  total_requests: number;
  critical_count: number;
  degraded_count: number;
  healthy_count: number;
  overall_health: HealthStatus;
}

export function classifyHealth(metric: ServiceMetric): HealthStatus {
  if (!metric || typeof metric !== "object") throw new Error("Invalid service metric");
  const { total, error_rate_bps: err, p95_ms: p95 } = metric;
  const checks = [
    Number.isFinite(total), Number.isFinite(err), Number.isFinite(p95),
    total > 0, err >= 0, err <= 10000, p95 >= 0,
  ];
  if (!checks.every(Boolean)) throw new Error("Invalid service metric");
  if (err >= 500 || p95 >= 1000) return "critical";
  if (err >= 100 || p95 >= 400) return "degraded";
  return "healthy";
}

export function buildServiceCards(metrics: ServiceMetric[], onlyUnhealthy: boolean): ServiceCard[] {
  const severity: Record<HealthStatus, number> = { critical: 0, degraded: 1, healthy: 2 };
  const cards: ServiceCard[] = metrics.map((m) => {
    const health = classifyHealth(m);
    const error_rate_pct = (m.error_rate_bps / 100).toFixed(2) + "%";
    return { ...m, health, error_rate_pct };
  });
  const filtered = onlyUnhealthy
    ? cards.filter((c) => c.health === "critical" || c.health === "degraded")
    : cards;
  filtered.sort((a, b) => {
    const sa = severity[a.health];
    const sb = severity[b.health];
    if (sa !== sb) return sa - sb;
    if (a.error_rate_bps !== b.error_rate_bps) return b.error_rate_bps - a.error_rate_bps;
    return a.service < b.service ? -1 : a.service > b.service ? 1 : 0;
  });
  return filtered;
}

export function summarizeDashboard(metrics: ServiceMetric[]): DashboardSummary {
  let total_requests = 0;
  let critical_count = 0;
  let degraded_count = 0;
  let healthy_count = 0;

  for (const m of metrics) {
    total_requests += m.total;
    const health = classifyHealth(m);
    if (health === "critical") {
      critical_count++;
    } else if (health === "degraded") {
      degraded_count++;
    } else {
      healthy_count++;
    }
  }

  const overall_health: HealthStatus =
    critical_count > 0 ? "critical" : degraded_count > 0 ? "degraded" : "healthy";

  return {
    total_services: metrics.length,
    total_requests,
    critical_count,
    degraded_count,
    healthy_count,
    overall_health,
  };
}
