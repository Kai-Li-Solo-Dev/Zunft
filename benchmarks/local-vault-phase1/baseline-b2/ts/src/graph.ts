// Vault link graph: outgoing links, backlinks, orphans and broken links.
// Pure: operates only on ParsedNote values.

import type { ParsedNote } from "./types.ts";
import { cmp, normalizeTitle } from "./normalize.ts";

export interface BrokenLink {
  /** Path of the note containing the link. */
  source: string;
  /** Target as written. */
  target: string;
  line: number;
}

export interface VaultIndex {
  /** path -> sorted, deduplicated resolved target paths. */
  outgoing: Record<string, string[]>;
  /** path -> sorted, deduplicated source paths linking to it. */
  backlinks: Record<string, string[]>;
  /** Notes with no resolved incoming or outgoing links (sorted). */
  orphans: string[];
  /** Unresolved wiki-links, sorted by source, line, target. */
  broken: BrokenLink[];
}

export type Resolver = (target: string) => string | null;

/**
 * Builds a resolver for link targets. Matching is case-insensitive on
 * normalized values: an exact vault path (`folder/note`) wins, otherwise the
 * note title; ties between same-titled notes go to the smallest path.
 */
export function createResolver(notes: readonly ParsedNote[]): Resolver {
  const byPath = new Map<string, string>();
  const byTitle = new Map<string, string>();
  for (const n of [...notes].sort((a, b) => cmp(a.path, b.path))) {
    byPath.set(n.normalizedPath, n.path);
    if (!byTitle.has(n.normalizedTitle)) byTitle.set(n.normalizedTitle, n.path);
  }
  return (target: string) => {
    const key = normalizeTitle(target);
    return byPath.get(key) ?? byTitle.get(key) ?? null;
  };
}

/** Builds the full link index for a vault. */
export function buildIndex(notes: readonly ParsedNote[]): VaultIndex {
  const sorted = [...notes].sort((a, b) => cmp(a.path, b.path));
  const resolve = createResolver(sorted);
  const out = new Map<string, Set<string>>();
  const back = new Map<string, Set<string>>();
  for (const n of sorted) {
    out.set(n.path, new Set());
    back.set(n.path, new Set());
  }
  const broken: BrokenLink[] = [];
  for (const n of sorted) {
    for (const link of n.links) {
      const target = resolve(link.normalized);
      if (target === null) {
        broken.push({ source: n.path, target: link.target, line: link.line });
        continue;
      }
      out.get(n.path)!.add(target);
      back.get(target)!.add(n.path);
    }
  }
  broken.sort((a, b) => cmp(a.source, b.source) || a.line - b.line || cmp(a.target, b.target));
  const outgoing: Record<string, string[]> = {};
  const backlinks: Record<string, string[]> = {};
  const orphans: string[] = [];
  for (const n of sorted) {
    outgoing[n.path] = [...out.get(n.path)!].sort(cmp);
    backlinks[n.path] = [...back.get(n.path)!].sort(cmp);
    if (outgoing[n.path].length === 0 && backlinks[n.path].length === 0) orphans.push(n.path);
  }
  return { outgoing, backlinks, orphans, broken };
}

/** Finds a note by title or vault path (case-insensitive, `.md` optional). */
export function findNote(notes: readonly ParsedNote[], query: string): ParsedNote | null {
  const path = createResolver(notes)(query);
  return path === null ? null : notes.find((n) => n.path === path) ?? null;
}
