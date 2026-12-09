// Vault summary statistics. Pure.

import type { VaultGraph } from "./types.ts";
import { byCodeUnit, normalizeTag } from "./normalize.ts";

export interface TagCount {
  readonly tag: string;
  /** Number of notes that carry the tag (each note counts once). */
  readonly notes: number;
}

export interface VaultStats {
  readonly noteCount: number;
  /** All wiki-link references in the vault: resolved, broken and self-links. */
  readonly linkCount: number;
  readonly resolvedLinkCount: number;
  readonly brokenLinkCount: number;
  readonly orphanCount: number;
  /** Sorted by note count (descending), then tag name. */
  readonly tagCounts: readonly TagCount[];
}

export function computeStats(graph: VaultGraph): VaultStats {
  let linkCount = 0;
  for (const links of graph.outgoing.values()) linkCount += links.length;

  const tagNotes = new Map<string, number>();
  for (const note of graph.notes) {
    for (const tag of new Set(note.tags.map(normalizeTag))) {
      tagNotes.set(tag, (tagNotes.get(tag) ?? 0) + 1);
    }
  }
  const tagCounts = [...tagNotes]
    .map(([tag, notes]) => ({ tag, notes }))
    .sort((a, b) => b.notes - a.notes || byCodeUnit(a.tag, b.tag));

  return {
    noteCount: graph.notes.length,
    linkCount,
    resolvedLinkCount: linkCount - graph.broken.length,
    brokenLinkCount: graph.broken.length,
    orphanCount: graph.orphans.length,
    tagCounts,
  };
}
