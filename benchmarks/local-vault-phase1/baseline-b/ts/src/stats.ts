// Vault summary statistics. Pure.

import type { NoteRecord, VaultGraph } from "./types.ts";
import { buildGraph } from "./graph.ts";
import { compareStrings } from "./normalize.ts";

export interface VaultStats {
  noteCount: number;
  /** Total wiki-link occurrences across all notes (duplicates and broken ones included). */
  linkCount: number;
  /** Distinct resolved note -> note edges. */
  edgeCount: number;
  /** Wiki-link occurrences whose target does not resolve to a note. */
  brokenLinkCount: number;
  orphanCount: number;
  /** tag -> number of notes carrying it; keys ordered by count desc, then name. */
  tagCounts: Record<string, number>;
}

export function computeTagCounts(notes: readonly NoteRecord[]): Record<string, number> {
  const counts = new Map<string, number>();
  for (const n of notes) for (const t of new Set(n.tags)) counts.set(t, (counts.get(t) ?? 0) + 1);
  const entries = [...counts].sort((a, b) => b[1] - a[1] || compareStrings(a[0], b[0]));
  const out: Record<string, number> = {};
  for (const [tag, count] of entries) out[tag] = count;
  return out;
}

export function computeStats(notes: readonly NoteRecord[], graph: VaultGraph = buildGraph(notes)): VaultStats {
  return {
    noteCount: notes.length,
    linkCount: notes.reduce((sum, n) => sum + n.links.length, 0),
    edgeCount: Object.values(graph.outgoing).reduce((sum, targets) => sum + targets.length, 0),
    brokenLinkCount: graph.broken.length,
    orphanCount: graph.orphans.length,
    tagCounts: computeTagCounts(notes),
  };
}
