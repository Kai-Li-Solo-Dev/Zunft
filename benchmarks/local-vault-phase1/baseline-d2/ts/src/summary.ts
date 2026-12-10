// Vault statistics. Pure.
import type { NoteRecord } from "./types.ts";
import type { VaultGraph } from "./graph.ts";
import { compareStrings } from "./graph.ts";

export interface TagCount {
  tag: string;
  /** Number of notes carrying the tag. */
  count: number;
}

export interface VaultSummary {
  noteCount: number;
  /** Distinct resolved links (sum of outgoing edges). */
  linkCount: number;
  /** Wiki-links whose target does not exist. */
  brokenLinkCount: number;
  orphanCount: number;
  /** Sorted by count desc, then tag asc. */
  tagCounts: TagCount[];
}

export function summarizeVault(notes: NoteRecord[], graph: VaultGraph): VaultSummary {
  const perTag = new Map<string, number>();
  for (const note of notes) {
    for (const tag of new Set(note.tags)) {
      perTag.set(tag, (perTag.get(tag) ?? 0) + 1);
    }
  }
  const tagCounts = [...perTag]
    .map(([tag, count]) => ({ tag, count }))
    .sort((a, b) => b.count - a.count || compareStrings(a.tag, b.tag));
  let linkCount = 0;
  for (const edges of graph.outgoing.values()) linkCount += edges.length;
  return {
    noteCount: notes.length,
    linkCount,
    brokenLinkCount: graph.broken.length,
    orphanCount: graph.orphans.length,
    tagCounts,
  };
}
