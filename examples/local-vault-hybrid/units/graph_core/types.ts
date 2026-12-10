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
