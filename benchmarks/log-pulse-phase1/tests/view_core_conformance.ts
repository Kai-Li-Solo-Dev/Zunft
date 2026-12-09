// Neutral conformance tests for TypeScript `view_core`, written only from the log-pulse brief.
// Run: VIEW_CORE=/abs/path/view_core.ts node --experimental-strip-types view_core_conformance.ts
// Tests whose name starts with "policy:" depend on an ambiguous reading of the brief and are reported separately.
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";

const V: any = await import(pathToFileURL(process.env.VIEW_CORE as string).href);

type M = { service: string; total: number; error_count: number; error_rate_bps: number; p50_ms: number; p95_ms: number };
const m = (service: string, error_rate_bps = 0, p95_ms = 0, total = 10): M =>
  ({ service, total, error_count: Math.round((error_rate_bps * total) / 10000), error_rate_bps, p50_ms: 0, p95_ms });

const results: { name: string; ok: boolean; err?: string }[] = [];
function test(name: string, fn: () => void) {
  try { fn(); results.push({ name, ok: true }); }
  catch (e: any) { results.push({ name, ok: false, err: String(e?.message ?? e).split("\n")[0] }); }
}

// ---- classifyHealth ----
const cases: [number, number, string][] = [
  [0, 0, "healthy"], [99, 399, "healthy"], [100, 0, "degraded"], [0, 400, "degraded"], [499, 999, "degraded"],
  [500, 0, "critical"], [0, 1000, "critical"], [10000, 0, "critical"], [100, 1000, "critical"],
];
for (const [bps, p95, want] of cases) test(`classifyHealth bps=${bps} p95=${p95} -> ${want}`, () => assert.equal(V.classifyHealth(m("a", bps, p95)), want));
const bad: [string, Partial<M>][] = [
  ["total 0", { total: 0 }], ["total -1", { total: -1 }], ["bps -1", { error_rate_bps: -1 }], ["bps 10001", { error_rate_bps: 10001 }],
  ["p95 -1", { p95_ms: -1 }], ["bps NaN", { error_rate_bps: NaN }], ["p95 Infinity", { p95_ms: Infinity }], ["total NaN", { total: NaN }],
];
for (const [label, patch] of bad) test(`classifyHealth throws on ${label}`, () => assert.throws(() => V.classifyHealth({ ...m("a"), ...patch })));

// ---- buildServiceCards ----
const sample = (): M[] => [
  m("zeta", 50, 100), m("alpha", 600, 100), m("beta", 150, 100), m("gamma", 0, 1200), m("delta", 150, 500), m("eps", 0, 0),
];
test("buildServiceCards sorts by severity, then bps desc, then service asc", () => {
  const out = V.buildServiceCards(sample(), false);
  assert.deepEqual(out.map((c: any) => c.service), ["alpha", "gamma", "beta", "delta", "zeta", "eps"]);
  assert.deepEqual(out.map((c: any) => c.health), ["critical", "critical", "degraded", "degraded", "healthy", "healthy"]);
});
test("buildServiceCards onlyUnhealthy keeps critical + degraded", () => {
  const out = V.buildServiceCards(sample(), true);
  assert.deepEqual(out.map((c: any) => c.service), ["alpha", "gamma", "beta", "delta"]);
});
test("buildServiceCards error_rate_pct formatting", () => {
  const out = V.buildServiceCards([m("a", 500), m("b", 1), m("c", 10000), m("d", 0), m("e", 1234)], false);
  const byName = Object.fromEntries(out.map((c: any) => [c.service, c.error_rate_pct]));
  assert.deepEqual(byName, { a: "5.00%", b: "0.01%", c: "100.00%", d: "0.00%", e: "12.34%" });
});
test("buildServiceCards keeps all ServiceMetric fields", () => {
  const [c] = V.buildServiceCards([{ service: "a", total: 7, error_count: 1, error_rate_bps: 1429, p50_ms: 3, p95_ms: 9 }], false);
  assert.deepEqual({ ...c }, { service: "a", total: 7, error_count: 1, error_rate_bps: 1429, p50_ms: 3, p95_ms: 9, health: "critical", error_rate_pct: "14.29%" });
});
test("buildServiceCards empty input", () => assert.deepEqual(V.buildServiceCards([], true), []));
test("buildServiceCards propagates invalid metric error", () => assert.throws(() => V.buildServiceCards([m("a"), { ...m("b"), total: 0 }], false)));
test("policy: buildServiceCards does not mutate input", () => {
  const input = sample(); const before = JSON.stringify(input);
  V.buildServiceCards(input, true);
  assert.equal(JSON.stringify(input), before);
});

// ---- summarizeDashboard ----
test("summarizeDashboard empty is healthy zeros", () => assert.deepEqual(V.summarizeDashboard([]), {
  total_services: 0, total_requests: 0, critical_count: 0, degraded_count: 0, healthy_count: 0, overall_health: "healthy",
}));
test("summarizeDashboard counts and totals", () => {
  const ms = sample(); ms[0].total = 3; ms[1].total = 4;
  assert.deepEqual(V.summarizeDashboard(ms), {
    total_services: 6, total_requests: 3 + 4 + 10 * 4, critical_count: 2, degraded_count: 2, healthy_count: 2, overall_health: "critical",
  });
});
test("summarizeDashboard degraded overall", () => assert.equal(V.summarizeDashboard([m("a", 0), m("b", 100)]).overall_health, "degraded"));
test("summarizeDashboard healthy overall", () => assert.equal(V.summarizeDashboard([m("a", 0), m("b", 99, 399)]).overall_health, "healthy"));
test("summarizeDashboard propagates invalid metric error", () => assert.throws(() => V.summarizeDashboard([{ ...m("a"), p95_ms: -1 }])));

// ---- report ----
const hard = results.filter(r => !r.name.startsWith("policy:"));
const pol = results.filter(r => r.name.startsWith("policy:"));
for (const r of results.filter(r => !r.ok)) console.log(`FAILED ${r.name} :: ${r.err}`);
console.log(`hard: ${hard.filter(r => r.ok).length}/${hard.length} passed; policy: ${pol.filter(r => r.ok).length}/${pol.length} passed`);
process.exit(hard.every(r => r.ok) ? 0 : 1);
