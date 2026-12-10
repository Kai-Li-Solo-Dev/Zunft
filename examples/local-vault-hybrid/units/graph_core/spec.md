# graph_core

## Goal
- Pure TypeScript vault link graph, backlink index, orphan/broken link detector, and vault summary (`buildVaultGraph`, `findOrphansAndBroken`, `summarizeVault`).

## Requirements
1. `buildVaultGraph(notes: ParsedNote[]): VaultGraph`: Validate `notes` is a non-empty array of valid note objects (throw `Error` if invalid); build `outgoing[key]` (deduplicated, sorted target keys) and `backlinks[key]` (deduplicated, sorted source keys pointing to existing note keys); ensure every existing note key has an entry in both `outgoing` and `backlinks`.
2. `findOrphansAndBroken(notes: ParsedNote[], graph: VaultGraph): { orphans: string[]; broken: BrokenLink[] }`: Return sorted `orphans` (notes with zero outgoing links and zero backlinks) and `broken` (all `{ source, target }` where `target` is not an existing note key, sorted by `source` then `target`).
3. `summarizeVault(notes: ParsedNote[], graph: VaultGraph): VaultSummary`: Compute `note_count`, `link_count` (total outgoing edges), `broken_link_count`, `orphan_count`, and `tag_counts` (tag -> count of notes having that tag, keys sorted alphabetically).

## Scope & Boundaries
- Pure TypeScript (Node.js native `.ts` strip-types compatible); shared interfaces live in `types.ts`; zero external dependencies or file I/O.
