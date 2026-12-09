// Vault link graph: outgoing links, backlinks, orphans and broken links. Pure.

import type { BrokenLink, NoteRecord, VaultGraph } from "./types.ts";
import { compareStrings, normalizeKey } from "./normalize.ts";

export type Resolver = (target: string) => string | null;

/**
 * Build a resolver mapping a wiki-link target (or user-supplied note reference)
 * to a note path. Matching is case-insensitive on normalised keys:
 *   1. exact vault path match ("Projects/Alpha Plan")
 *   2. title match ("alpha plan"); if several notes share the title, the one
 *      with the shortest path wins, then the lexicographically smallest
 *   3. path-suffix match ("sub/note" -> "a/sub/note.md"), same tie-break
 */
export function createResolver(notes: readonly NoteRecord[]): Resolver {
  const byKey = new Map<string, string>();
  const byTitle = new Map<string, string[]>();
  for (const n of notes) {
    byKey.set(n.key, n.path);
    const list = byTitle.get(n.titleKey) ?? [];
    list.push(n.path);
    byTitle.set(n.titleKey, list);
  }
  const preferred = (paths: string[]): string =>
    [...paths].sort((a, b) => a.length - b.length || compareStrings(a, b))[0];
  const cache = new Map<string, string | null>();

  return (target: string): string | null => {
    const key = normalizeKey(target);
    if (!key) return null;
    const cached = cache.get(key);
    if (cached !== undefined) return cached;
    let found: string | null = byKey.get(key) ?? null;
    if (found === null) {
      const titled = byTitle.get(key);
      if (titled) found = preferred(titled);
    }
    if (found === null && key.includes("/")) {
      const suffix = notes.filter((n) => n.key.endsWith("/" + key)).map((n) => n.path);
      if (suffix.length > 0) found = preferred(suffix);
    }
    cache.set(key, found);
    return found;
  };
}

/** Build the link graph from parsed notes. Output is fully deterministic. */
export function buildGraph(notes: readonly NoteRecord[]): VaultGraph {
  const resolve = createResolver(notes);
  const sorted = [...notes].sort((a, b) => compareStrings(a.path, b.path));
  const paths = sorted.map((n) => n.path);

  const out = new Map<string, Set<string>>();
  const back = new Map<string, Set<string>>();
  for (const p of paths) {
    out.set(p, new Set());
    back.set(p, new Set());
  }
  const broken: BrokenLink[] = [];

  for (const note of sorted) {
    for (const link of note.links) {
      const target = resolve(link.key);
      if (target === null) {
        broken.push({ source: note.path, target: link.target, key: link.key, line: link.line });
        continue;
      }
      out.get(note.path)!.add(target);
      back.get(target)!.add(note.path);
    }
  }

  const toRecord = (m: Map<string, Set<string>>): Record<string, string[]> => {
    const rec: Record<string, string[]> = {};
    for (const p of paths) rec[p] = [...m.get(p)!].sort(compareStrings);
    return rec;
  };
  const outgoing = toRecord(out);
  const backlinks = toRecord(back);

  const orphans = paths.filter(
    (p) => !outgoing[p].some((t) => t !== p) && !backlinks[p].some((s) => s !== p),
  );

  broken.sort(
    (a, b) => compareStrings(a.source, b.source) || a.line - b.line || compareStrings(a.key, b.key),
  );

  return { paths, outgoing, backlinks, orphans, broken };
}

/** Backlinks of the note referenced by `ref` (title or path); null if no such note. */
export function backlinksOf(notes: readonly NoteRecord[], graph: VaultGraph, ref: string): string[] | null {
  const path = createResolver(notes)(ref);
  return path === null ? null : graph.backlinks[path];
}

/** Resolved outgoing links of the note referenced by `ref`; null if no such note. */
export function outgoingOf(notes: readonly NoteRecord[], graph: VaultGraph, ref: string): string[] | null {
  const path = createResolver(notes)(ref);
  return path === null ? null : graph.outgoing[path];
}
