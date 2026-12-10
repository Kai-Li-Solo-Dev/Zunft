import { before, test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { applyRename, loadVault, planRename, renderNote } from "../src/driver.ts";
import { runCommand } from "../src/driver.ts";
import { renderMarkdown } from "../src/engine.ts";
import { summarizeVault } from "../src/summary.ts";

const ROOT = fileURLToPath(new URL("../../", import.meta.url));
const RUST_DIR = join(ROOT, "rust");
const VAULT = join(ROOT, "sample-vault");

before(() => {
  execFileSync("cargo", ["build", "--quiet"], { cwd: RUST_DIR, stdio: "inherit" });
});

test("loads the sample vault through Rust and builds the graph", () => {
  const vault = loadVault(VAULT);
  assert.deepEqual(vault.graph.notes, [
    "Index.md",
    "Meeting Notes.md",
    "Orphan Idea.md",
    "Project Alpha.md",
    "projects/Beta.md",
  ]);
  assert.deepEqual(vault.graph.orphans, ["Orphan Idea.md"]);
  assert.deepEqual(
    vault.graph.broken.map((b) => [b.from, b.target]),
    [["Index.md", "Missing Note"]],
  );
  assert.deepEqual(vault.graph.backlinks.get("Project Alpha.md"), [
    "Index.md",
    "Meeting Notes.md",
    "projects/Beta.md",
  ]);
  assert.deepEqual(vault.graph.backlinks.get("projects/Beta.md"), ["Index.md", "Meeting Notes.md"]);
});

test("summary over the sample vault", () => {
  const vault = loadVault(VAULT);
  const s = summarizeVault(vault.notes, vault.graph);
  assert.equal(s.noteCount, 5);
  assert.equal(s.linkCount, 8);
  assert.equal(s.brokenLinkCount, 1);
  assert.equal(s.orphanCount, 1);
  assert.deepEqual(s.tagCounts.slice(0, 2), [
    { tag: "project", count: 2 },
    { tag: "alpha/status", count: 1 },
  ]);
  const project = s.tagCounts.find((t) => t.tag === "project");
  assert.equal(project?.count, 2);
  assert.equal(s.tagCounts.some((t) => t.tag === "not-a-tag" || t.tag === "code-tag"), false);
});

test("search over the sample vault ranks title matches first", () => {
  const hits = runCommand(["search", VAULT, "alpha"]) as { path: string }[];
  assert.deepEqual(
    hits.map((h) => h.path),
    ["Project Alpha.md", "projects/Beta.md", "Index.md", "Meeting Notes.md"],
  );
});

test("tag filter and backlinks through the CLI dispatcher", () => {
  assert.deepEqual(runCommand(["tag", VAULT, "#project"]), ["Meeting Notes.md", "Project Alpha.md", "projects/Beta.md"]);
  assert.deepEqual(runCommand(["backlinks", VAULT, "Beta"]), ["Index.md", "Meeting Notes.md"]);
});

test("render returns escaped HTML with wiki-links and ignores fenced code links", () => {
  const vault = loadVault(VAULT);
  const html = renderNote(vault, "Project Alpha.md");
  assert.match(html, /<a class="wikilink" data-target="index">index<\/a>/);
  assert.match(html, /<pre><code class="language-rust">\/\/ \[\[Ignored In Fence\]\] #not-a-tag\n<\/code><\/pre>/);
  assert.equal(renderMarkdown("<b>x</b> & `[[y]]`"), "<p>&lt;b&gt;x&lt;/b&gt; &amp; <code>[[y]]</code></p>\n");
});

test("rename plans a dry run and --write rewrites only matching references", () => {
  const dir = mkdtempSync(join(tmpdir(), "notes-e2e-"));
  cpSync(VAULT, dir, { recursive: true });

  const dry = runCommand(["rename", dir, "Project Alpha", "Alpha Plan"]) as {
    changes: { path: string; replaced: number }[];
    written: string[];
  };
  assert.deepEqual(dry.changes, [
    { path: "Index.md", replaced: 1 },
    { path: "Meeting Notes.md", replaced: 1 },
    { path: "projects/Beta.md", replaced: 1 },
  ]);
  assert.deepEqual(dry.written, []);
  assert.match(readFileSync(join(dir, "Index.md"), "utf8"), /\[\[Project Alpha\]\]/);

  const vault = loadVault(dir);
  const changes = planRename(vault, "Project Alpha", "Alpha Plan");
  applyRename(vault, changes);
  const index = readFileSync(join(dir, "Index.md"), "utf8");
  const meeting = readFileSync(join(dir, "Meeting Notes.md"), "utf8");
  const alpha = readFileSync(join(dir, "Project Alpha.md"), "utf8");
  assert.match(index, /\[\[Alpha Plan\]\]/);
  assert.match(meeting, /\[\[Alpha Plan\|alpha\]\]/);
  assert.match(alpha, /\[\[Ignored In Fence\]\]/, "fenced code is untouched");
  assert.match(alpha, /`\[\[Not A Link\]\] #code-tag`/, "inline code is untouched");

  // The file itself is not moved, so the three rewritten links now point at nothing.
  const after = loadVault(dir);
  assert.deepEqual(
    after.graph.broken.map((b) => [b.from, b.target]),
    [
      ["Index.md", "Alpha Plan"],
      ["Index.md", "Missing Note"],
      ["Meeting Notes.md", "Alpha Plan"],
      ["projects/Beta.md", "Alpha Plan"],
    ],
  );
});

test("unknown commands and missing arguments fail with a usage message", () => {
  assert.throws(() => runCommand(["nope", VAULT]), /unknown command/);
  assert.throws(() => runCommand(["rename", VAULT, "Only one"]), /usage/);
});
