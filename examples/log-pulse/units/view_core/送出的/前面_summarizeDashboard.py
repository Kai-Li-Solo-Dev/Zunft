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
