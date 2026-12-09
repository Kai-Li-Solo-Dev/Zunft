// view_core: pure presentation logic over ServiceMetric records.
// Standard library only, no I/O. Runs under `node --experimental-strip-types`
// (so: type annotations only, no enums/namespaces/parameter properties).

export interface ServiceMetric {
  service: string;
  total: number;
  error_count: number;
  error_rate_bps: number;
  p50_ms: number;
  p95_ms: number;
}

export type Health = "healthy" | "degraded" | "critical";

export type ServiceCard = ServiceMetric & { health: Health; error_rate_pct: string };

export interface DashboardSummary {
  total_services: number;
  total_requests: number;
  critical_count: number;
  degraded_count: number;
  healthy_count: number;
  overall_health: Health;
}

// Thresholds (inclusive lower bounds).
const CRITICAL_ERROR_BPS = 500;
const CRITICAL_P95_MS = 1000;
const DEGRADED_ERROR_BPS = 100;
const DEGRADED_P95_MS = 400;
const MAX_BPS = 10000;

const SEVERITY_RANK: Record<Health, number> = { critical: 0, degraded: 1, healthy: 2 };

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function assertMetricArray(metrics: unknown): asserts metrics is ServiceMetric[] {
  if (!Array.isArray(metrics)) {
    throw new Error("metrics must be an array");
  }
}

export function classifyHealth(metric: ServiceMetric): "healthy" | "degraded" | "critical" {
  if (metric === null || typeof metric !== "object") {
    throw new Error("metric must be an object");
  }
  const { total, error_rate_bps, p95_ms } = metric;
  if (!isFiniteNumber(total) || !(total > 0)) {
    throw new Error(`invalid total ${String(total)}: must be a finite number > 0`);
  }
  if (!isFiniteNumber(error_rate_bps) || error_rate_bps < 0 || error_rate_bps > MAX_BPS) {
    throw new Error(`invalid error_rate_bps ${String(error_rate_bps)}: must be in 0..=${MAX_BPS}`);
  }
  if (!isFiniteNumber(p95_ms) || p95_ms < 0) {
    throw new Error(`invalid p95_ms ${String(p95_ms)}: must be a finite number >= 0`);
  }

  if (error_rate_bps >= CRITICAL_ERROR_BPS || p95_ms >= CRITICAL_P95_MS) return "critical";
  if (error_rate_bps >= DEGRADED_ERROR_BPS || p95_ms >= DEGRADED_P95_MS) return "degraded";
  return "healthy";
}

/** Plain code-unit comparison (locale-independent; matches Python's str ordering for BMP text). */
function compareStrings(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

export function buildServiceCards(
  metrics: ServiceMetric[],
  onlyUnhealthy: boolean,
): Array<ServiceMetric & { health: "healthy" | "degraded" | "critical"; error_rate_pct: string }> {
  assertMetricArray(metrics);
  if (typeof onlyUnhealthy !== "boolean") {
    throw new Error("onlyUnhealthy must be a boolean");
  }

  const cards: ServiceCard[] = metrics.map((m) => ({
    ...m,
    health: classifyHealth(m),
    error_rate_pct: (m.error_rate_bps / 100).toFixed(2) + "%",
  }));

  const selected = onlyUnhealthy ? cards.filter((c) => c.health !== "healthy") : cards;

  return selected.sort(
    (a, b) =>
      SEVERITY_RANK[a.health] - SEVERITY_RANK[b.health] ||
      b.error_rate_bps - a.error_rate_bps ||
      compareStrings(a.service, b.service),
  );
}

export function summarizeDashboard(metrics: ServiceMetric[]): {
  total_services: number;
  total_requests: number;
  critical_count: number;
  degraded_count: number;
  healthy_count: number;
  overall_health: "healthy" | "degraded" | "critical";
} {
  assertMetricArray(metrics);

  const counts: Record<Health, number> = { critical: 0, degraded: 0, healthy: 0 };
  let totalRequests = 0;
  for (const m of metrics) {
    counts[classifyHealth(m)] += 1;
    totalRequests += m.total;
  }

  const overall: Health =
    counts.critical > 0 ? "critical" : counts.degraded > 0 ? "degraded" : "healthy";

  const summary: DashboardSummary = {
    total_services: metrics.length,
    total_requests: totalRequests,
    critical_count: counts.critical,
    degraded_count: counts.degraded,
    healthy_count: counts.healthy,
    overall_health: overall,
  };
  return summary;
}
