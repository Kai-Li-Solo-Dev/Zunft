// Data shapes shared across the TypeScript layer.
// `VaultData` is exactly what `vault-core parse <dir>` prints (schema version 1).

/** One `[[wiki-link]]` occurrence, as extracted by Rust (code spans/blocks excluded). */
export interface WikiLinkRecord {
  /** Note part of the target as written, e.g. "Projects/Alpha Plan". */
  target: string;
  /** Normalised lookup key of `target`, e.g. "projects/alpha plan". */
  key: string;
  /** `#heading` suffix without '#', or null. */
  heading: string | null;
  /** Alias after '|', or null. */
  display: string | null;
  /** 1-based line in the note body. */
  line: number;
}

export interface NoteRecord {
  /** Vault-relative path with '/' separators, e.g. "Projects/Alpha Plan.md". */
  path: string;
  /** File stem, e.g. "Alpha Plan". */
  title: string;
  /** normalizeKey(path), e.g. "projects/alpha plan". */
  key: string;
  /** normalizeKey(title), e.g. "alpha plan". */
  titleKey: string;
  /** Raw Markdown source. */
  body: string;
  /** Rendered HTML fragment. */
  html: string;
  /** All wiki-link occurrences in document order (duplicates kept). */
  links: WikiLinkRecord[];
  /** Lowercased, de-duplicated, sorted tag names without '#'. */
  tags: string[];
}

export interface VaultData {
  version: 1;
  notes: NoteRecord[];
}

export interface BrokenLink {
  /** Path of the note containing the link. */
  source: string;
  target: string;
  key: string;
  line: number;
}

export interface VaultGraph {
  /** Note paths, sorted. */
  paths: string[];
  /** path -> resolved target paths (deduplicated, sorted). */
  outgoing: Record<string, string[]>;
  /** path -> paths of notes linking to it (deduplicated, sorted). */
  backlinks: Record<string, string[]>;
  /** Notes with no resolved links in or out (self-links ignored), sorted. */
  orphans: string[];
  /** Unresolved wiki-link occurrences, sorted by source, line, key. */
  broken: BrokenLink[];
}

export interface RenameResult {
  dryRun: boolean;
  renamed: { from: string; to: string } | null;
  changed: { path: string; replacements: number }[];
  totalReplacements: number;
}
