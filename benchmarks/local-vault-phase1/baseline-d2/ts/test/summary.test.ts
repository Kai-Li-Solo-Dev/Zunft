import { test } from "node:test";
import assert from "node:assert/strict";
import { buildGraph } from "../src/graph.ts";
import { summarizeVault } from "../src/summary.ts";
import { note } from "./fixtures.ts";

test("summary counts notes, links, broken links, orphans and tags", () => {
  const notes = [
    note("Index.md", { links: ["Hub", "Ghost"], tags: ["home", "index"] }),
    note("Hub.md", { links: ["Index"], tags: ["project", "home"] }),
    note("Lonely.md", { tags: ["project"] }),
  ];
  const summary = summarizeVault(notes, buildGraph(notes));
  assert.equal(summary.noteCount, 3);
  assert.equal(summary.linkCount, 2);
  assert.equal(summary.brokenLinkCount, 1);
  assert.equal(summary.orphanCount, 1);
  assert.deepEqual(summary.tagCounts, [
    { tag: "home", count: 2 },
    { tag: "project", count: 2 },
    { tag: "index", count: 1 },
  ]);
});
