import { test } from "node:test";
import assert from "node:assert/strict";

import { buildGraph, backlinksOf, createResolver } from "../src/core/graph.ts";
import { note } from "./helpers.ts";

const notes = [
  note("a.md", { links: ["B", "B", "a", "missing"] }),
  note("b.md", { links: ["A"] }),
  note("sub/c.md", { links: ["sub/c", "b"] }),
  note("d.md"),
];

test("resolves by path first, then title, case-insensitively", () => {
  const resolve = createResolver(notes);
  assert.equal(resolve("B"), "b.md");
  assert.equal(resolve("SUB/C"), "sub/c.md");
  assert.equal(resolve("sub/c.md"), "sub/c.md");
  assert.equal(resolve("c"), "sub/c.md", "title match");
  assert.equal(resolve("missing"), null);
});

test("path beats title when both could match", () => {
  const resolve = createResolver([note("x/alpha.md"), note("alpha.md")]);
  assert.equal(resolve("alpha"), "alpha.md");
});

test("backlinks are deduplicated, sorted and exclude self-links", () => {
  const graph = buildGraph(notes);
  assert.deepEqual([...backlinksOf(graph, "b.md")], ["a.md", "sub/c.md"]);
  assert.deepEqual([...backlinksOf(graph, "a.md")], ["b.md"]);
  assert.deepEqual([...backlinksOf(graph, "sub/c.md")], []);
});

test("outgoing keeps every link in document order, including broken ones", () => {
  const graph = buildGraph(notes);
  const out = graph.outgoing.get("a.md") ?? [];
  assert.deepEqual(out.map((l) => l.target), ["b.md", "b.md", "a.md", null]);
  assert.equal(out[3].rawTarget, "missing");
});

test("broken links are reported with source and line", () => {
  const graph = buildGraph(notes);
  assert.deepEqual(graph.broken, [{ source: "a.md", target: "missing", line: 4 }]);
});

test("orphans have no incoming links and no links to other notes", () => {
  const graph = buildGraph(notes);
  assert.deepEqual([...graph.orphans], ["d.md"]);
});

test("input order does not change the graph", () => {
  const forward = buildGraph(notes);
  const reversed = buildGraph([...notes].reverse());
  assert.deepEqual(forward.notes.map((n) => n.path), reversed.notes.map((n) => n.path));
  assert.deepEqual(forward.broken, reversed.broken);
  assert.deepEqual([...forward.backlinks], [...reversed.backlinks]);
});
