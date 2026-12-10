// Data contracts shared with the Rust engine (see engine/src/note.rs).

export interface WikiLink {
  /** Target exactly as written, without `#fragment`. */
  target: string;
  /** Normalized target (lowercase, collapsed whitespace, no `.md`). */
  normalized: string;
  fragment: string | null;
  /** Alias from `[[target|alias]]`. */
  display: string | null;
  /** 1-based source line. */
  line: number;
}

export interface ParsedNote {
  /** Vault-relative path with `/` separators, e.g. `projects/Alpha.md`. */
  path: string;
  title: string;
  normalizedPath: string;
  normalizedTitle: string;
  body: string;
  html: string;
  links: WikiLink[];
  /** Distinct lowercase tags without `#`, sorted. */
  tags: string[];
}

export interface ParsedVault {
  notes: ParsedNote[];
}

export interface RenameChange {
  path: string;
  body: string;
  replacements: number;
}

export interface RenameResult {
  old: string;
  new: string;
  changes: RenameChange[];
}
