// End-to-end: sample-vault/*.md -> Rust vault-core -> JSON -> TS graph/search/stats/view, via the CLI.
//
//   node --experimental-strip-types --no-warnings --test e2e/e2e.test.ts

import { before, test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, readFileSync, rmSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { loadVault, renderMarkdown } from "../ts/src/bridge.ts";
import { normalizeKey } from "../ts/src/normalize.ts";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const SAMPLE = join(ROOT, "sample-vault");
const WORK = join(ROOT, "e2e", ".work");
const VAULT = join(WORK, "vault");
const CLI = join(ROOT, "ts", "src", "cli.ts");

function cli(...args: string[]): { code: number | null; stdout: string; stderr: string } {
  const r = spawnSync(process.execPath, ["--experimental-strip-types", "--no-warnings", CLI, ...args], { encoding: "utf8" });
  return { code: r.status, stdout: r.stdout, stderr: r.stderr };
}

function cliJson(...args: string[]): unknown {
  const r = cli(...args, "--json");
  assert.equal(r.code, 0, r.stderr);
  return JSON.parse(r.stdout);
}

before(() => {
  const build = spawnSync("cargo", ["build", "--release", "--offline", "--manifest-path", join(ROOT, "rust", "Cargo.toml")], {
    encoding: "utf8",
  });
  assert.equal(build.status, 0, build.stderr);
  rmSync(WORK, { recursive: true, force: true });
  cpSync(SAMPLE, VAULT, { recursive: true });
});

test("Rust parse -> JSON contract over the sample vault", () => {
  const { notes } = loadVault(VAULT);
  assert.deepEqual(
    notes.map((n) => n.path),
    [
      "Beta.md",
      "Daily/2026-12-01.md",
      "Daily/2026-12-02.md",
      "Orphan Thoughts.md",
      "Projects/Alpha Plan.md",
      "Recipes/Pancakes.md",
      "Recipes/Syrup.md",
      "Welcome.md",
    ],
    "hidden .obsidian folder is skipped",
  );
  for (const n of notes) {
    assert.equal(n.key, normalizeKey(n.path), "Rust and TS normalisation agree");
    assert.equal(n.titleKey, normalizeKey(n.title));
  }
  const welcome = notes.find((n) => n.path === "Welcome.md")!;
  assert.deepEqual(
    welcome.links.map((l) => [l.target, l.display, l.line]),
    [
      ["Projects/Alpha Plan", "Alpha plan", 7],
      ["beta", null, 7],
      ["Daily/2026-12-01", null, 8],
      ["Missing Note", null, 10],
    ],
    "links in fenced code and inline code are ignored",
  );
  assert.deepEqual(welcome.tags, ["index", "meta"]);
  const alpha = notes.find((n) => n.title === "Alpha Plan")!;
  assert.deepEqual(alpha.links[2], { target: "Beta", key: "beta", heading: "Goals", display: "beta goals", line: 4 });
  assert.deepEqual(alpha.tags, ["project", "project/alpha"]);
});

test("render: Markdown -> HTML with resolved and broken wiki-links", () => {
  const r = cli("render", VAULT, "welcome");
  assert.equal(r.code, 0, r.stderr);
  const html = r.stdout;
  assert.ok(!html.includes("created:"), "front matter is not rendered");
  assert.match(html, /^<h1>Welcome to the Vault<\/h1>\n/);
  assert.match(html, /<p>This vault is the <strong>sample<\/strong> for the <em>notes engine<\/em>\./);
  assert.match(html, /<a class="wikilink" href="Projects\/Alpha%20Plan\.html" data-target="projects\/alpha plan">Alpha plan<\/a>/);
  assert.match(html, /<a class="wikilink" href="Beta\.html" data-target="beta">beta<\/a>/);
  assert.match(html, /<a class="wikilink broken" href="missing%20note\.html" data-target="missing note">Missing Note<\/a>/);
  assert.match(html, /<li>Links look like <code>\[\[Note Title\]\]<\/code>/);
  assert.match(html, /<a href="https:\/\/commonmark\.org\/">CommonMark<\/a> &amp; friends/);
  assert.match(html, /<pre><code class="language-markdown">\[\[Fake Link\]\] inside a fence is ignored, and so is #fake\n<\/code><\/pre>/);
  assert.match(html, /<span class="tag" data-tag="index">#index<\/span>/);

  assert.equal(renderMarkdown("x < y & `<z>`"), "<p>x &lt; y &amp; <code>&lt;z&gt;</code></p>\n");
});

test("stats", () => {
  assert.deepEqual(cliJson("stats", VAULT), {
    noteCount: 8,
    linkCount: 13,
    edgeCount: 9,
    brokenLinkCount: 2,
    orphanCount: 2,
    tagCounts: { daily: 2, project: 2, recipe: 2, index: 1, meta: 1, "mood/calm": 1, "project/alpha": 1 },
  });
});

test("backlinks, outgoing links, orphans, broken links", () => {
  assert.deepEqual(cliJson("backlinks", VAULT, "BETA"), {
    note: "Beta.md",
    backlinks: ["Daily/2026-12-01.md", "Projects/Alpha Plan.md", "Welcome.md"],
  });
  assert.deepEqual(cliJson("backlinks", VAULT, "Pancakes"), { note: "Recipes/Pancakes.md", backlinks: ["Recipes/Syrup.md"] });
  assert.deepEqual(cliJson("links", VAULT, "Welcome"), {
    note: "Welcome.md",
    links: ["Beta.md", "Daily/2026-12-01.md", "Projects/Alpha Plan.md"],
  });
  assert.deepEqual(cliJson("orphans", VAULT), ["Daily/2026-12-02.md", "Orphan Thoughts.md"]);
  assert.deepEqual(cliJson("broken", VAULT), [
    { source: "Daily/2026-12-01.md", target: "Nonexistent", key: "nonexistent", line: 3 },
    { source: "Welcome.md", target: "Missing Note", key: "missing note", line: 10 },
  ]);
  const missing = cli("backlinks", VAULT, "No Such Note");
  assert.equal(missing.code, 1);
  assert.match(missing.stderr, /no note matches/);
});

test("search: title matches first, tag filters", () => {
  const hits = cliJson("search", VAULT, "alpha") as { path: string; score: number }[];
  assert.deepEqual(hits.map((h) => h.path), ["Projects/Alpha Plan.md", "Welcome.md", "Beta.md", "Orphan Thoughts.md"]);
  assert.ok(hits[0].score >= 1000 && hits[1].score < 1000);
  const tagged = cliJson("search", VAULT, "alpha", "#project") as { path: string }[];
  assert.deepEqual(tagged.map((h) => h.path), ["Projects/Alpha Plan.md", "Beta.md"]);
  const byTag = cliJson("search", VAULT, "--tag", "daily") as { path: string }[];
  assert.deepEqual(byTag.map((h) => h.path), ["Daily/2026-12-01.md", "Daily/2026-12-02.md"]);
  assert.deepEqual(cliJson("tags", VAULT, "#mood"), ["Daily/2026-12-02.md"]);
});

test("export writes a static site", () => {
  const out = join(WORK, "site");
  const r = cli("export", VAULT, out);
  assert.equal(r.code, 0, r.stderr);
  assert.ok(existsSync(join(out, "index.html")));
  const page = readFileSync(join(out, "Projects", "Alpha Plan.html"), "utf8");
  assert.match(page, /<a class="wikilink" href="\.\.\/Beta\.html#goals" data-target="beta">beta goals<\/a>/);
  assert.match(page, /<h2>Backlinks<\/h2>\n<ul>\n<li><a href="\.\.\/Beta\.html">Beta<\/a><\/li>\n<li><a href="\.\.\/Welcome\.html">Welcome<\/a><\/li>/);
});

test("rename: dry run, then rewrite links safely and move the file", () => {
  const before = readFileSync(join(VAULT, "Projects", "Alpha Plan.md"), "utf8");
  const dry = cliJson("rename", VAULT, "beta", "Beta Release", "--dry-run") as Record<string, unknown>;
  assert.deepEqual(dry, {
    dryRun: true,
    renamed: { from: "Beta.md", to: "Beta Release.md" },
    changed: [
      { path: "Daily/2026-12-01.md", replacements: 1 },
      { path: "Projects/Alpha Plan.md", replacements: 2 },
      { path: "Welcome.md", replacements: 1 },
    ],
    totalReplacements: 4,
  });
  assert.equal(readFileSync(join(VAULT, "Projects", "Alpha Plan.md"), "utf8"), before, "dry run changes nothing");

  const r = cli("rename", VAULT, "beta", "Beta Release");
  assert.equal(r.code, 0, r.stderr);
  assert.match(r.stdout, /renamed Beta\.md -> Beta Release\.md/);
  assert.ok(!existsSync(join(VAULT, "Beta.md")));
  assert.ok(existsSync(join(VAULT, "Beta Release.md")));

  const alpha = readFileSync(join(VAULT, "Projects", "Alpha Plan.md"), "utf8");
  assert.equal(
    alpha,
    before
      .replace("Alpha depends on [[Beta]]", "Alpha depends on [[Beta Release]]")
      .replace("[[Beta#Goals|beta goals]]", "[[Beta Release#Goals|beta goals]]"),
  );
  assert.match(alpha, /\/\/ \[\[Beta\]\] in code must survive renames/);
  const welcome = readFileSync(join(VAULT, "Welcome.md"), "utf8");
  assert.match(welcome, /and the \[\[Beta Release\]\] notes/);
  assert.match(welcome, /`\[\[Note Title\]\]`/);

  assert.deepEqual(cliJson("backlinks", VAULT, "Beta Release"), {
    note: "Beta Release.md",
    backlinks: ["Daily/2026-12-01.md", "Projects/Alpha Plan.md", "Welcome.md"],
  });
  const stats = cliJson("stats", VAULT) as { linkCount: number; brokenLinkCount: number };
  assert.equal(stats.linkCount, 13);
  assert.equal(stats.brokenLinkCount, 2);
});

test("rename refuses collisions and invalid titles", () => {
  const clash = cli("rename", VAULT, "Pancakes", "Syrup");
  assert.equal(clash.code, 1);
  assert.match(clash.stderr, /already exists/);
  const bad = cli("rename", VAULT, "Pancakes", "Pan|cakes");
  assert.equal(bad.code, 1);
  assert.match(bad.stderr, /invalid new title/);
  assert.ok(existsSync(join(VAULT, "Recipes", "Pancakes.md")));
});
