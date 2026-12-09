import { test } from "node:test";
import assert from "node:assert/strict";
import { computeStats, computeTagCounts } from "../src/stats.ts";
import { buildGraph, createResolver } from "../src/graph.ts";
import { ContractError, parseRenameJson, parseVaultJson } from "../src/contract.ts";
import { linkWikiLinks, relativeHref, renderNotePage } from "../src/view.ts";
import { note } from "./fixtures.ts";

const notes = [
  note("A.md", { links: ["B", "B", "Missing", "Missing"], tags: ["x", "y"] }),
  note("Sub/B.md", { links: ["A"], tags: ["x"] }),
  note("C.md", { tags: ["z"] }),
];

test("computeStats counts notes, links, broken links, orphans and tags", () => {
  assert.deepEqual(computeStats(notes), {
    noteCount: 3,
    linkCount: 5,
    edgeCount: 2,
    brokenLinkCount: 2,
    orphanCount: 1,
    tagCounts: { x: 2, y: 1, z: 1 },
  });
  assert.deepEqual(computeStats([]), { noteCount: 0, linkCount: 0, edgeCount: 0, brokenLinkCount: 0, orphanCount: 0, tagCounts: {} });
});

test("tag counts are ordered by count desc then name", () => {
  const counts = computeTagCounts([note("1.md", { tags: ["b", "a"] }), note("2.md", { tags: ["b"] })]);
  assert.deepEqual(Object.entries(counts), [["b", 2], ["a", 1]]);
});

test("parseVaultJson validates the Rust contract", () => {
  const ok = JSON.stringify({
    version: 1,
    notes: [{ path: "A.md", title: "A", key: "a", titleKey: "a", body: "", html: "", links: [{ target: "B", key: "b", heading: null, display: "x", line: 1 }], tags: ["t"] }],
  });
  assert.equal(parseVaultJson(ok).notes[0].links[0].display, "x");
  assert.throws(() => parseVaultJson('{"version":2,"notes":[]}'), ContractError);
  assert.throws(() => parseVaultJson('{"version":1,"notes":[{"path":1}]}'), /\$\.notes\[0\]\.path/);
  const r = parseRenameJson('{"dryRun":true,"renamed":null,"changed":[{"path":"A.md","replacements":2}],"totalReplacements":2}');
  assert.deepEqual(r, { dryRun: true, renamed: null, changed: [{ path: "A.md", replacements: 2 }], totalReplacements: 2 });
});

test("view: wiki-link hrefs are resolved relative to the page; broken ones are marked", () => {
  assert.equal(relativeHref("Sub/B.md", "A.md"), "../A.html");
  assert.equal(relativeHref("A.md", "Sub/My Note.md"), "Sub/My%20Note.html");
  const html =
    '<p><a class="wikilink" href="b.html#goals" data-target="b">B</a> ' +
    '<a class="wikilink" href="missing.html" data-target="missing">M</a></p>\n';
  const out = linkWikiLinks(html, "A.md", createResolver(notes));
  assert.equal(
    out,
    '<p><a class="wikilink" href="Sub/B.html#goals" data-target="b">B</a> ' +
      '<a class="wikilink broken" href="missing.html" data-target="missing">M</a></p>\n',
  );
});

test("view: note page escapes the title and lists backlinks", () => {
  const n = { ...note("Sub/B.md"), title: "B <&>", html: "<p>hi</p>\n" };
  const page = renderNotePage(n, buildGraph(notes), createResolver(notes), new Map([["A.md", "A"]]));
  assert.match(page, /<title>B &lt;&amp;&gt;<\/title>/);
  assert.match(page, /<li><a href="\.\.\/A\.html">A<\/a><\/li>/);
  assert.match(page, /<a href="\.\.\/index\.html">Index<\/a>/);
});
