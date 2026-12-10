import { test } from "node:test";
import assert from "node:assert/strict";
import { buildIndex, createResolver } from "../src/graph.ts";
import { vaultStats } from "../src/stats.ts";
import { noteHref, renderPage, resolveHtmlLinks } from "../src/view.ts";
import { planRename } from "../src/rename.ts";
import { link, note } from "./fixtures.ts";

const notes = [
  note("a.md", "", [link("B"), link("B"), link("missing")], ["x", "y"]),
  note("sub/B.md", "", [link("a")], ["x"]),
  note("c.md", "", [], ["y", "z"]),
];

test("vaultStats counts notes, links, broken links and tags", () => {
  assert.deepEqual(vaultStats(notes), {
    noteCount: 3,
    linkCount: 4,
    resolvedLinkCount: 3,
    brokenLinkCount: 1,
    edgeCount: 2,
    orphanCount: 1,
    tagCounts: [
      { tag: "x", count: 2 },
      { tag: "y", count: 2 },
      { tag: "z", count: 1 },
    ],
  });
});

test("resolveHtmlLinks points at pages and marks broken links", () => {
  const html =
    '<p><a class="wikilink" data-target="b" href="#/b#Sec">B</a> ' +
    '<a class="wikilink" data-target="missing" href="#/missing">m</a> ' +
    '&lt;a class="wikilink" data-target="b" href="#/b"&gt;</p>';
  const out = resolveHtmlLinks(html, createResolver(notes));
  assert.equal(
    out,
    '<p><a class="wikilink" data-target="b" href="sub/B.html#Sec">B</a> ' +
      '<a class="wikilink broken" data-target="missing" href="#/missing">m</a> ' +
      '&lt;a class="wikilink" data-target="b" href="#/b"&gt;</p>',
  );
  assert.equal(noteHref("dir/My Note.md"), "dir/My%20Note.html");
});

test("renderPage includes escaped backlinks", () => {
  const page = renderPage({ ...notes[1], html: "<p>x</p>\n" }, buildIndex(notes), createResolver(notes), { "a.md": "A <1>" });
  assert.match(page, /<h2>Backlinks<\/h2>\n<ul>\n<li><a href="a.html">A &lt;1&gt;<\/a><\/li>/);
  assert.match(page, /<title>B<\/title>/);
});

test("planRename writes changed bodies then moves the note", () => {
  const plan = planRename(notes, { old: "b", new: "Bee", changes: [{ path: "a.md", body: "[[Bee]]", replacements: 2 }] });
  assert.deepEqual(plan.ops, [
    { kind: "write", path: "a.md", content: "[[Bee]]" },
    { kind: "move", from: "sub/B.md", to: "sub/Bee.md" },
  ]);
  assert.equal(plan.replacements, 2);
  assert.equal(plan.renamedFrom, "sub/B.md");
});

test("planRename refuses to clobber an existing note", () => {
  assert.throws(() => planRename(notes, { old: "a", new: "C", changes: [] }), /already exists/);
});

test("planRename without a matching note only rewrites links", () => {
  const plan = planRename(notes, { old: "ghost", new: "Spirit", changes: [] });
  assert.deepEqual(plan, { ops: [], renamedFrom: null, renamedTo: null, replacements: 0 });
});
