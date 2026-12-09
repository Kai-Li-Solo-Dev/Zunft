import { test } from "node:test";
import assert from "node:assert/strict";
import { backlinksOf, buildGraph, createResolver, outgoingOf } from "../src/graph.ts";
import { normalizeKey } from "../src/normalize.ts";
import { note } from "./fixtures.ts";

const vault = [
  note("Home.md", { links: ["alpha", "Projects/Beta", "Alpha", "Ghost", "home"] }),
  note("Projects/Alpha.md", { links: ["beta", "HOME.md"] }),
  note("Projects/Beta.md", { links: ["Nowhere"] }),
  note("Lonely.md"),
  note("Selfie.md", { links: ["Selfie"] }),
];

test("normalizeKey matches the Rust rules", () => {
  assert.equal(normalizeKey("  My   Note.MD "), "my note");
  assert.equal(normalizeKey("./Folder / Sub Note"), "folder/sub note");
  assert.equal(normalizeKey("a\\b.md"), "a/b");
});

test("resolver: path, then title, then path suffix; case-insensitive", () => {
  const notes = [note("A/Note.md"), note("B/C/Note.md"), note("Note Two.md"), note("x/Deep/Thing.md")];
  const r = createResolver(notes);
  assert.equal(r("b/c/note"), "B/C/Note.md");
  assert.equal(r("NOTE"), "A/Note.md", "shortest path wins for duplicate titles");
  assert.equal(r("note two.md"), "Note Two.md");
  assert.equal(r("deep/thing"), "x/Deep/Thing.md");
  assert.equal(r("missing"), null);
  assert.equal(r("   "), null);
});

test("outgoing links are resolved, deduplicated and sorted", () => {
  const g = buildGraph(vault);
  assert.deepEqual(g.outgoing["Home.md"], ["Home.md", "Projects/Alpha.md", "Projects/Beta.md"]);
  assert.deepEqual(g.outgoing["Projects/Alpha.md"], ["Home.md", "Projects/Beta.md"]);
  assert.deepEqual(g.outgoing["Projects/Beta.md"], []);
});

test("backlinks are deduplicated and sorted", () => {
  const g = buildGraph(vault);
  assert.deepEqual(g.backlinks["Projects/Beta.md"], ["Home.md", "Projects/Alpha.md"]);
  assert.deepEqual(g.backlinks["Projects/Alpha.md"], ["Home.md"]);
  assert.deepEqual(g.backlinks["Home.md"], ["Home.md", "Projects/Alpha.md"]);
  assert.deepEqual(backlinksOf(vault, g, "beta"), ["Home.md", "Projects/Alpha.md"]);
  assert.deepEqual(outgoingOf(vault, g, "projects/alpha"), ["Home.md", "Projects/Beta.md"]);
  assert.equal(backlinksOf(vault, g, "nope"), null);
});

test("orphans: no links in or out (self-links and broken links do not count)", () => {
  const g = buildGraph(vault);
  assert.deepEqual(g.orphans, ["Lonely.md", "Selfie.md"]);
});

test("broken links are listed per occurrence and sorted", () => {
  const g = buildGraph(vault);
  assert.deepEqual(
    g.broken.map((b) => [b.source, b.target, b.line]),
    [
      ["Home.md", "Ghost", 4],
      ["Projects/Beta.md", "Nowhere", 1],
    ],
  );
});

test("graph is independent of input order", () => {
  const a = buildGraph(vault);
  const b = buildGraph([...vault].reverse());
  assert.deepEqual(a, b);
  assert.deepEqual(a.paths, ["Home.md", "Lonely.md", "Projects/Alpha.md", "Projects/Beta.md", "Selfie.md"]);
});
