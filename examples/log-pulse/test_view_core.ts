import assert from "node:assert/strict";
import fs from "node:fs";
import {
  classifyHealth,
  buildServiceCards,
  summarizeDashboard,
  type ServiceMetric,
} from "./core/view_core.ts";

if (process.argv.includes("--stdin")) {
  const raw = fs.readFileSync(0, "utf8");
  const metrics = JSON.parse(raw) as ServiceMetric[];
  const cards = buildServiceCards(metrics, false);
  const summary = summarizeDashboard(metrics);
  process.stdout.write(JSON.stringify({ cards, summary }) + "\n");
  process.exit(0);
}

const sample: ServiceMetric[] = [
  { service: "search", total: 100, error_count: 0, error_rate_bps: 0, p50_ms: 40, p95_ms: 120 },
  { service: "auth", total: 100, error_count: 6, error_rate_bps: 600, p50_ms: 80, p95_ms: 1200 },
  { service: "billing", total: 100, error_count: 2, error_rate_bps: 200, p50_ms: 90, p95_ms: 350 },
];

assert.equal(classifyHealth(sample[0]), "healthy");
assert.equal(classifyHealth(sample[1]), "critical");
assert.equal(classifyHealth(sample[2]), "degraded");
assert.throws(() => classifyHealth({ ...sample[0], total: 0 }));

const cards = buildServiceCards(sample, true);
assert.deepEqual(
  cards.map((c) => [c.service, c.health, c.error_rate_pct]),
  [
    ["auth", "critical", "6.00%"],
    ["billing", "degraded", "2.00%"],
  ],
);

const summary = summarizeDashboard(sample);
assert.deepEqual(summary, {
  total_services: 3,
  total_requests: 300,
  critical_count: 1,
  degraded_count: 1,
  healthy_count: 1,
  overall_health: "critical",
});

assert.equal(summarizeDashboard([]).overall_health, "healthy");
console.log("PASS view_core.ts");
