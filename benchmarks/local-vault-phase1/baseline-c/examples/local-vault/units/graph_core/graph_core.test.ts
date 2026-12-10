import { test } from "node:test";
import assert from "node:assert/strict";
import { buildVaultGraph, findOrphansAndBroken, normalizeNoteKey, summarizeVault } from "./graph_core.ts";
import type { VaultNote } from "./graph_core.ts";

const link = (target: string, display = target) => ({
  target,
  normalized: normalizeNoteKey(target.split(/[#^]/)[0] || target),
  display,
});

const seamNotes: VaultNote[] = [
  { path: "Home.md", title: "Home", key: "home", links: [link("Project Alpha", "Alpha")], tags: ["index"] },
  { path: "Project Alpha.md", title: "Project Alpha", key: "project alpha", links: [], tags: [] },
];

test("normalizeNoteKey mirrors Rust", () => {
  assert.equal(normalizeNoteKey("  Projects\\My   Note.MD "), "projects/my note");
  assert.equal(normalizeNoteKey("./Home.md"), "home");
});

test("seam: backlinks, orphans, broken, summary", () => {
  const g = buildVaultGraph(seamNotes);
  assert.deepEqual(g.backlinks["project alpha"], ["home"]);
  assert.deepEqual(g.outgoing["home"], ["project alpha"]);
  assert.deepEqual(findOrphansAndBroken(g), { orphans: [], broken: [] });
  assert.deepEqual(summarizeVault(seamNotes, g), {
    note_count: 2,
    link_count: 1,
    broken_link_count: 0,
    tag_counts: { index: 1 },
  });
});

test("dedup, sort, resolution by path and title, broken and orphans", () => {
  const notes: VaultNote[] = [
    { path: "z.md", title: "Z", key: "z", links: [link("a"), link("A"), link("sub/b"), link("Ghost"), link("ghost")], tags: ["x", "X"] },
    { path: "a.md", title: "A", key: "a", links: [link("B")], tags: ["x"] },
    { path: "sub/B.md", title: "B", key: "sub/b", links: [], tags: ["y"] },
    { path: "lonely.md", title: "Lonely", key: "lonely", links: [], tags: [] },
    { path: "self.md", title: "Self", key: "self", links: [link("self")], tags: [] },
  ];
  const g = buildVaultGraph(notes);
  assert.deepEqual(g.nodes, ["a", "lonely", "self", "sub/b", "z"]);
  assert.deepEqual(g.outgoing["z"], ["a", "sub/b"]);
  assert.deepEqual(g.backlinks["sub/b"], ["a", "z"]);
  assert.deepEqual(g.backlinks["self"], ["self"]);
  const ob = findOrphansAndBroken(g);
  assert.deepEqual(ob.orphans, ["lonely"]);
  assert.deepEqual(ob.broken, [{ source: "z", target: "ghost" }]);
  assert.deepEqual(summarizeVault(notes, g), {
    note_count: 5,
    link_count: 5,
    broken_link_count: 1,
    tag_counts: { x: 2, y: 1 },
  });
});

test("only-broken-outgoing note is not an orphan", () => {
  const g = buildVaultGraph([{ path: "a.md", title: "A", key: "a", links: [link("Nope")], tags: [] }]);
  assert.deepEqual(findOrphansAndBroken(g), { orphans: [], broken: [{ source: "a", target: "nope" }] });
});

test("title collision resolves deterministically to smallest key", () => {
  const notes: VaultNote[] = [
    { path: "y/Dup.md", title: "Dup", key: "y/dup", links: [], tags: [] },
    { path: "x/Dup.md", title: "Dup", key: "x/dup", links: [], tags: [] },
    { path: "h.md", title: "H", key: "h", links: [link("dup")], tags: [] },
  ];
  assert.deepEqual(buildVaultGraph(notes).outgoing["h"], ["x/dup"]);
});
