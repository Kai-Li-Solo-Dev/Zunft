// Vault summary statistics. Pure.

import type { ParsedNote } from "./types.ts";
import { buildIndex, type VaultIndex } from "./graph.ts";
import { cmp } from "./normalize.ts";

export interface TagCount {
  tag: string;
  /** Number of notes carrying the tag. */
  count: number;
}

export interface VaultStats {
  noteCount: number;
  /** Total wiki-link occurrences (resolved + broken). */
  linkCount: number;
  /** Wiki-link occurrences that resolve to a note. */
  resolvedLinkCount: number;
  /** Wiki-link occurrences that resolve to nothing. */
  brokenLinkCount: number;
  /** Distinct resolved note-to-note edges. */
  edgeCount: number;
  orphanCount: number;
  /** Sorted by count desc, then tag asc. */
  tagCounts: TagCount[];
}

export function vaultStats(notes: readonly ParsedNote[], index: VaultIndex = buildIndex(notes)): VaultStats {
  const linkCount = notes.reduce((s, n) => s + n.links.length, 0);
  const tagMap = new Map<string, number>();
  for (const n of notes) for (const t of new Set(n.tags)) tagMap.set(t, (tagMap.get(t) ?? 0) + 1);
  const tagCounts = [...tagMap].map(([tag, count]) => ({ tag, count })).sort((a, b) => b.count - a.count || cmp(a.tag, b.tag));
  return {
    noteCount: notes.length,
    linkCount,
    resolvedLinkCount: linkCount - index.broken.length,
    brokenLinkCount: index.broken.length,
    edgeCount: Object.values(index.outgoing).reduce((s, v) => s + v.length, 0),
    orphanCount: index.orphans.length,
    tagCounts,
  };
}
