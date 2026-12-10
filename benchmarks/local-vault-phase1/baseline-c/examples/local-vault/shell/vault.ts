// Thin local-first vault shell: folder of .md -> Rust bridge (md_core + link_core) -> JSON
// -> TypeScript (graph_core + search_core). All disk / process I/O lives in this file.
//
// CLI: node --experimental-strip-types shell/vault.ts <command> <vault_dir> [args]
//   render    <dir> <note>            HTML of a note (by title or path)
//   backlinks <dir> <note>            notes linking to <note>
//   search    <dir> <query...>        ranked search (supports #tag tokens)
//   tag       <dir> <tag>             notes with tag
//   rename    <dir> <old> <new> [--apply]   rewrite links (+ rename file with --apply)
//   summary   <dir>                   vault stats + orphans + broken links

import { spawnSync } from "node:child_process";
import { existsSync, renameSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  buildVaultGraph,
  findOrphansAndBroken,
  normalizeNoteKey,
  summarizeVault,
} from "../units/graph_core/graph_core.ts";
import type { OrphansAndBroken, VaultGraph, VaultNote, VaultSummary } from "../units/graph_core/graph_core.ts";
import { filterByTag, searchNotes } from "../units/search_core/search_core.ts";
import type { SearchHit } from "../units/search_core/search_core.ts";

export interface ParsedNote extends VaultNote {
  body: string;
  html: string;
}

export interface RenamePlan {
  old: string;
  new: string;
  changed: { path: string; body: string; count: number }[];
}

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");

// ------------------------------------------------------------------ Rust bridge

export function bridgeBinary(): string {
  const env = process.env.VAULT_BRIDGE_BIN;
  if (env) return env;
  for (const profile of ["release", "debug"]) {
    const p = join(ROOT, "target", profile, "vault_bridge");
    if (existsSync(p)) return p;
  }
  const r = spawnSync("cargo", ["build", "-q", "-p", "vault_bridge"], { cwd: ROOT, encoding: "utf8" });
  if (r.status !== 0) throw new Error(`cargo build failed: ${r.stderr}`);
  return join(ROOT, "target", "debug", "vault_bridge");
}

function callBridge(args: string[]): string {
  const r = spawnSync(bridgeBinary(), args, { encoding: "utf8", maxBuffer: 256 * 1024 * 1024 });
  if (r.error) throw r.error;
  if (r.status !== 0) throw new Error(`vault_bridge ${args[0]} failed: ${r.stderr.trim()}`);
  return r.stdout;
}

/** Read + parse every .md file under `dir` (recursively) via Rust. */
export function loadVault(dir: string): ParsedNote[] {
  return JSON.parse(callBridge(["parse", dir])) as ParsedNote[];
}

/** Compute (but do not apply) a rename plan via Rust. */
export function planRename(dir: string, oldTitle: string, newTitle: string): RenamePlan {
  return JSON.parse(callBridge(["rename", dir, oldTitle, newTitle])) as RenamePlan;
}

// ------------------------------------------------------------------ pure view helpers

/** Find a note by path key or title (case-insensitive, normalized). */
export function findNote<T extends VaultNote>(notes: T[], ref: string): T | undefined {
  const k = normalizeNoteKey(ref);
  return (
    notes.find((n) => n.key === k) ??
    [...notes].sort((a, b) => (a.key < b.key ? -1 : 1)).find((n) => normalizeNoteKey(n.title) === k)
  );
}

export function backlinksOf(notes: VaultNote[], graph: VaultGraph, ref: string): { key: string; title: string }[] {
  const n = findNote(notes, ref);
  if (!n) return [];
  return (graph.backlinks[n.key] ?? []).map((key) => ({ key, title: graph.titles[key] }));
}

// ------------------------------------------------------------------ end-to-end runners

export function runRender(dir: string, ref: string): string | undefined {
  return findNote(loadVault(dir), ref)?.html;
}

export function runBacklinks(dir: string, ref: string): { key: string; title: string }[] {
  const notes = loadVault(dir);
  return backlinksOf(notes, buildVaultGraph(notes), ref);
}

export function runSearch(dir: string, query: string): SearchHit[] {
  return searchNotes(loadVault(dir), query);
}

export function runTag(dir: string, tag: string): { path: string; title: string }[] {
  return filterByTag(loadVault(dir), tag).map((n) => ({ path: n.path, title: n.title }));
}

export function runSummary(dir: string): VaultSummary & OrphansAndBroken {
  const notes = loadVault(dir);
  const graph = buildVaultGraph(notes);
  return { ...summarizeVault(notes, graph), ...findOrphansAndBroken(graph) };
}

/**
 * Rename a note: rewrite links in every referencing note and (when `apply`) write the
 * changed bodies and rename the note's own file to `<new>.md` in the same folder.
 */
export function runRename(
  dir: string,
  oldTitle: string,
  newTitle: string,
  opts: { apply?: boolean } = {},
): RenamePlan & { renamedFile?: { from: string; to: string } } {
  const plan = planRename(dir, oldTitle, newTitle);
  if (!opts.apply) return plan;
  const target = findNote(loadVault(dir), oldTitle);
  let renamedFile: { from: string; to: string } | undefined;
  if (target) {
    const slash = target.path.lastIndexOf("/");
    const to = (slash >= 0 ? target.path.slice(0, slash + 1) : "") + newTitle.trim() + ".md";
    if (to !== target.path && existsSync(join(dir, to))) throw new Error(`rename target exists: ${to}`);
    renamedFile = { from: target.path, to };
  }
  for (const c of plan.changed) writeFileSync(join(dir, c.path), c.body, "utf8");
  if (renamedFile && renamedFile.from !== renamedFile.to) {
    renameSync(join(dir, renamedFile.from), join(dir, renamedFile.to));
  }
  return { ...plan, renamedFile };
}

// ------------------------------------------------------------------ CLI

export function main(argv: string[]): number {
  const [cmd, dir, ...rest] = argv;
  const print = (v: unknown) => console.log(typeof v === "string" ? v : JSON.stringify(v, null, 2));
  if (!cmd || !dir) {
    console.error("usage: vault.ts <render|backlinks|search|tag|rename|summary> <dir> [args]");
    return 2;
  }
  switch (cmd) {
    case "render": {
      const html = runRender(dir, rest.join(" "));
      if (html === undefined) {
        console.error(`note not found: ${rest.join(" ")}`);
        return 1;
      }
      print(html);
      return 0;
    }
    case "backlinks":
      print(runBacklinks(dir, rest.join(" ")));
      return 0;
    case "search":
      print(runSearch(dir, rest.join(" ")));
      return 0;
    case "tag":
      print(runTag(dir, rest.join(" ")));
      return 0;
    case "rename": {
      const apply = rest.includes("--apply");
      const [oldT, newT] = rest.filter((a) => a !== "--apply");
      if (!oldT || !newT) {
        console.error("usage: vault.ts rename <dir> <old> <new> [--apply]");
        return 2;
      }
      print(runRename(dir, oldT, newT, { apply }));
      return 0;
    }
    case "summary":
      print(runSummary(dir));
      return 0;
    default:
      console.error(`unknown command: ${cmd}`);
      return 2;
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2));
}
