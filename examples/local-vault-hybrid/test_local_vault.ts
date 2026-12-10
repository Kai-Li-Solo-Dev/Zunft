import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  buildVaultGraph,
  findOrphansAndBroken,
  summarizeVault,
  type ParsedNote,
} from "./core/graph_core.ts";
import {
  filterByTag,
  searchNotes,
  type SearchableNote,
} from "./core/search_core.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rustCliSrc = path.join(__dirname, "rust_cli.rs");
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "local-vault-hybrid-e2e-"));
const rustBin = path.join(tmpDir, "rust_cli");
const vaultDir = path.join(tmpDir, "vault");

try {
  execFileSync("rustc", ["--edition", "2021", rustCliSrc, "-o", rustBin], {
    stdio: "pipe",
  });

  fs.mkdirSync(vaultDir, { recursive: true });
  fs.writeFileSync(
    path.join(vaultDir, "Home.md"),
    [
      "# Welcome",
      "Start with [[Project Alpha|Alpha]] and [[Missing Note]].",
      "Inline code `[[Project Alpha]]` must never be rewritten.",
      "```rust",
      "// Fenced code [[Project Alpha]] #not-a-tag",
      "```",
      "#index #local-first",
    ].join("\n"),
  );
  fs.writeFileSync(
    path.join(vaultDir, "Project Alpha.md"),
    [
      "# Project Alpha",
      "A **local-first** note engine with *backlinks*.",
      "Back to [[Home]].",
      "#project #local-first",
    ].join("\n"),
  );
  fs.writeFileSync(
    path.join(vaultDir, "Scratchpad.md"),
    "# Scratchpad\nUnlinked orphan note about sync engines.\n#draft\n",
  );

  const scannedJson = execFileSync(rustBin, ["scan", vaultDir], {
    encoding: "utf8",
  });
  const scanned: Array<ParsedNote & { body: string; html: string }> =
    JSON.parse(scannedJson);
  assert.equal(scanned.length, 3);

  const home = scanned.find((n) => n.key === "home")!;
  assert.ok(home.html.includes("<h1>Welcome</h1>"));
  assert.ok(home.html.includes('data-target="project alpha"'));
  assert.deepEqual(
    home.links.map((l) => l.normalized),
    ["project alpha", "missing note"],
  );
  assert.deepEqual(home.tags, ["index", "local-first"]);

  const graph = buildVaultGraph(scanned);
  assert.deepEqual(graph.outgoing["home"], ["project alpha"]);
  assert.deepEqual(graph.backlinks["project alpha"], ["home"]);
  assert.deepEqual(graph.backlinks["home"], ["project alpha"]);
  assert.deepEqual(graph.backlinks["scratchpad"], []);

  const diag = findOrphansAndBroken(scanned, graph);
  assert.deepEqual(diag.orphans, ["scratchpad"]);
  assert.deepEqual(diag.broken, [{ source: "home", target: "missing note" }]);

  const summary = summarizeVault(scanned, graph);
  assert.equal(summary.note_count, 3);
  assert.equal(summary.link_count, 2);
  assert.equal(summary.broken_link_count, 1);
  assert.equal(summary.orphan_count, 1);
  assert.equal(summary.tag_counts["local-first"], 2);

  const searchable: SearchableNote[] = scanned.map((n) => ({
    key: n.key,
    title: n.title,
    body: n.body,
    tags: n.tags,
  }));
  const hits = searchNotes(searchable, "project alpha");
  assert.equal(hits[0].key, "project alpha");
  assert.ok(hits[0].score > hits[1].score);

  const tagged = filterByTag(searchable, "#local-first");
  assert.deepEqual(
    tagged.map((n) => n.key),
    ["home", "project alpha"],
  );

  const renamedHome = execFileSync(
    rustBin,
    ["rename", path.join(vaultDir, "Home.md"), "Project Alpha", "Project Beta"],
    { encoding: "utf8" },
  );
  assert.ok(renamedHome.includes("[[Project Beta|Alpha]]"));
  assert.ok(renamedHome.includes("`[[Project Alpha]]`"));
  assert.ok(renamedHome.includes("// Fenced code [[Project Alpha]] #not-a-tag"));

  console.log(
    "PASS local-vault-hybrid E2E (Rust md_core + link_core <-> TypeScript graph_core + search_core)",
  );
} finally {
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
