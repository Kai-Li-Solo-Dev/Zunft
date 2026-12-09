// Vault link graph: resolution, outgoing links, backlinks, orphans, broken links.
// Pure: takes NoteRecords, returns a VaultGraph.

import type { BrokenLink, NoteRecord, ResolvedLink, VaultGraph } from "./types.ts";
import { byCodeUnit, normalizeKey } from "./normalize.ts";

/**
 * Builds a resolver for wiki-link targets. A target matches a note's path
 * (without `.md`) first, then its title. Lookups are case-insensitive. When
 * several notes match, the one with the smallest path wins, so results are
 * deterministic.
 */
export function createResolver(notes: readonly NoteRecord[]): (target: string) => string | null {
  const sorted = [...notes].sort((a, b) => byCodeUnit(a.path, b.path));
  const byPath = new Map<string, string>();
  const byTitle = new Map<string, string>();
  for (const note of sorted) {
    const pathKey = normalizeKey(note.path);
    if (!byPath.has(pathKey)) byPath.set(pathKey, note.path);
    const titleKey = normalizeKey(note.title);
    if (!byTitle.has(titleKey)) byTitle.set(titleKey, note.path);
  }
  return (target: string) => {
    const key = normalizeKey(target);
    return byPath.get(key) ?? byTitle.get(key) ?? null;
  };
}

export function buildGraph(notesIn: readonly NoteRecord[]): VaultGraph {
  const notes = [...notesIn].sort((a, b) => byCodeUnit(a.path, b.path));
  const resolve = createResolver(notes);

  const outgoing = new Map<string, ResolvedLink[]>();
  const incoming = new Map<string, Set<string>>();
  const broken: BrokenLink[] = [];

  for (const note of notes) {
    const links: ResolvedLink[] = [];
    for (const link of note.links) {
      const target = resolve(link.target);
      links.push({ source: note.path, target, rawTarget: link.target, line: link.line });
      if (target === null) {
        broken.push({ source: note.path, target: link.target, line: link.line });
      } else if (target !== note.path) {
        let sources = incoming.get(target);
        if (sources === undefined) {
          sources = new Set<string>();
          incoming.set(target, sources);
        }
        sources.add(note.path);
      }
    }
    outgoing.set(note.path, links);
  }

  const backlinks = new Map<string, readonly string[]>();
  for (const [target, sources] of incoming) {
    backlinks.set(target, [...sources].sort(byCodeUnit));
  }

  const orphans = notes
    .filter((note) => (backlinks.get(note.path)?.length ?? 0) === 0)
    .filter((note) => (outgoing.get(note.path) ?? []).every((link) => link.target === note.path))
    .map((note) => note.path);

  return { notes, outgoing, backlinks, broken, orphans, resolve };
}

/** Backlinks for one note path (empty array when there are none). */
export function backlinksOf(graph: VaultGraph, path: string): readonly string[] {
  return graph.backlinks.get(path) ?? [];
}
