# search_core

## Goal
- Pure TypeScript ranked full-text search and tag filtering (`searchNotes`, `filterByTag`).

## Requirements
1. `searchNotes(notes: SearchableNote[], query: string): SearchHit[]`: Validate inputs (throw `Error` if `notes` is not an array or `query` is not a string); split `query` into lowercase whitespace tokens (return `[]` if empty); keep only notes matching ALL tokens (case-insensitive in title or body); score each matching token +10 for title match and +1 for body match; sort hits by `score` descending, then `key` ascending.
2. `filterByTag(notes: SearchableNote[], tag: string): SearchableNote[]`: Validate inputs (throw `Error` if invalid); normalize `tag` by trimming, stripping optional leading `#`, and lowercasing (return `[]` if empty); return notes whose lowercase tags include the normalized tag, sorted by `key` ascending.

## Scope & Boundaries
- Pure TypeScript (Node.js native `.ts` strip-types compatible); shared interfaces live in `types.ts`; zero external dependencies or file I/O.
