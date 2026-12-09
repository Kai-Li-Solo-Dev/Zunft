import { test } from "node:test";
import assert from "node:assert/strict";
import {
  aggregate,
  formatPercent,
  formatReport,
  parseTsv,
  shareBasisPoints,
  type FileStat,
} from "./aggregate.ts";

const f = (language: string, code: number, comments = 0, blanks = 0, path = `${language}.x`): FileStat => ({
  path,
  language,
  lines: code + comments + blanks,
  code,
  comments,
  blanks,
});

test("parseTsv parses records, skips blanks, keeps tabs in path", () => {
  const stats = parseTsv("Rust\t10\t7\t2\t1\tsrc/main.rs\r\n\nGo\t3\t3\t0\t0\ta\tb.go\n");
  assert.deepEqual(stats, [
    { language: "Rust", path: "src/main.rs", lines: 10, code: 7, comments: 2, blanks: 1 },
    { language: "Go", path: "a\tb.go", lines: 3, code: 3, comments: 0, blanks: 0 },
  ]);
});

test("parseTsv rejects malformed input", () => {
  assert.throws(() => parseTsv("Rust\t1\t2\n"), /expected 6/);
  assert.throws(() => parseTsv("Rust\t1\tx\t0\t0\tp\n"), /invalid count/);
});

test("aggregate sums per language and totals", () => {
  const s = aggregate([f("Rust", 10, 2, 1), f("Go", 5, 1, 0), f("Rust", 4, 0, 3)]);
  assert.equal(s.languages.length, 2);
  assert.deepEqual(s.languages[0], {
    language: "Rust", files: 2, lines: 20, code: 14, comments: 2, blanks: 4, codeShareBp: 7368,
  });
  assert.deepEqual(s.total, { files: 3, lines: 26, code: 19, comments: 3, blanks: 4 });
  assert.equal(s.languages[1].codeShareBp, 2632);
});

test("sort by code desc, tie-break by language name", () => {
  const s = aggregate([f("Python", 5), f("C", 5), f("Go", 9), f("Ada", 0)]);
  assert.deepEqual(s.languages.map((l) => l.language), ["Go", "C", "Python", "Ada"]);
});

test("shareBasisPoints always sums to 10000 via largest remainder", () => {
  assert.deepEqual(shareBasisPoints([1, 1, 1]), [3334, 3333, 3333]);
  assert.deepEqual(shareBasisPoints([2, 1]), [6667, 3333]);
  assert.deepEqual(shareBasisPoints([0, 0]), [0, 0]);
  assert.deepEqual(shareBasisPoints([]), []);
  for (const vals of [[7, 13, 29, 51], [1, 2, 3, 4, 5, 6, 7], [999999, 1]]) {
    assert.equal(shareBasisPoints(vals).reduce((a, b) => a + b, 0), 10000);
  }
});

test("formatPercent", () => {
  assert.equal(formatPercent(0), "0.00%");
  assert.equal(formatPercent(5), "0.05%");
  assert.equal(formatPercent(1234), "12.34%");
  assert.equal(formatPercent(10000), "100.00%");
  assert.throws(() => formatPercent(1.5), RangeError);
});

test("formatReport renders an aligned table", () => {
  const report = formatReport(aggregate([f("Rust", 30, 5, 2), f("Go", 10, 1, 1)]));
  const expected = [
    "-------------------------------------------------------------",
    "Language  Files  Lines  Code  Comments  Blanks   Code %",
    "-------------------------------------------------------------",
    "Rust          1     37    30         5       2   75.00%",
    "Go            1     12    10         1       1   25.00%",
    "-------------------------------------------------------------",
    "Total         2     49    40         6       3  100.00%",
    "-------------------------------------------------------------",
    "",
  ].join("\n");
  // rule length is derived from the header, so compare without hard-coding it
  const rule = report.split("\n")[0];
  assert.equal(report, expected.replaceAll(/^-+$/gm, rule));
  assert.equal(rule.length, report.split("\n")[1].length);
});

test("formatReport handles empty input", () => {
  const report = formatReport(aggregate([]));
  assert.match(report, /no recognised source files/);
  assert.match(report, /Total\s+0\s+0\s+0\s+0\s+0\s+0\.00%/);
});
