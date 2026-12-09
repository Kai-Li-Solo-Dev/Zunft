# graph_core Specification

## Goal
- Provide a pure, deterministic TypeScript vault link graph, backlink index, orphan/broken-link detector, and vault summary for `local-vault`.

## Requirements
1. **`buildVaultGraph(notes: ParsedNote[]): VaultGraph`**: Validate `notes` is an array of objects with non-empty `key` (normalized note key), `title`, `links` (string[] of normalized target keys), and `tags` (string[]); else throw `Error`. For each note, deduplicate and sort `outgoing[key]` (excluding self-links if `target === key`? No — keep all distinct targets sorted ascending). Populate `backlinks[target]` for every existing note key in the vault (deduplicated, sorted ascending; every existing note key must have an entry in both `outgoing` and `backlinks`, even if `[]`). Return `{ outgoing, backlinks }`.
2. **`findOrphansAndBroken(notes: ParsedNote[], graph: VaultGraph): { orphans: string[]; broken: BrokenLink[] }`**: `orphans` are sorted existing note keys where both `graph.outgoing[key].length === 0` and `graph.backlinks[key].length === 0`. `broken` are `{ source: key, target }` entries for every outgoing target not in the set of existing note keys, sorted by `(source, target)`.
3. **`summarizeVault(notes: ParsedNote[], graph: VaultGraph): VaultSummary`**: Compute `note_count` (`notes.length`), `link_count` (total outgoing link edges across all notes), `broken_link_count` (from `findOrphansAndBroken(notes, graph).broken.length`), `orphan_count` (from `findOrphansAndBroken(notes, graph).orphans.length`), and `tag_counts` (Record<string, number> counting how many notes contain each tag, with keys sorted ascending).

## Scope & Boundaries
- Pure TypeScript compatible with Node.js native `--experimental-strip-types` (no enums, no namespaces, no external npm imports).
- Shared types `ParsedNote`, `VaultGraph`, `BrokenLink`, `VaultSummary` in `types.ts`.
- Zero disk/network I/O, zero mutation of inputs.
