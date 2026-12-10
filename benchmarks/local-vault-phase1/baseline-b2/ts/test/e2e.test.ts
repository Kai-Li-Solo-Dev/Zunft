// End-to-end: sample-vault/*.md -> Rust engine -> JSON -> TS graph/search/view/rename.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { main } from "../src/cli.ts";
import { ensureEngineBuilt, parseVault, renderMarkdown } from "../src/engine.ts";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
let bin = "";
let vault = "";

before(() => {
  bin = ensureEngineBuilt();
  // Scratch copy lives inside the project (dot-dir, removed afterwards).
  vault = mkdtempSync(join(ROOT, ".tmp-e2e-"));
  cpSync(join(ROOT, "sample-vault"), vault, { recursive: true });
});
after(() => rmSync(vault, { recursive: true, force: true }));

const ok = (argv: string[]) => {
  const r = main(argv, bin);
  assert.equal(r.code, 0, r.stderr);
  return r.stdout;
};

test("parse: notes, links and tags come through JSON; code is ignored", () => {
  const { notes } = parseVault(vault, bin);
  assert.deepEqual(notes.map((n) => n.path), ["Home.md", "Ideas.md", "Orphan.md", "Rust Notes.md", "journal/2026-12-10.md", "projects/Project Alpha.md"]);
  const home = notes[0];
  assert.deepEqual(home.links.map((l) => l.target), ["Project Alpha", "ideas", "Missing Note"]);
  assert.equal(home.links[1].display, "my ideas");
  assert.deepEqual(home.tags, ["index"]);
  assert.deepEqual(notes[3].tags, ["learning", "rust"]);
});

test("render: escaped HTML with resolved and broken wiki-links", () => {
  const html = ok(["render", vault, "home"]);
  assert.match(html, /<a class="wikilink" data-target="project alpha" href="projects\/Project%20Alpha.html">Project Alpha<\/a>/);
  assert.match(html, /<a class="wikilink" data-target="ideas" href="Ideas.html">my ideas<\/a>/);
  assert.match(html, /<a class="wikilink broken" data-target="missing note"/);
  assert.match(html, /<pre><code class="language-markdown">This is a code sample: \[\[Fake Link\]\] and #faketag/);
  assert.match(html, /<code>\[\[Also Fake\]\]<\/code>/);
  const page = ok(["render", vault, "Project Alpha", "--page"]);
  assert.match(page, /<li><a href="Home.html">Home<\/a><\/li>\n<li><a href="Rust%20Notes.html">Rust Notes<\/a><\/li>/);
  assert.equal(renderMarkdown("a < b", bin), "<p>a &lt; b</p>\n");
});

test("backlinks and graph", () => {
  const bl = JSON.parse(ok(["backlinks", vault, "Project Alpha", "--json"]));
  assert.deepEqual(bl, {
    path: "projects/Project Alpha.md",
    backlinks: ["Home.md", "Rust Notes.md"],
    outgoing: ["Home.md", "Rust Notes.md"],
    broken: [],
  });
  const graph = JSON.parse(ok(["graph", vault]));
  assert.deepEqual(graph.orphans, ["Orphan.md", "journal/2026-12-10.md"]);
  assert.deepEqual(graph.broken, [
    { source: "Home.md", target: "Missing Note", line: 4 },
    { source: "Ideas.md", target: "Nowhere", line: 4 },
  ]);
  assert.match(ok(["backlinks", vault, "home"]), /Broken \(1\):\n {2}x {2}\[\[Missing Note\]\] \(line 4\)/);
});

test("search: ranking and tag filter", () => {
  const hits = JSON.parse(ok(["search", vault, "rust", "--json"]));
  assert.deepEqual(hits.map((h: { path: string }) => h.path), ["Rust Notes.md", "projects/Project Alpha.md", "Ideas.md"]);
  const alpha = JSON.parse(ok(["search", vault, "alpha", "--json"]));
  assert.equal(alpha[0].path, "projects/Project Alpha.md");
  const tagged = JSON.parse(ok(["search", vault, "#rust", "--tag", "learning", "--json"]));
  assert.deepEqual(tagged.map((h: { path: string }) => h.path), ["Rust Notes.md"]);
  assert.equal(ok(["search", vault, "nonexistentword"]), "No matches.\n");
});

test("stats", () => {
  const s = JSON.parse(ok(["stats", vault, "--json"]));
  assert.equal(s.noteCount, 6);
  assert.equal(s.linkCount, 8);
  assert.equal(s.brokenLinkCount, 2);
  assert.equal(s.orphanCount, 2);
  assert.deepEqual(s.tagCounts[0], { tag: "rust", count: 3 });
  assert.ok(!s.tagCounts.some((t: { tag: string }) => t.tag === "faketag" || t.tag === "notatag"));
});

test("rename: dry run changes nothing, --write rewrites links and moves the file", () => {
  const before = readFileSync(join(vault, "Rust Notes.md"), "utf8");
  assert.match(ok(["rename", vault, "Project Alpha", "Project Beta"]), /Dry run: 3 reference\(s\) in 2 note\(s\)/);
  assert.equal(readFileSync(join(vault, "Rust Notes.md"), "utf8"), before);

  const plan = JSON.parse(ok(["rename", vault, "project alpha", "Project Beta", "--write", "--json"]));
  assert.equal(plan.applied, true);
  assert.equal(plan.renamedTo, "projects/Project Beta.md");
  assert.ok(!existsSync(join(vault, "projects/Project Alpha.md")));
  assert.ok(existsSync(join(vault, "projects/Project Beta.md")));
  const rust = readFileSync(join(vault, "Rust Notes.md"), "utf8");
  assert.equal(rust, before.replace("[[project alpha]]", "[[Project Beta]]").replace("[[PROJECT ALPHA|Alpha]]", "[[Project Beta|Alpha]]"));
  const home = readFileSync(join(vault, "Home.md"), "utf8");
  assert.match(home, /\[\[Project Beta\]\]/);
  assert.match(home, /\[\[Fake Link\]\]/); // code block untouched

  const bl = JSON.parse(ok(["backlinks", vault, "Project Beta", "--json"]));
  assert.deepEqual(bl.backlinks, ["Home.md", "Rust Notes.md"]);
  assert.equal(JSON.parse(ok(["stats", vault, "--json"])).brokenLinkCount, 2);
});

test("errors are reported, not thrown", () => {
  assert.equal(main(["render", vault, "no such note"], bin).code, 1);
  assert.equal(main(["rename", vault, "Home", "Bad|Name"], bin).code, 1);
  assert.equal(main([], bin).code, 2);
});
