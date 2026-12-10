// Shared types for graph_core (pure TypeScript, zero deps, no I/O).
// NOTE: this file contains ONLY interfaces/type aliases — no functions.

/** A single wiki-link as produced by link_core. */
export interface WikiLink {
  /** Raw target text as written, e.g. "Project Alpha". */
  target: string;
  /** Normalized note key, e.g. "project alpha". */
  normalized: string;
  /** Display text, e.g. "Alpha". */
  display: string;
}

/** A parsed note as produced by link_core. */
export interface ParsedNote {
  /** Human title, e.g. "Project Alpha". */
  title: string;
  /** Normalized note key, e.g. "project alpha". */
  key: string;
  /** Outgoing wiki-links found in the note body. */
  links: WikiLink[];
  /** Tags found in the note body (without leading '#'). */
  tags: string[];
}

/** Adjacency maps keyed by normalized note key. */
export interface VaultGraph {
  /** key -> deduplicated, sorted list of existing target keys. */
  outgoing: Record<string, string[]>;
  /** key -> deduplicated, sorted list of existing source keys. */
  backlinks: Record<string, string[]>;
}

/** A link whose target is not an existing note key. */
export interface BrokenLink {
  source: string;
  target: string;
}

/** Aggregate vault statistics. */
export interface VaultSummary {
  note_count: number;
  link_count: number;
  broken_link_count: number;
  orphan_count: number;
  tag_counts: Record<string, number>;
}

export function buildVaultGraph(notes: ParsedNote[]): VaultGraph {
  if (!Array.isArray(notes) || notes.length === 0) throw new Error("notes must be a non-empty array");
  notes.forEach((n) => {
    const ok = [Boolean(n), typeof n === "object", typeof n?.key === "string", Boolean(n?.key), typeof n?.title === "string", Array.isArray(n?.links), Array.isArray(n?.tags)].every(Boolean);
    if (!ok) throw new Error("invalid note");
  });
  const keys = new Set(notes.map((n) => n.key));
  const outSets: Record<string, Set<string>> = Object.fromEntries(notes.map((n) => [n.key, new Set<string>()]));
  const backSets: Record<string, Set<string>> = Object.fromEntries(notes.map((n) => [n.key, new Set<string>()]));
  notes.forEach((n) => n.links.filter((l) => keys.has(l.normalized)).forEach((l) => { outSets[n.key].add(l.normalized); backSets[l.normalized].add(n.key); }));
  const outgoing = Object.fromEntries(Object.entries(outSets).map(([k, s]) => [k, [...s].sort()]));
  const backlinks = Object.fromEntries(Object.entries(backSets).map(([k, s]) => [k, [...s].sort()]));
  return { outgoing, backlinks };
}

export function findOrphansAndBroken(notes: ParsedNote[], graph: VaultGraph): { orphans: string[]; broken: BrokenLink[] } {
    const keys = new Set(notes.map(n => n.key));
    const orphans: string[] = [];

    for (const note of notes) {
        const outgoing = graph.outgoing[note.key] ?? [];
        const backlinks = graph.backlinks[note.key] ?? [];
        if (outgoing.length === 0 && backlinks.length === 0) {
            orphans.push(note.key);
        }
    }
    orphans.sort();

    const seen = new Set<string>();
    const broken: BrokenLink[] = [];

    for (const note of notes) {
        for (const link of note.links) {
            if (!keys.has(link.normalized)) {
                const id = note.key + "\u0000" + link.normalized;
                if (!seen.has(id)) {
                    seen.add(id);
                    broken.push({ source: note.key, target: link.normalized });
                }
            }
        }
    }

    broken.sort((a, b) => {
        if (a.source < b.source) return -1;
        if (a.source > b.source) return 1;
        if (a.target < b.target) return -1;
        if (a.target > b.target) return 1;
        return 0;
    });

    return { orphans, broken };
}

export function summarizeVault(notes: ParsedNote[], graph: VaultGraph): VaultSummary {
    const note_count = notes.length;
    let link_count = 0;
    for (const k of Object.keys(graph.outgoing)) {
        link_count += graph.outgoing[k].length;
    }
    const { orphans, broken } = findOrphansAndBroken(notes, graph);
    const orphan_count = orphans.length;
    const broken_link_count = broken.length;
    const tagCounts: Record<string, number> = {};
    for (const note of notes) {
        const uniqueTags = new Set(note.tags);
        for (const tag of uniqueTags) {
            tagCounts[tag] = (tagCounts[tag] ?? 0) + 1;
        }
    }
    const sortedKeys = Object.keys(tagCounts).sort();
    const tag_counts: Record<string, number> = {};
    for (const k of sortedKeys) {
        tag_counts[k] = tagCounts[k];
    }
    return {
        note_count,
        link_count,
        broken_link_count,
        orphan_count,
        tag_counts: tag_counts,
    };
}
