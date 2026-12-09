import { test } from "node:test";
import assert from "node:assert/strict";
import { filterByTag, hasTag, parseQuery, search } from "../src/search.ts";
import { note } from "./fixtures.ts";

const notes = [
  note("Rust Notes.md", { body: "Ownership and borrowing.", tags: ["lang", "lang/rust"] }),
  note("Cooking.md", { body: "Rust-colored pans. Rust rust RUST.", tags: ["home"] }),
  note("Ideas.md", { body: "Maybe learn rust someday.", tags: ["lang"] }),
  note("Also Ideas.md", { body: "maybe learn RUST someday.", tags: ["lang"] }),
  note("rust.md", { body: "exact title", tags: [] }),
  note("TypeScript.md", { body: "Types for JS. Not Rust.", tags: ["lang/ts"] }),
];

test("parseQuery splits terms, phrases and tags", () => {
  assert.deepEqual(parseQuery('Rust  "Learn Rust" #Lang #lang x'), { terms: ["rust", "learn rust", "x"], tags: ["lang"] });
  assert.deepEqual(parseQuery("#"), { terms: ["#"], tags: [] });
});

test("title matches rank ahead of body matches; exact title first", () => {
  const hits = search(notes, "rust");
  assert.deepEqual(
    hits.map((h) => h.path),
    ["rust.md", "Rust Notes.md", "Cooking.md", "Also Ideas.md", "Ideas.md", "TypeScript.md"],
  );
  assert.ok(hits[1].score >= 1000 && hits[2].score < 1000);
  assert.deepEqual(hits[1].titleMatches, ["rust"]);
  assert.equal(hits[2].bodyMatches, 4);
});

test("body-only ties break by title then path, deterministically", () => {
  const hits = search(notes, "someday");
  assert.deepEqual(hits.map((h) => h.title), ["Also Ideas", "Ideas"]);
  assert.equal(hits[0].score, hits[1].score);
});

test("all terms must match (AND) across title and body; case-insensitive", () => {
  assert.deepEqual(search(notes, "RUST borrowing").map((h) => h.path), ["Rust Notes.md"]);
  assert.deepEqual(search(notes, "rust nonexistentword"), []);
  assert.deepEqual(search(notes, '"learn rust"').map((h) => h.path), ["Also Ideas.md", "Ideas.md"]);
});

test("tag filters (query and option) including nested tags", () => {
  assert.deepEqual(search(notes, "rust #lang").map((h) => h.path), ["Rust Notes.md", "Also Ideas.md", "Ideas.md", "TypeScript.md"]);
  assert.deepEqual(search(notes, "", { tags: ["#lang/rust"] }).map((h) => h.path), ["Rust Notes.md"]);
  assert.deepEqual(search(notes, "#LANG").map((h) => h.score), [0, 0, 0, 0]);
  assert.equal(hasTag(notes[0], "lan"), false, "prefix of a tag name is not a match");
  assert.deepEqual(filterByTag(notes, "lang").map((n) => n.path), ["Also Ideas.md", "Ideas.md", "Rust Notes.md", "TypeScript.md"]);
});

test("limit, empty query and snippets", () => {
  assert.equal(search(notes, "rust", { limit: 2 }).length, 2);
  assert.deepEqual(search(notes, "   "), []);
  const long = note("Long.md", { body: "x".repeat(100) + " needle " + "y".repeat(100) });
  const [hit] = search([long], "needle");
  assert.match(hit.snippet, /^…x+ needle y+…$/);
  assert.ok(hit.snippet.length < 100);
});
