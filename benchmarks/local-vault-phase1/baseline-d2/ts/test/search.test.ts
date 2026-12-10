import { test } from "node:test";
import assert from "node:assert/strict";
import { filterByTag, searchNotes, tokenize } from "../src/search.ts";
import { note } from "./fixtures.ts";

function withBody(path: string, body: string, tags: string[] = []) {
  return { ...note(path, { tags }), body };
}

test("tokenize lowercases and splits on whitespace", () => {
  assert.deepEqual(tokenize("  Alpha   BETA "), ["alpha", "beta"]);
});

test("title matches rank ahead of body-only matches", () => {
  const notes = [
    withBody("body-only.md", "alpha lives here"),
    withBody("Alpha Plan.md", "unrelated text"),
    withBody("Both.md", "alpha in body too"),
  ];
  const hits = searchNotes(notes, "alpha");
  assert.deepEqual(
    hits.map((h) => h.path),
    ["Alpha Plan.md", "Both.md", "body-only.md"],
  );
  assert.equal(hits[0]?.titleMatch, true);
  assert.equal(hits[2]?.titleMatch, false);
});

test("every token must appear in title or body", () => {
  const notes = [withBody("One.md", "red fox"), withBody("Two.md", "red dog")];
  assert.deepEqual(searchNotes(notes, "RED fox").map((h) => h.path), ["One.md"]);
  assert.deepEqual(searchNotes(notes, "   "), []);
});

test("ties break on title then path, deterministically", () => {
  const notes = [withBody("z/Same.md", "key"), withBody("a/Same.md", "key"), withBody("Alpha.md", "key")];
  const hits = searchNotes(notes, "key");
  assert.deepEqual(
    hits.map((h) => h.path),
    ["Alpha.md", "a/Same.md", "z/Same.md"],
  );
});

test("filterByTag matches exact tags and nested children, with optional #", () => {
  const notes = [
    withBody("A.md", "", ["project"]),
    withBody("B.md", "", ["project/beta"]),
    withBody("C.md", "", ["projects"]),
  ];
  assert.deepEqual(filterByTag(notes, "#Project").map((n) => n.path), ["A.md", "B.md"]);
  assert.deepEqual(filterByTag(notes, "project/beta").map((n) => n.path), ["B.md"]);
  assert.deepEqual(filterByTag(notes, ""), []);
});
