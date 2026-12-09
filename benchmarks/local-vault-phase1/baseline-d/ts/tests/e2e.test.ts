// End-to-end: real Rust binary -> JSON -> TypeScript core, run through the CLI entry point.
// Requires the debug binary: cargo build --manifest-path rust/Cargo.toml (e2e/run.sh does this).

import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { cpSync, readFileSync, rmSync, existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const CLI = join(ROOT, "ts/src/cli.ts");
const SAMPLE = join(ROOT, "sample-vault");
const WORK = join(ROOT, "e2e/work");

function cli(...args: string[]): string {
  return execFileSync(process.execPath, ["--experimental-strip-types", CLI, ...args], {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
    env: { ...process.env, NOTES_ENGINE_BIN: process.env.NOTES_ENGINE_BIN ?? join(ROOT, "rust/target/debug/notes-engine") },
  });
}

test("report over the sample vault matches the hand-checked numbers", () => {
  const report = JSON.parse(cli("report", SAMPLE));
  assert.equal(report.stats.noteCount, 7);
  assert.equal(report.stats.linkCount, 14);
  assert.equal(report.stats.brokenLinkCount, 1);
  assert.equal(report.stats.resolvedLinkCount, 13);
  assert.equal(report.stats.orphanCount, 1);
  assert.deepEqual(report.orphans, ["Orphan.md"]);
  assert.equal(report.broken[0].target, "Missing Page");
  assert.equal(report.broken[0].source, "Alpha.md");
  assert.deepEqual(report.stats.tagCounts.slice(0, 2), [
    { tag: "work", notes: 3 },
    { tag: "planning", notes: 2 },
  ]);
  assert.deepEqual(report.backlinks["Alpha.md"], [
    "Beta.md",
    "Projects.md",
    "daily/2026-12-01.md",
    "ideas.md",
    "index.md",
  ]);
  assert.deepEqual(report.backlinks["index.md"], ["Alpha.md"]);
});

test("render produces wiki-link display text, escaping, and code-safe output", () => {
  const index = cli("render", SAMPLE, "index");
  assert.ok(index.includes('<a class="wikilink" href="projects.html" data-target="Projects">project list</a>'));
  assert.ok(index.includes("<code>[[Alpha]]</code>"));
  assert.ok(index.includes('<pre><code class="language-md">Fenced [[Alpha]] and #not-a-tag stay literal.'));

  const projects = cli("render", SAMPLE, "Projects.md");
  assert.ok(projects.includes("<strong>bold</strong>"));
  assert.ok(projects.includes("<em>italic</em>"));
  assert.ok(projects.includes("<code>code &amp; &lt;tags&gt;</code>"));
  assert.ok(projects.includes('<a href="https://example.com/a?x=1&amp;y=2">docs</a>'));

  const alpha = cli("render", SAMPLE, "alpha");
  assert.ok(alpha.includes("a &lt; b &amp; c &gt; d"));
});

test("search ranks the title match first and filters by tag", () => {
  const hits = JSON.parse(cli("search", SAMPLE, "alpha"));
  assert.equal(hits[0].path, "Alpha.md");
  assert.equal(hits[0].titleMatches, 1);

  const tagged = JSON.parse(cli("search", SAMPLE, "", "--tag", "work"));
  assert.deepEqual(tagged.map((h: { path: string }) => h.path), ["Beta.md", "Projects.md", "index.md"]);

  const limited = JSON.parse(cli("search", SAMPLE, "note", "--limit", "2"));
  assert.equal(limited.length, 2);
});

test("rename dry-run plans without touching the vault", () => {
  const plan = JSON.parse(cli("rename", SAMPLE, "Alpha", "Alpha Prime", "--dry-run"));
  assert.equal(plan.dryRun, true);
  assert.equal(plan.plan.newPath, "Alpha Prime.md");
  assert.equal(plan.plan.affectedNotes.length, 5);
  assert.ok(existsSync(join(SAMPLE, "Alpha.md")));
});

test("rename applies to a working copy: links, aliases, anchors, code and file name", () => {
  rmSync(WORK, { recursive: true, force: true });
  cpSync(SAMPLE, WORK, { recursive: true });
  try {
    const result = JSON.parse(cli("rename", WORK, "Alpha", "Alpha Prime"));
    assert.equal(result.result.replacements, 5);
    assert.equal(result.result.renamedTo, "Alpha Prime.md");
    assert.ok(!existsSync(join(WORK, "Alpha.md")));
    assert.ok(existsSync(join(WORK, "Alpha Prime.md")));

    const index = readFileSync(join(WORK, "index.md"), "utf8");
    assert.ok(index.includes("[[Alpha Prime]] note"));
    assert.ok(index.includes("`[[Alpha]]`"), "inline code untouched");
    assert.ok(index.includes("Fenced [[Alpha]]"), "fenced code untouched");

    assert.ok(readFileSync(join(WORK, "ideas.md"), "utf8").includes("[[Alpha Prime|the first note]]"));
    assert.ok(readFileSync(join(WORK, "Beta.md"), "utf8").includes("[[Alpha Prime#details|the details]]"));
    assert.ok(readFileSync(join(WORK, "daily/2026-12-01.md"), "utf8").includes("[[Alpha Prime]]"));

    const after = JSON.parse(cli("report", WORK));
    assert.equal(after.stats.noteCount, 7);
    assert.equal(after.stats.brokenLinkCount, 1, "only Missing Page remains broken");
    assert.equal(after.backlinks["Alpha Prime.md"].length, 5);
  } finally {
    rmSync(WORK, { recursive: true, force: true });
  }
});

test("CLI reports usage and failures on stderr with a non-zero exit", () => {
  assert.throws(() => cli("bogus"), (err: Error & { status?: number }) => err.status === 1);
});
