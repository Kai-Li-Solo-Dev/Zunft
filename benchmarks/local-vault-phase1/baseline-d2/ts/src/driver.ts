// End-to-end driver: folder -> Rust scan -> JSON -> TypeScript graph/search/summary.
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { DEFAULT_BINARY, renameInNotes, scanVault } from "./engine.ts";
import { backlinksFor, buildGraph, type VaultGraph } from "./graph.ts";
import { filterByTag, searchNotes } from "./search.ts";
import { summarizeVault } from "./summary.ts";
import type { NoteRecord } from "./types.ts";

export interface Vault {
  dir: string;
  binary: string;
  notes: NoteRecord[];
  graph: VaultGraph;
}

export interface RenameChange {
  path: string;
  replaced: number;
  before: string;
  after: string;
}

export function loadVault(dir: string, binary: string = DEFAULT_BINARY): Vault {
  const notes = scanVault(dir, binary);
  return { dir, binary, notes, graph: buildGraph(notes) };
}

export function renderNote(vault: Vault, path: string): string {
  const note = vault.notes.find((n) => n.path === path);
  if (!note) throw new Error(`no such note: ${path}`);
  return note.html;
}

/** Compute the rename through Rust without touching the disk. Only changed notes are returned. */
export function planRename(vault: Vault, oldTitle: string, newTitle: string): RenameChange[] {
  const results = renameInNotes(
    vault.notes.map((n) => ({ path: n.path, body: n.body })),
    oldTitle,
    newTitle,
    vault.binary,
  );
  const byPath = new Map(vault.notes.map((n) => [n.path, n.body] as const));
  return results
    .filter((r) => r.replaced > 0)
    .map((r) => ({ path: r.path, replaced: r.replaced, before: byPath.get(r.path) ?? "", after: r.body }));
}

/** Write the planned bodies back to the vault folder. Returns the paths written. */
export function applyRename(vault: Vault, changes: RenameChange[]): string[] {
  for (const change of changes) {
    writeFileSync(join(vault.dir, ...change.path.split("/")), change.after, "utf8");
  }
  return changes.map((c) => c.path);
}

function graphToJson(vault: Vault) {
  const g = vault.graph;
  return {
    notes: g.notes,
    outgoing: Object.fromEntries([...g.outgoing].map(([k, v]) => [k, v.map((e) => ({ to: e.to, target: e.target }))])),
    backlinks: Object.fromEntries(g.backlinks),
    orphans: g.orphans,
    broken: g.broken,
  };
}

/**
 * CLI dispatch. Returns a JSON-serializable result.
 *   summary <dir>
 *   graph <dir>
 *   backlinks <dir> <title-or-path>
 *   search <dir> <query...>
 *   tag <dir> <tag>
 *   render <dir> <relative-path>
 *   rename <dir> <old-title> <new-title> [--write]
 */
export function runCommand(args: string[]): unknown {
  const [command, dir, ...rest] = args;
  if (!command || !dir) throw new Error(usage());
  const vault = loadVault(dir);
  switch (command) {
    case "summary":
      return summarizeVault(vault.notes, vault.graph);
    case "graph":
      return graphToJson(vault);
    case "backlinks": {
      const [target] = rest;
      if (!target) throw new Error(usage());
      return backlinksFor(vault.notes, vault.graph, target);
    }
    case "search":
      return searchNotes(vault.notes, rest.join(" "));
    case "tag":
      return filterByTag(vault.notes, rest[0] ?? "").map((n) => n.path);
    case "render":
      return { path: rest[0], html: renderNote(vault, rest[0] ?? "") };
    case "rename": {
      const write = rest.includes("--write");
      const [oldTitle, newTitle] = rest.filter((a) => a !== "--write");
      if (!oldTitle || !newTitle) throw new Error(usage());
      const changes = planRename(vault, oldTitle, newTitle);
      const written = write ? applyRename(vault, changes) : [];
      return {
        changes: changes.map((c) => ({ path: c.path, replaced: c.replaced })),
        written,
      };
    }
    default:
      throw new Error(`unknown command: ${command}\n${usage()}`);
  }
}

function usage(): string {
  return "usage: cli.ts <summary|graph|backlinks|search|tag|render|rename> <dir> [args...]";
}
