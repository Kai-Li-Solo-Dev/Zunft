import { test, describe } from "node:test";
import assert from "node:assert/strict";
import { buildServiceCards, classifyHealth, summarizeDashboard } from "./view_core.ts";
import type { ServiceMetric } from "./view_core.ts";

function metric(service: string, error_rate_bps: number, p95_ms: number, total = 10): ServiceMetric {
  return { service, total, error_count: 0, error_rate_bps, p50_ms: 0, p95_ms };
}

describe("classifyHealth", () => {
  test("healthy below all thresholds", () => {
    assert.equal(classifyHealth(metric("a", 0, 0)), "healthy");
    assert.equal(classifyHealth(metric("a", 99, 399)), "healthy");
  });

  test("degraded thresholds are inclusive", () => {
    assert.equal(classifyHealth(metric("a", 100, 0)), "degraded");
    assert.equal(classifyHealth(metric("a", 0, 400)), "degraded");
    assert.equal(classifyHealth(metric("a", 499, 999)), "degraded");
  });

  test("critical thresholds are inclusive and win over degraded", () => {
    assert.equal(classifyHealth(metric("a", 500, 0)), "critical");
    assert.equal(classifyHealth(metric("a", 0, 1000)), "critical");
    assert.equal(classifyHealth(metric("a", 10000, 5000)), "critical");
    assert.equal(classifyHealth(metric("a", 150, 1000)), "critical");
  });

  test("rejects invalid metrics", () => {
    const bad: unknown[] = [
      metric("a", 0, 0, 0),
      metric("a", 0, 0, -1),
      metric("a", 0, 0, NaN),
      metric("a", 0, 0, Infinity),
      metric("a", -1, 0),
      metric("a", 10001, 0),
      metric("a", NaN, 0),
      metric("a", 0, -1),
      metric("a", 0, Infinity),
      { ...metric("a", 0, 0), total: "10" },
      { ...metric("a", 0, 0), p95_ms: undefined },
      null,
      undefined,
      42,
    ];
    for (const m of bad) {
      assert.throws(() => classifyHealth(m as ServiceMetric), Error, `accepted ${JSON.stringify(m)}`);
    }
  });
});

describe("buildServiceCards", () => {
  const metrics = [
    metric("zeta", 0, 10),
    metric("beta", 600, 10),
    metric("alpha", 150, 10),
    metric("gamma", 600, 10),
    metric("delta", 0, 1500),
    metric("eps", 100, 10),
    metric("aaa", 0, 5),
  ];

  test("annotates health and pct and sorts by severity, -bps, service", () => {
    const cards = buildServiceCards(metrics, false);
    assert.deepEqual(
      cards.map((c) => [c.service, c.health, c.error_rate_pct]),
      [
        ["beta", "critical", "6.00%"],
        ["gamma", "critical", "6.00%"],
        ["delta", "critical", "0.00%"],
        ["alpha", "degraded", "1.50%"],
        ["eps", "degraded", "1.00%"],
        ["aaa", "healthy", "0.00%"],
        ["zeta", "healthy", "0.00%"],
      ],
    );
    // Original fields are preserved.
    assert.equal(cards[0].total, 10);
    assert.equal(cards[0].p95_ms, 10);
  });

  test("onlyUnhealthy keeps critical and degraded", () => {
    const cards = buildServiceCards(metrics, true);
    assert.deepEqual(
      cards.map((c) => c.service),
      ["beta", "gamma", "delta", "alpha", "eps"],
    );
  });

  test("pct formatting", () => {
    const pct = (bps: number) => buildServiceCards([metric("a", bps, 0)], false)[0].error_rate_pct;
    assert.equal(pct(500), "5.00%");
    assert.equal(pct(10000), "100.00%");
    assert.equal(pct(1), "0.01%");
    assert.equal(pct(3333), "33.33%");
  });

  test("does not mutate input", () => {
    const input = [metric("b", 0, 0), metric("a", 600, 0)];
    const snapshot = structuredClone(input);
    buildServiceCards(input, true);
    assert.deepEqual(input, snapshot);
  });

  test("empty input", () => {
    assert.deepEqual(buildServiceCards([], false), []);
    assert.deepEqual(buildServiceCards([], true), []);
  });

  test("throws on invalid input", () => {
    assert.throws(() => buildServiceCards([metric("a", 0, 0, 0)], false));
    assert.throws(() => buildServiceCards(null as unknown as ServiceMetric[], false));
    assert.throws(() => buildServiceCards([], "yes" as unknown as boolean));
  });
});

describe("summarizeDashboard", () => {
  test("empty input is healthy", () => {
    assert.deepEqual(summarizeDashboard([]), {
      total_services: 0,
      total_requests: 0,
      critical_count: 0,
      degraded_count: 0,
      healthy_count: 0,
      overall_health: "healthy",
    });
  });

  test("counts and overall critical", () => {
    const s = summarizeDashboard([
      metric("a", 0, 0, 5),
      metric("b", 200, 0, 7),
      metric("c", 900, 0, 3),
    ]);
    assert.deepEqual(s, {
      total_services: 3,
      total_requests: 15,
      critical_count: 1,
      degraded_count: 1,
      healthy_count: 1,
      overall_health: "critical",
    });
  });

  test("overall degraded and healthy", () => {
    assert.equal(summarizeDashboard([metric("a", 0, 0), metric("b", 0, 400)]).overall_health, "degraded");
    assert.equal(summarizeDashboard([metric("a", 0, 0), metric("b", 99, 399)]).overall_health, "healthy");
  });

  test("throws on invalid metric", () => {
    assert.throws(() => summarizeDashboard([metric("a", 0, 0), metric("b", -5, 0)]));
    assert.throws(() => summarizeDashboard({} as unknown as ServiceMetric[]));
  });
});
