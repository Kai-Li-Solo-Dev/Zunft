import { test } from "node:test";
import assert from "node:assert/strict";
import { filterByTag, searchNotes } from "./search_core.ts";
import type { SearchableNote } from "./search_core.ts";

const seam: SearchableNote[] = [
  { path: "Home.md", title: "Home", body: "# Home\nSee [[Project Alpha|Alpha]] #index\n```\n[[Ignored]] #nope\n```", tags: ["index"] },
  { path: "Project Alpha.md", title: "Project Alpha", body: "# Project Alpha\nDetails & **bold**", tags: [] },
];

test("seam: title match ranked before body match", () => {
  assert.deepEqual(searchNotes(seam, "alpha").map((h) => h.title), ["Project Alpha", "Home"]);
});

test("case-insensitive, multi-token AND, empty query", () => {
  assert.deepEqual(searchNotes(seam, "DETAILS bold").map((h) => h.title), ["Project Alpha"]);
  assert.deepEqual(searchNotes(seam, "alpha missingword"), []);
  assert.deepEqual(searchNotes(seam, "   "), []);
});

test("deterministic tie-break by title then path", () => {
  const notes: SearchableNote[] = [
    { path: "b/x.md", title: "X", body: "foo", tags: [] },
    { path: "a/x.md", title: "X", body: "foo", tags: [] },
    { path: "w.md", title: "W", body: "foo", tags: [] },
    { path: "v.md", title: "V", body: "foo foo", tags: [] },
  ];
  assert.deepEqual(searchNotes(notes, "foo").map((h) => h.path), ["v.md", "w.md", "a/x.md", "b/x.md"]);
});

test("#tag tokens in query filter results", () => {
  assert.deepEqual(searchNotes(seam, "home #index").map((h) => h.title), ["Home"]);
  assert.deepEqual(searchNotes(seam, "alpha #index").map((h) => h.title), ["Home"]);
  assert.deepEqual(searchNotes(seam, "#index").map((h) => h.title), ["Home"]);
});

test("filterByTag: hash optional, case-insensitive, nested, sorted", () => {
  const notes: SearchableNote[] = [
    { path: "b.md", title: "B", body: "", tags: ["project/alpha"] },
    { path: "a.md", title: "A", body: "", tags: ["project"] },
    { path: "c.md", title: "C", body: "", tags: ["projects"] },
  ];
  assert.deepEqual(filterByTag(notes, "#Project").map((n) => n.title), ["A", "B"]);
  assert.deepEqual(filterByTag(notes, "project/alpha").map((n) => n.title), ["B"]);
  assert.deepEqual(filterByTag(notes, "#"), []);
});
