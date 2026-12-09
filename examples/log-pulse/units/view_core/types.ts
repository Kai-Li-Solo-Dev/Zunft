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
