// Data shapes. NoteRecord/VaultIndex mirror the JSON that `notes-engine index` prints.

export interface LinkRef {
  readonly target: string;
  readonly anchor: string | null;
  readonly alias: string | null;
  readonly line: number;
  readonly start: number;
  readonly end: number;
}

export interface NoteRecord {
  readonly path: string;
  readonly title: string;
  readonly body: string;
  readonly html: string;
  readonly links: readonly LinkRef[];
  readonly tags: readonly string[];
}

export interface VaultIndex {
  readonly version: number;
  readonly notes: readonly NoteRecord[];
}

export interface ResolvedLink {
  readonly source: string;
  /** Path of the resolved note, or null when the link is broken. */
  readonly target: string | null;
  readonly rawTarget: string;
  readonly line: number;
}

export interface BrokenLink {
  readonly source: string;
  readonly target: string;
  readonly line: number;
}

export interface VaultGraph {
  readonly notes: readonly NoteRecord[];
  /** Every link of each note, in document order (self-links and broken links included). */
  readonly outgoing: ReadonlyMap<string, readonly ResolvedLink[]>;
  /** Sorted, de-duplicated source paths per target path. Self-links are excluded. */
  readonly backlinks: ReadonlyMap<string, readonly string[]>;
  readonly broken: readonly BrokenLink[];
  /** Notes with no backlinks and no links to other notes (broken links count as links). */
  readonly orphans: readonly string[];
  readonly resolve: (target: string) => string | null;
}
