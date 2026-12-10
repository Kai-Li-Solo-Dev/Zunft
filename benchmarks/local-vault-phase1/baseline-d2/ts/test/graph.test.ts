import { test } from "node:test";
import assert from "node:assert/strict";
import { backlinksFor, buildGraph, normalizeKey } from "../src/graph.ts";
import { note } from "./fixtures.ts";

test("normalizeKey matches the Rust normalization rules", () => {
  assert.equal(normalizeKey("  Folder\\Note.MD "), "folder/note");
  assert.equal(normalizeKey("/Project   Alpha/"), "project alpha");
  assert.equal(normalizeKey("Beta"), "beta");
});

test("resolves by title (case-insensitive) and by path", () => {
  const notes = [note("A.md", { links: ["b", "dir/c"] }), note("B.md"), note("dir/C.md")];
  const g = buildGraph(notes);
  assert.deepEqual(
    g.outgoing.get("A.md")?.map((e) => e.to),
    ["B.md", "dir/C.md"],
  );
  assert.deepEqual(g.broken, []);
});

test("backlinks are deduplicated, sorted and exclude self-links", () => {
  const notes = [
    note("Z.md", { links: ["Hub", "Hub", "Hub"] }),
    note("A.md", { links: ["hub", "Z"] }),
    note("Hub.md", { links: ["Hub"] }),
  ];
  const g = buildGraph(notes);
  assert.deepEqual(g.backlinks.get("Hub.md"), ["A.md", "Z.md"]);
  assert.deepEqual(g.backlinks.get("Z.md"), ["A.md"]);
  assert.equal(g.outgoing.get("Z.md")?.length, 1, "duplicate targets collapse to one edge");
});

test("broken links are reported once per source and target", () => {
  const notes = [note("A.md", { links: ["Ghost", "ghost", "Other"] }), note("Other.md")];
  const g = buildGraph(notes);
  assert.deepEqual(
    g.broken.map((b) => [b.from, b.target]),
    [["A.md", "Ghost"]],
  );
  assert.deepEqual(g.outgoing.get("A.md")?.map((e) => e.to), ["Other.md"]);
});

test("orphans have no links in or out, and no broken links", () => {
  const notes = [
    note("Solo.md"),
    note("Linker.md", { links: ["Ghost"] }),
    note("Pair.md", { links: ["Partner"] }),
    note("Partner.md"),
  ];
  const g = buildGraph(notes);
  assert.deepEqual(g.orphans, ["Solo.md"]);
});

test("title keys win over path keys and ties go to path order", () => {
  const notes = [note("b/Dup.md"), note("a/Dup.md")];
  const g = buildGraph(notes);
  const linker = note("c/Linker.md", { links: ["Dup"] });
  const g2 = buildGraph([...notes, linker]);
  assert.deepEqual(g2.outgoing.get("c/Linker.md")?.map((e) => e.to), ["a/Dup.md"]);
  assert.equal(g.notes.length, 2);
});

test("backlinksFor resolves by title or path", () => {
  const notes = [note("A.md", { links: ["Hub"] }), note("Hub.md"), note("sub/Other.md", { links: ["hub"] })];
  const g = buildGraph(notes);
  assert.deepEqual(backlinksFor(notes, g, "hub"), ["A.md", "sub/Other.md"]);
  assert.deepEqual(backlinksFor(notes, g, "nope"), []);
});
