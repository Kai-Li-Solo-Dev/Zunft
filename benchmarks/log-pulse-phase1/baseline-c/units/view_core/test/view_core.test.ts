import { test } from "node:test";
import assert from "node:assert/strict";
import {
  buildServiceCards,
  classifyHealth,
  summarizeDashboard,
  type ServiceMetric,
} from "../view_core.ts";

function metric(service: string, error_rate_bps: number, p95_ms: number, total = 10): ServiceMetric {
  return { service, total, error_count: 0, error_rate_bps, p50_ms: 0, p95_ms };
}

const SEAM: ServiceMetric = {
  service: "auth", total: 1, error_count: 1, error_rate_bps: 10000, p50_ms: 1200, p95_ms: 1200,
};

test("seam dry run", () => {
  assert.equal(classifyHealth(SEAM), "critical");
  const cards = buildServiceCards([SEAM], true);
  assert.equal(cards.length, 1);
  assert.equal(cards[0].error_rate_pct, "100.00%");
  assert.equal(cards[0].health, "critical");
  assert.equal(summarizeDashboard([SEAM]).overall_health, "critical");
});

test("classifyHealth thresholds are inclusive", () => {
  assert.equal(classifyHealth(metric("a", 0, 0)), "healthy");
  assert.equal(classifyHealth(metric("a", 99, 399)), "healthy");
  assert.equal(classifyHealth(metric("a", 100, 0)), "degraded");
  assert.equal(classifyHealth(metric("a", 0, 400)), "degraded");
  assert.equal(classifyHealth(metric("a", 499, 999)), "degraded");
  assert.equal(classifyHealth(metric("a", 500, 0)), "critical");
  assert.equal(classifyHealth(metric("a", 0, 1000)), "critical");
  assert.equal(classifyHealth(metric("a", 10000, 0)), "critical");
});

test("classifyHealth rejects invalid metrics", () => {
  const bad: unknown[] = [
    metric("a", 0, 0, 0),
    metric("a", 0, 0, -1),
    metric("a", -1, 0),
    metric("a", 10001, 0),
    metric("a", 0, -1),
    metric("a", Number.NaN, 0),
    metric("a", 0, Number.POSITIVE_INFINITY),
    metric("a", 0, 0, Number.NaN),
    { ...metric("a", 0, 0), total: "10" },
    null,
    undefined,
  ];
  for (const m of bad) {
    assert.throws(() => classifyHealth(m as ServiceMetric), Error, JSON.stringify(m));
  }
});

test("buildServiceCards formats pct and sorts by severity, rate desc, service asc", () => {
  const metrics = [
    metric("zeta", 0, 10),
    metric("beta", 150, 10),
    metric("alpha", 150, 10),
    metric("gamma", 600, 10),
    metric("delta", 0, 2000),
    metric("eps", 5, 10),
  ];
  const cards = buildServiceCards(metrics, false);
  assert.deepEqual(
    cards.map((c) => [c.service, c.health, c.error_rate_pct]),
    [
      ["gamma", "critical", "6.00%"],
      ["delta", "critical", "0.00%"],
      ["alpha", "degraded", "1.50%"],
      ["beta", "degraded", "1.50%"],
      ["eps", "healthy", "0.05%"],
      ["zeta", "healthy", "0.00%"],
    ],
  );
  assert.equal(buildServiceCards([metric("x", 500, 0)], false)[0].error_rate_pct, "5.00%");
});

test("buildServiceCards onlyUnhealthy filter keeps critical and degraded", () => {
  const metrics = [metric("ok", 0, 0), metric("deg", 100, 0), metric("crit", 500, 0)];
  assert.deepEqual(buildServiceCards(metrics, true).map((c) => c.service), ["crit", "deg"]);
  assert.deepEqual(buildServiceCards([metric("ok", 0, 0)], true), []);
  assert.deepEqual(buildServiceCards([], false), []);
});

test("buildServiceCards keeps metric fields and does not mutate input", () => {
  const input = [metric("b", 0, 0), metric("a", 0, 0)];
  const snapshot = structuredClone(input);
  const cards = buildServiceCards(input, false);
  assert.deepEqual(input, snapshot);
  assert.deepEqual(cards[0], { ...snapshot[1], health: "healthy", error_rate_pct: "0.00%" });
});

test("buildServiceCards throws on any invalid metric", () => {
  assert.throws(() => buildServiceCards([metric("a", 0, 0), metric("b", -5, 0)], false), Error);
  assert.throws(() => buildServiceCards([metric("a", 0, 0), metric("b", -5, 0)], true), Error);
});

test("summarizeDashboard counts and overall health", () => {
  const s = summarizeDashboard([
    metric("a", 0, 0, 5),
    metric("b", 100, 0, 7),
    metric("c", 0, 0, 3),
  ]);
  assert.deepEqual(s, {
    total_services: 3,
    total_requests: 15,
    critical_count: 0,
    degraded_count: 1,
    healthy_count: 2,
    overall_health: "degraded",
  });
  assert.equal(summarizeDashboard([metric("a", 0, 0), metric("b", 0, 1000)]).overall_health, "critical");
  assert.equal(summarizeDashboard([metric("a", 0, 0)]).overall_health, "healthy");
});

test("summarizeDashboard empty input is healthy", () => {
  assert.deepEqual(summarizeDashboard([]), {
    total_services: 0,
    total_requests: 0,
    critical_count: 0,
    degraded_count: 0,
    healthy_count: 0,
    overall_health: "healthy",
  });
});

test("summarizeDashboard throws on invalid metric", () => {
  assert.throws(() => summarizeDashboard([metric("a", 0, 0, 0)]), Error);
});
