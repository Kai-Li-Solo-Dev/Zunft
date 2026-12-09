import { test } from "node:test";
import assert from "node:assert/strict";

import { search, tokenize } from "../src/core/search.ts";
import { note } from "./helpers.ts";

const notes = [
  note("Ideas.md", { body: "Write about rust someday" }),
  note("Cooking.md", { body: "Rust is a rusty pan. rust rust" }),
  note("Rust Notes.md", { body: "Ownership and borrowing. #lang", tags: ["lang"] }),
  note("Empty.md", { body: "nothing here" }),
];

test("tokenize lowercases and de-duplicates", () => {
  assert.deepEqual(tokenize("Rust, rust! ownership_2"), ["rust", "ownership_2"]);
});

test("title matches rank ahead of body matches, even with fewer body hits", () => {
  const paths = search(notes, "rust").map((h) => h.path);
  assert.deepEqual(paths, ["Rust Notes.md", "Cooking.md", "Ideas.md"]);
});

test("query is case-insensitive", () => {
  assert.deepEqual(
    search(notes, "RUST").map((h) => h.path),
    search(notes, "rust").map((h) => h.path),
  );
});

test("every token must match; a missing token excludes the note", () => {
  const hits = search(notes, "ownership rust");
  assert.deepEqual(hits.map((h) => h.path), ["Rust Notes.md"]);
  assert.equal(hits[0].titleMatches, 1);
});

test("empty query without a tag returns nothing", () => {
  assert.deepEqual(search(notes, "   "), []);
});

test("tag filter accepts #Tag in any case and keeps only tagged notes", () => {
  const hits = search(notes, "", { tag: "#LANG" });
  assert.deepEqual(hits.map((h) => h.path), ["Rust Notes.md"]);
});

test("tag filter combined with a query", () => {
  assert.deepEqual(search(notes, "rust", { tag: "lang" }).map((h) => h.path), ["Rust Notes.md"]);
  assert.deepEqual(search(notes, "rust", { tag: "missing" }), []);
});

test("limit truncates after ranking", () => {
  assert.deepEqual(search(notes, "rust", { limit: 1 }).map((h) => h.path), ["Rust Notes.md"]);
});

test("ties break deterministically by path", () => {
  const same = [note("b.md", { body: "token" }), note("a.md", { body: "token" })];
  assert.deepEqual(search(same, "token").map((h) => h.path), ["a.md", "b.md"]);
});

test("snippet is a window around the first body hit", () => {
  const body = "x".repeat(100) + " the NEEDLE is here " + "y".repeat(100);
  const [hit] = search([note("n.md", { body })], "needle");
  assert.ok(hit.snippet.includes("NEEDLE"));
  assert.ok(hit.snippet.length < body.length);
});
