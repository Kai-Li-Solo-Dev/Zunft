// End-to-end: sample vault folders -> Rust bridge -> JSON -> TypeScript graph/search/rename.
import { test, before } from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  bridgeBinary,
  loadVault,
  main,
  runBacklinks,
  runRender,
  runRename,
  runSearch,
  runSummary,
  runTag,
} from "../shell/vault.ts";
import { buildVaultGraph, findOrphansAndBroken, summarizeVault } from "../units/graph_core/graph_core.ts";
import { searchNotes } from "../units/search_core/search_core.ts";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const SEAM = join(ROOT, "sample_vault", "seam");
const FULL = join(ROOT, "sample_vault", "full");

before(() => {
  bridgeBinary(); // builds the Rust bridge if needed
});

function tmpCopy(src: string): string {
  const d = mkdtempSync(join(tmpdir(), "vault-e2e-"));
  cpSync(src, d, { recursive: true });
  return d;
}

test("seam dry-run end to end", () => {
  const notes = loadVault(SEAM);
  assert.deepEqual(notes.map((n) => n.key), ["home", "project alpha"]);
  const home = notes[0];
  assert.equal(
    home.html,
    '<h1>Home</h1>\n<p>See <a class="wikilink" data-target="project alpha">Alpha</a> #index</p>\n<pre><code>[[Ignored]] #nope\n</code></pre>',
  );
  assert.deepEqual(home.links, [{ target: "Project Alpha", normalized: "project alpha", display: "Alpha" }]);
  assert.deepEqual(home.tags, ["index"]);

  const g = buildVaultGraph(notes);
  assert.deepEqual(g.backlinks["project alpha"], ["home"]);
  assert.deepEqual(findOrphansAndBroken(g), { orphans: [], broken: [] });
  assert.deepEqual(summarizeVault(notes, g), {
    note_count: 2,
    link_count: 1,
    broken_link_count: 0,
    tag_counts: { index: 1 },
  });
  assert.deepEqual(searchNotes(notes, "alpha").map((h) => h.title), ["Project Alpha", "Home"]);

  const plan = runRename(SEAM, "Project Alpha", "Beta"); // dry run: no writes
  assert.deepEqual(plan.changed, [
    { path: "Home.md", body: "# Home\nSee [[Beta|Alpha]] #index\n```\n[[Ignored]] #nope\n```", count: 1 },
  ]);
  assert.ok(readFileSync(join(SEAM, "Home.md"), "utf8").includes("[[Project Alpha|Alpha]]"));
});

test("full vault: render, backlinks, search, tag, summary", () => {
  const html = runRender(FULL, "home")!;
  assert.ok(html.includes('<a class="wikilink" data-target="project alpha">Alpha</a>'));
  assert.ok(html.includes("<code>[[Not A Link]] #nottag</code>"));
  assert.ok(html.includes('<pre><code class="language-js">const s = "[[Code Link]] #codetag";\n</code></pre>'));

  const alphaHtml = runRender(FULL, "Projects/Project Alpha.md")!;
  assert.ok(alphaHtml.includes('<a href="https://example.com/spec?a=1&amp;b=2">spec</a>'));
  assert.ok(alphaHtml.includes("<ol>\n<li>Draft spec"));

  assert.deepEqual(runBacklinks(FULL, "Project Alpha"), [
    { key: "daily/2026-12-01", title: "2026-12-01" },
    { key: "home", title: "Home" },
  ]);

  assert.deepEqual(runSearch(FULL, "alpha").map((h) => h.title), ["Project Alpha", "2026-12-01", "Home", "Reading List"]);
  assert.deepEqual(runSearch(FULL, "alpha #work").map((h) => h.title), ["Project Alpha", "2026-12-01"]);
  assert.deepEqual(runTag(FULL, "#project").map((n) => n.title), ["Project Alpha"]);
  assert.deepEqual(runTag(FULL, "codetag"), []);

  assert.deepEqual(runSummary(FULL), {
    note_count: 5,
    link_count: 6,
    broken_link_count: 1,
    tag_counts: { daily: 1, index: 1, "project/alpha": 1, reading: 1, work: 2 },
    orphans: ["scratch"],
    broken: [{ source: "home", target: "missing note" }],
  });
});

test("rename --apply rewrites links, preserves aliases/code, renames file", () => {
  const dir = tmpCopy(FULL);
  try {
    const res = runRename(dir, "Project Alpha", "Beta", { apply: true });
    assert.deepEqual(res.changed.map((c) => [c.path, c.count]), [
      ["Daily/2026-12-01.md", 2],
      ["Home.md", 1],
    ]);
    assert.deepEqual(res.renamedFile, { from: "Projects/Project Alpha.md", to: "Projects/Beta.md" });
    assert.ok(existsSync(join(dir, "Projects", "Beta.md")));
    assert.ok(!existsSync(join(dir, "Projects", "Project Alpha.md")));
    const daily = readFileSync(join(dir, "Daily", "2026-12-01.md"), "utf8");
    assert.ok(daily.includes("[[Beta#Tasks|alpha tasks]] and [[Beta]]"));
    const home = readFileSync(join(dir, "Home.md"), "utf8");
    assert.ok(home.includes("[[Beta|Alpha]]"));
    assert.ok(home.includes('const s = "[[Code Link]] #codetag";'));

    // graph stays consistent after the rename
    const s = runSummary(dir);
    assert.equal(s.broken_link_count, 1);
    assert.deepEqual(runBacklinks(dir, "Beta").map((b) => b.key), ["daily/2026-12-01", "home"]);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("CLI main returns exit codes", () => {
  const log = console.log;
  const err = console.error;
  const out: string[] = [];
  console.log = (s: string) => out.push(s);
  console.error = () => {};
  try {
    assert.equal(main(["render", SEAM, "Project", "Alpha"]), 0);
    assert.equal(out.pop(), "<h1>Project Alpha</h1>\n<p>Details &amp; <strong>bold</strong></p>");
    assert.equal(main(["render", SEAM, "Nope"]), 1);
    assert.equal(main(["bogus", SEAM]), 2);
    assert.equal(main([]), 2);
  } finally {
    console.log = log;
    console.error = err;
  }
});
