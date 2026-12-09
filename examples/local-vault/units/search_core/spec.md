# search_core Specification

## Goal
- Provide a pure, deterministic TypeScript ranked full-text keyword search and `#tag` filter for `local-vault`.

## Requirements
1. **`searchNotes(notes: SearchableNote[], query: string): SearchHit[]`**: Validate `Array.isArray(notes)` and `typeof query === "string"` (else throw `Error`). Split trimmed lowercased `query` on whitespace into non-empty tokens; return `[]` if no tokens. A note matches if EVERY token appears (case-insensitively) in either `note.title` or `note.body`. Compute `score`: `+10` for each token matching `title`, `+1` for each token matching `body` (so title matches always rank ahead of body-only matches). Return `{ key, title, score }` sorted by `score` descending, then `key` ascending.
2. **`filterByTag(notes: SearchableNote[], tag: string): SearchableNote[]`**: Validate `Array.isArray(notes)` and `typeof tag === "string"` (else throw `Error`). Normalize `tag` by trimming, stripping optional leading `#`, and lowercasing; return `[]` if empty. Return shallow copies of all notes whose `tags` array (normalized to lowercase) includes the target tag, sorted by `key` ascending.

## Scope & Boundaries
- Pure TypeScript compatible with Node.js native `--experimental-strip-types` (no enums, no namespaces, no external npm imports).
- Shared types `SearchableNote`, `SearchHit` in `types.ts`.
- Zero disk/network I/O, zero mutation of inputs.
