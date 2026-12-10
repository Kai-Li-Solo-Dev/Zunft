import { test } from "node:test";
import assert from "node:assert/strict";
import { buildIndex, createResolver, findNote } from "../src/graph.ts";
import { normalizeTitle } from "../src/normalize.ts";
import { link, note } from "./fixtures.ts";

const notes = [
  note("b.md", "", [link("A"), link("a", "alias"), link("Ghost", null, 3)]),
  note("A.md", "", [link("dir/C")]),
  note("dir/C.md", "", [link("b"), link("A")]),
  note("lonely.md", ""),
  note("other/C.md", ""),
];

test("normalizeTitle mirrors the Rust engine", () => {
  assert.equal(normalizeTitle("  My   Note.MD "), "my note");
  assert.equal(normalizeTitle("Folder\\Sub / Note"), "folder/sub/note");
});

test("resolver prefers exact path, then title with smallest path", () => {
  const r = createResolver(notes);
  assert.equal(r("dir/c"), "dir/C.md");
  assert.equal(r("other/C.md"), "other/C.md");
  assert.equal(r("c"), "dir/C.md");
  assert.equal(r("A"), "A.md");
  assert.equal(r("nope"), null);
});

test("outgoing and backlinks are deduplicated and sorted", () => {
  const idx = buildIndex(notes);
  assert.deepEqual(idx.outgoing["b.md"], ["A.md"]);
  assert.deepEqual(idx.outgoing["dir/C.md"], ["A.md", "b.md"]);
  assert.deepEqual(idx.backlinks["A.md"], ["b.md", "dir/C.md"]);
  assert.deepEqual(idx.backlinks["dir/C.md"], ["A.md"]);
  assert.deepEqual(Object.keys(idx.outgoing), ["A.md", "b.md", "dir/C.md", "lonely.md", "other/C.md"]);
});

test("orphans and broken links", () => {
  const idx = buildIndex(notes);
  assert.deepEqual(idx.orphans, ["lonely.md", "other/C.md"]);
  assert.deepEqual(idx.broken, [{ source: "b.md", target: "Ghost", line: 3 }]);
});

test("index is independent of input order", () => {
  assert.deepEqual(buildIndex([...notes].reverse()), buildIndex(notes));
});

test("findNote by title or path", () => {
  assert.equal(findNote(notes, "LONELY")?.path, "lonely.md");
  assert.equal(findNote(notes, "other/c.md")?.path, "other/C.md");
  assert.equal(findNote(notes, "missing"), null);
});
