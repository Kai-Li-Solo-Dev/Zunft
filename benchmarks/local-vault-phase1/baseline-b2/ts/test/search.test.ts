import { test } from "node:test";
import assert from "node:assert/strict";
import { filterByTag, parseQuery, search } from "../src/search.ts";
import { note } from "./fixtures.ts";

const notes = [
  note("Gardening.md", "Tomatoes need sun. Rust fungus on leaves.", [], ["garden"]),
  note("Rust Basics.md", "Ownership and borrowing.", [], ["rust", "lang/rust"]),
  note("Zebra.md", "rust rust rust everywhere", [], ["animals"]),
  note("Alpha.md", "rust once", [], ["lang/rust"]),
  note("Beta.md", "RUST once", [], []),
];

test("parseQuery splits terms and tags", () => {
  assert.deepEqual(parseQuery("  Rust #Lang  rust "), { terms: ["rust"], tags: ["lang"] });
});

test("title matches rank ahead of body matches; ties are deterministic", () => {
  const hits = search(notes, "rust");
  assert.deepEqual(hits.map((h) => h.path), ["Rust Basics.md", "Zebra.md", "Alpha.md", "Beta.md", "Gardening.md"]);
  assert.equal(hits[0].titleMatches, 1);
  assert.equal(hits[1].bodyMatches, 3);
});

test("search is case-insensitive and requires all terms", () => {
  assert.deepEqual(search(notes, "TOMATOES sun").map((h) => h.path), ["Gardening.md"]);
  assert.deepEqual(search(notes, "tomatoes ownership"), []);
});

test("tag filter in query or options, with nested tags", () => {
  assert.deepEqual(search(notes, "rust #lang").map((h) => h.path), ["Rust Basics.md", "Alpha.md"]);
  assert.deepEqual(search(notes, "", { tags: ["#garden"] }).map((h) => h.path), ["Gardening.md"]);
  assert.deepEqual(filterByTag(notes, "lang").map((n) => n.path), ["Alpha.md", "Rust Basics.md"]);
  assert.deepEqual(filterByTag(notes, "#RUST").map((n) => n.path), ["Rust Basics.md"]);
});

test("empty query returns nothing; limit applies", () => {
  assert.deepEqual(search(notes, "   "), []);
  assert.equal(search(notes, "rust", { limit: 2 }).length, 2);
});

test("snippet shows context around the first match", () => {
  const [hit] = search(notes, "fungus");
  assert.match(hit.snippet, /Rust fungus on leaves/);
});
