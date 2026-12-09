// view_core: pure TypeScript health classification, service cards and dashboard summary.
// No disk or network I/O; invalid input fails closed by throwing Error.
// Runs on Node 22+ via `node --experimental-strip-types` (type annotations only, no enums/namespaces).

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
const MAX_ERROR_BPS = 10000;

const SEVERITY_RANK: Record<Health, number> = { critical: 0, degraded: 1, healthy: 2 };

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function validateMetric(metric: ServiceMetric): void {
  if (typeof metric !== "object" || metric === null) {
    throw new Error("metric must be an object");
  }
  const { total, error_rate_bps: bps, p95_ms: p95 } = metric;
  if (!isFiniteNumber(total) || total <= 0) {
    throw new Error(`invalid total for ${String(metric.service)}: ${String(total)}`);
  }
  if (!isFiniteNumber(bps) || bps < 0 || bps > MAX_ERROR_BPS) {
    throw new Error(`invalid error_rate_bps for ${String(metric.service)}: ${String(bps)}`);
  }
  if (!isFiniteNumber(p95) || p95 < 0) {
    throw new Error(`invalid p95_ms for ${String(metric.service)}: ${String(p95)}`);
  }
}

export function classifyHealth(metric: ServiceMetric): Health {
  validateMetric(metric);
  if (metric.error_rate_bps >= CRITICAL_ERROR_BPS || metric.p95_ms >= CRITICAL_P95_MS) {
    return "critical";
  }
  if (metric.error_rate_bps >= DEGRADED_ERROR_BPS || metric.p95_ms >= DEGRADED_P95_MS) {
    return "degraded";
  }
  return "healthy";
}

function compareCards(a: ServiceCard, b: ServiceCard): number {
  const bySeverity = SEVERITY_RANK[a.health] - SEVERITY_RANK[b.health];
  if (bySeverity !== 0) return bySeverity;
  const byRate = b.error_rate_bps - a.error_rate_bps;
  if (byRate !== 0) return byRate;
  // Plain code-unit comparison: deterministic, locale-independent.
  return a.service < b.service ? -1 : a.service > b.service ? 1 : 0;
}

export function buildServiceCards(metrics: ServiceMetric[], onlyUnhealthy: boolean): ServiceCard[] {
  if (!Array.isArray(metrics)) {
    throw new Error("metrics must be an array");
  }
  const cards: ServiceCard[] = metrics.map((m) => ({
    ...m,
    health: classifyHealth(m),
    error_rate_pct: (m.error_rate_bps / 100).toFixed(2) + "%",
  }));
  const kept = onlyUnhealthy ? cards.filter((c) => c.health !== "healthy") : cards;
  return kept.sort(compareCards);
}

export function summarizeDashboard(metrics: ServiceMetric[]): DashboardSummary {
  if (!Array.isArray(metrics)) {
    throw new Error("metrics must be an array");
  }
  const counts: Record<Health, number> = { critical: 0, degraded: 0, healthy: 0 };
  let totalRequests = 0;
  for (const m of metrics) {
    counts[classifyHealth(m)] += 1;
    totalRequests += m.total;
  }
  const overall: Health =
    counts.critical > 0 ? "critical" : counts.degraded > 0 ? "degraded" : "healthy";
  return {
    total_services: metrics.length,
    total_requests: totalRequests,
    critical_count: counts.critical,
    degraded_count: counts.degraded,
    healthy_count: counts.healthy,
    overall_health: overall,
  };
}
