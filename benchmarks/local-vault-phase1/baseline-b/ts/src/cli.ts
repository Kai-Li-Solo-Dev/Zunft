// End-to-end driver: local folder of .md files -> Rust (vault-core) -> JSON -> TS.
//
//   node --experimental-strip-types src/cli.ts <command> <vault> [args] [--json]

import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { loadVault, renameNote } from "./bridge.ts";
import { buildGraph, createResolver } from "./graph.ts";
import { filterByTag, search } from "./search.ts";
import { computeStats } from "./stats.ts";
import type { NoteRecord, VaultData, VaultGraph } from "./types.ts";
import { linkWikiLinks, noteHtmlPath, renderIndexPage, renderNotePage } from "./view.ts";

export const USAGE = `usage: cli.ts <command> <vault-dir> [args] [--json]

commands:
  stats     <vault>                         note/link/broken/orphan counts and tag counts
  backlinks <vault> <note>                  notes linking to <note> (title or path)
  links     <vault> <note>                  resolved outgoing links of <note>
  orphans   <vault>                         notes without links in or out
  broken    <vault>                         unresolved wiki-links
  graph     <vault>                         full link graph (JSON)
  search    <vault> <query...> [--tag t]... [--limit n]
                                            query terms, "phrases" and #tags
  tags      <vault> [tag]                   tag counts, or notes carrying [tag]
  render    <vault> <note> [--page] [--out file]
                                            HTML of one note (fragment, or full page)
  export    <vault> <out-dir>               static HTML site (one page per note + index)
  rename    <vault> <old> <new> [--dry-run] rename a note and rewrite [[links]]`;

interface Args {
  positional: string[];
  json: boolean;
  dryRun: boolean;
  page: boolean;
  tags: string[];
  limit?: number;
  out?: string;
}

export function parseArgs(argv: string[]): Args {
  const a: Args = { positional: [], json: false, dryRun: false, page: false, tags: [] };
  for (let i = 0; i < argv.length; i++) {
    const t = argv[i];
    if (t === "--json") a.json = true;
    else if (t === "--dry-run") a.dryRun = true;
    else if (t === "--page") a.page = true;
    else if (t === "--tag") a.tags.push(argv[++i] ?? "");
    else if (t === "--limit") a.limit = Number(argv[++i]);
    else if (t === "--out") a.out = argv[++i];
    else a.positional.push(t);
  }
  return a;
}

class UsageError extends Error {}

interface Loaded {
  vault: VaultData;
  graph: VaultGraph;
  byPath: Map<string, NoteRecord>;
  resolve: (ref: string) => string | null;
}

function load(dir: string): Loaded {
  const vault = loadVault(dir);
  return {
    vault,
    graph: buildGraph(vault.notes),
    byPath: new Map(vault.notes.map((n) => [n.path, n])),
    resolve: createResolver(vault.notes),
  };
}

function need(args: Args, n: number): void {
  if (args.positional.length < n) throw new UsageError(USAGE);
}

function findNote(l: Loaded, ref: string): NoteRecord {
  const path = l.resolve(ref);
  if (path === null) throw new Error(`no note matches '${ref}'`);
  return l.byPath.get(path)!;
}

function list(paths: string[], l: Loaded): string {
  return paths.map((p) => `${l.byPath.get(p)?.title ?? p}\t${p}`).join("\n");
}

/** Run a CLI command; returns the text to print. Throws on error. */
export function run(argv: string[]): string {
  const args = parseArgs(argv);
  need(args, 2);
  const [cmd, dir, ...rest] = args.positional;
  const out = (value: unknown, text: () => string): string => (args.json ? JSON.stringify(value, null, 2) : text());

  switch (cmd) {
    case "stats": {
      const l = load(dir);
      const s = computeStats(l.vault.notes, l.graph);
      return out(s, () =>
        [
          `notes: ${s.noteCount}`,
          `links: ${s.linkCount}`,
          `edges: ${s.edgeCount}`,
          `broken links: ${s.brokenLinkCount}`,
          `orphans: ${s.orphanCount}`,
          `tags: ${Object.entries(s.tagCounts).map(([t, c]) => `#${t}(${c})`).join(" ")}`,
        ].join("\n"),
      );
    }
    case "backlinks":
    case "links": {
      need(args, 3);
      const l = load(dir);
      const note = findNote(l, rest.join(" "));
      const paths = cmd === "backlinks" ? l.graph.backlinks[note.path] : l.graph.outgoing[note.path];
      return out({ note: note.path, [cmd]: paths }, () => list(paths, l));
    }
    case "orphans": {
      const l = load(dir);
      return out(l.graph.orphans, () => list(l.graph.orphans, l));
    }
    case "broken": {
      const l = load(dir);
      return out(l.graph.broken, () => l.graph.broken.map((b) => `${b.source}:${b.line}\t[[${b.target}]]`).join("\n"));
    }
    case "graph": {
      const l = load(dir);
      return JSON.stringify(l.graph, null, 2);
    }
    case "search": {
      const l = load(dir);
      const hits = search(l.vault.notes, rest.join(" "), { tags: args.tags, limit: args.limit });
      return out(hits, () => hits.map((h) => `${h.score}\t${h.title}\t${h.path}${h.snippet ? `\n\t${h.snippet}` : ""}`).join("\n"));
    }
    case "tags": {
      const l = load(dir);
      if (rest.length > 0) {
        const notes = filterByTag(l.vault.notes, rest[0]).map((n) => n.path);
        return out(notes, () => list(notes, l));
      }
      const counts = computeStats(l.vault.notes, l.graph).tagCounts;
      return out(counts, () => Object.entries(counts).map(([t, c]) => `#${t}\t${c}`).join("\n"));
    }
    case "render": {
      need(args, 3);
      const l = load(dir);
      const note = findNote(l, rest.join(" "));
      const titles = new Map(l.vault.notes.map((n) => [n.path, n.title]));
      const html = args.page
        ? renderNotePage(note, l.graph, l.resolve, titles)
        : linkWikiLinks(note.html, note.path, l.resolve);
      if (args.out) {
        writeFileSync(args.out, html);
        return `wrote ${args.out}`;
      }
      return html.replace(/\n$/, "");
    }
    case "export": {
      need(args, 3);
      const l = load(dir);
      const outDir = rest[0];
      const titles = new Map(l.vault.notes.map((n) => [n.path, n.title]));
      for (const note of l.vault.notes) {
        const file = join(outDir, noteHtmlPath(note.path));
        mkdirSync(dirname(file), { recursive: true });
        writeFileSync(file, renderNotePage(note, l.graph, l.resolve, titles));
      }
      mkdirSync(outDir, { recursive: true });
      writeFileSync(join(outDir, "index.html"), renderIndexPage(l.vault.notes, computeStats(l.vault.notes, l.graph)));
      return `exported ${l.vault.notes.length} notes to ${outDir}`;
    }
    case "rename": {
      need(args, 4);
      const [oldTitle, newTitle] = rest;
      const r = renameNote(dir, oldTitle, newTitle, args.dryRun);
      return out(r, () =>
        [
          `${r.dryRun ? "[dry run] " : ""}${r.renamed ? `renamed ${r.renamed.from} -> ${r.renamed.to}` : "no note file renamed"}`,
          ...r.changed.map((c) => `  ${c.path}: ${c.replacements} link(s) updated`),
          `${r.totalReplacements} link(s) updated in ${r.changed.length} note(s)`,
        ].join("\n"),
      );
    }
    default:
      throw new UsageError(USAGE);
  }
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  try {
    const text = run(process.argv.slice(2));
    if (text) process.stdout.write(text + "\n");
  } catch (err) {
    process.stderr.write((err instanceof Error ? err.message : String(err)) + "\n");
    process.exitCode = err instanceof UsageError ? 2 : 1;
  }
}
