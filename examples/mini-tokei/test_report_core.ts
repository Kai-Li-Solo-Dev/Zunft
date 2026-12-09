import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import {
  aggregateByLanguage,
  computeTotals,
  formatReport,
  type FileCount,
} from "./core/report_core.ts";

// 1. Unit tests for report_core.ts
const unitFiles: FileCount[] = [
  { language: "Rust", blanks: 1, comments: 2, code: 3, lines: 6 },
  { language: "Go", blanks: 0, comments: 1, code: 2, lines: 3 },
];
const unitSummaries = aggregateByLanguage(unitFiles);
assert.equal(unitSummaries[0].language, "Rust");
assert.equal(unitSummaries[0].code_share_bps, 6000);
assert.equal(unitSummaries[1].code_share_bps, 4000);
const unitTotals = computeTotals(unitSummaries);
assert.deepEqual(unitTotals, { files: 2, blanks: 1, comments: 3, code: 5, lines: 9, languages: 2 });
assert.equal(
  formatReport(unitSummaries, unitTotals),
  "Language | Files | Code | Comments | Blanks | Share\n" +
    "Rust | 1 | 3 | 2 | 1 | 60.00%\n" +
    "Go | 1 | 2 | 1 | 0 | 40.00%\n" +
    "Total | 2 | 5 | 3 | 1 | 100.00%",
);
assert.throws(() => aggregateByLanguage([{ language: "Rust", blanks: 1, comments: 1, code: 1, lines: 99 }]));

// 2. Full 3-language E2E pipeline: Go ignore_core -> Rust count_core -> TypeScript report_core
const rootDir = path.dirname(new URL(import.meta.url).pathname);
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "mini-tokei-e2e-"));
try {
  fs.mkdirSync(path.join(tmpDir, "src"), { recursive: true });
  fs.mkdirSync(path.join(tmpDir, "build"), { recursive: true });
  fs.writeFileSync(
    path.join(tmpDir, "src", "main.rs"),
    'let u = "https://x"; // ok\n/* /* nested */ */\nfn main() {}\n',
  );
  fs.writeFileSync(path.join(tmpDir, "src", "app.py"), '# header\nx = "a # b"\ny = 2\n');
  fs.writeFileSync(path.join(tmpDir, "build", "keep.rs"), "fn ignored() {}\n");
  fs.writeFileSync(path.join(tmpDir, "drop.tmp"), "ignored\n");

  const goOut = execFileSync("go", ["run", "."], {
    cwd: path.join(rootDir, "core"),
    input: JSON.stringify({
      rules: ["build/", "!build/keep.rs", "*.tmp"],
      paths: ["src/main.rs", "src/app.py", "build/keep.rs", "drop.tmp"],
    }),
    encoding: "utf8",
  });
  const keptPaths = JSON.parse(goOut) as string[];
  assert.deepEqual(keptPaths, ["src/main.rs", "src/app.py"]);

  const rustBin = path.join(tmpDir, "count_cli");
  execFileSync("rustc", ["--edition", "2021", path.join(rootDir, "rust_cli.rs"), "-o", rustBin]);
  const rustOut = execFileSync(
    rustBin,
    keptPaths.map((p) => path.join(tmpDir, p)),
    { encoding: "utf8" },
  );
  const fileCounts = JSON.parse(rustOut) as FileCount[];
  const summaries = aggregateByLanguage(fileCounts);
  const totals = computeTotals(summaries);
  const report = formatReport(summaries, totals);

  assert.equal(totals.files, 2);
  assert.equal(totals.code, 4);
  assert.equal(totals.comments, 2);
  assert.equal(totals.languages, 2);
  assert.ok(report.includes("Python | 1 | 2 | 1 | 0 | 50.00%"));
  assert.ok(report.includes("Rust | 1 | 2 | 1 | 0 | 50.00%"));
  assert.ok(report.includes("Total | 2 | 4 | 2 | 0 | 100.00%"));
  console.log("PASS mini-tokei 3-language E2E\n" + report);
} finally {
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
