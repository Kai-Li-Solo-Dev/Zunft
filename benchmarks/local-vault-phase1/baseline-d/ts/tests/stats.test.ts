import { test } from "node:test";
import assert from "node:assert/strict";

import { buildGraph } from "../src/core/graph.ts";
import { computeStats } from "../src/core/stats.ts";
import { note } from "./helpers.ts";

test("counts notes, links, broken links, orphans and tags", () => {
  const graph = buildGraph([
    note("a.md", { links: ["b", "nope", "a"], tags: ["work", "Work"] }),
    note("b.md", { links: ["a"], tags: ["work", "idea"] }),
    note("c.md", { tags: ["idea"] }),
  ]);
  const stats = computeStats(graph);
  assert.equal(stats.noteCount, 3);
  assert.equal(stats.linkCount, 4);
  assert.equal(stats.brokenLinkCount, 1);
  assert.equal(stats.resolvedLinkCount, 3);
  assert.equal(stats.orphanCount, 1);
  assert.deepEqual(stats.tagCounts, [
    { tag: "idea", notes: 2 },
    { tag: "work", notes: 2 },
  ]);
});

test("empty vault yields zeros", () => {
  const stats = computeStats(buildGraph([]));
  assert.deepEqual(stats, {
    noteCount: 0,
    linkCount: 0,
    resolvedLinkCount: 0,
    brokenLinkCount: 0,
    orphanCount: 0,
    tagCounts: [],
  });
});
