import { test } from "node:test";
import assert from "node:assert/strict";
import {
  aggregateByLanguage,
  computeTotals,
  formatPercent,
  formatReport,
  parseFileStats,
  shareBps,
} from "./report_core.ts";
import type { FileStat } from "./report_core.ts";

const f = (language: string, code: number, comments = 0, blanks = 0): FileStat => ({
  language,
  code,
  comments,
  blanks,
  lines: code + comments + blanks,
});

test("shareBps and formatPercent", () => {
  assert.equal(shareBps(1, 1), 10000);
  assert.equal(shareBps(0, 0), 0);
  assert.equal(shareBps(1, 3), 3333);
  assert.equal(shareBps(2, 3), 6667); // rounds half up
  assert.equal(shareBps(1, 8), 1250);
  assert.equal(formatPercent(10000), "100.00%");
  assert.equal(formatPercent(3333), "33.33%");
  assert.equal(formatPercent(5), "0.05%");
  assert.equal(formatPercent(0), "0.00%");
});

test("aggregateByLanguage groups, sums and computes shares", () => {
  const out = aggregateByLanguage([f("Go", 10, 2, 1), f("Rust", 30, 5, 5), f("Go", 20, 0, 3)]);
  assert.deepEqual(out, [
    { language: "Go", files: 2, code: 30, comments: 2, blanks: 4, lines: 36, code_share_bps: 5000 },
    { language: "Rust", files: 1, code: 30, comments: 5, blanks: 5, lines: 40, code_share_bps: 5000 },
  ]);
});

test("aggregateByLanguage sorts by code desc, then name asc", () => {
  const out = aggregateByLanguage([f("b", 5), f("a", 5), f("C", 5), f("z", 50), f("m", 0)]);
  assert.deepEqual(
    out.map((s) => s.language),
    ["z", "C", "a", "b", "m"], // code-unit order: uppercase before lowercase
  );
});

test("aggregateByLanguage handles empty input and zero code", () => {
  assert.deepEqual(aggregateByLanguage([]), []);
  const out = aggregateByLanguage([f("Python", 0, 3, 1)]);
  assert.equal(out[0].code_share_bps, 0);
});

test("aggregateByLanguage does not mutate input", () => {
  const input = [f("Rust", 1)];
  const copy = structuredClone(input);
  aggregateByLanguage(input);
  assert.deepEqual(input, copy);
});

test("computeTotals sums summaries", () => {
  const t = computeTotals(aggregateByLanguage([f("Go", 10, 2, 1), f("Rust", 30, 5, 5), f("Go", 20)]));
  assert.deepEqual(t, { files: 3, code: 60, comments: 7, blanks: 6, lines: 73 });
  assert.deepEqual(computeTotals([]), { files: 0, code: 0, comments: 0, blanks: 0, lines: 0 });
});

test("formatReport renders an aligned table", () => {
  const s = aggregateByLanguage([f("Rust", 2, 1, 0), f("Go", 1, 0, 1)]);
  const report = formatReport(s, computeTotals(s));
  const expected = [
    "-------------------------------------------------------",
    "Language  Files  Lines  Code  Comments  Blanks   Code %",
    "-------------------------------------------------------",
    "Rust          1      3     2         1       0   66.67%",
    "Go            1      2     1         0       1   33.33%",
    "-------------------------------------------------------",
    "Total         2      5     3         1       1  100.00%",
    "-------------------------------------------------------",
    "",
  ].join("\n");
  assert.equal(report, expected);
});

test("formatReport handles no files", () => {
  const report = formatReport([]);
  assert.match(report, /\(no files\)/);
  assert.match(report, /Total\s+0\s+0\s+0\s+0\s+0\s+0\.00%/);
});

test("parseFileStats validates input", () => {
  const parsed = parseFileStats('[{"path":"a.rs","language":"Rust","blanks":0,"comments":1,"code":1,"lines":2}]');
  assert.deepEqual(parsed, [{ path: "a.rs", language: "Rust", blanks: 0, comments: 1, code: 1, lines: 2 }]);
  assert.throws(() => parseFileStats("{}"), /array/);
  assert.throws(() => parseFileStats('[{"language":"x","blanks":-1,"comments":0,"code":0,"lines":0}]'), /blanks/);
  assert.throws(() => parseFileStats('[{"blanks":0}]'), /language/);
});

test("seam dry-run", () => {
  const files: FileStat[] = [{ path: "src/main.rs", language: "Rust", blanks: 1, comments: 1, code: 1, lines: 3 }];
  const s = aggregateByLanguage(files);
  assert.deepEqual(s, [{ language: "Rust", files: 1, code: 1, comments: 1, blanks: 1, lines: 3, code_share_bps: 10000 }]);
  assert.equal(computeTotals(s).code, 1);
  assert.match(formatReport(s), /^Rust\s+1\s+3\s+1\s+1\s+1\s+100\.00%$/m);
});
