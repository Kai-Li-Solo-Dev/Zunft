// Pure vault graph: no disk access. Input is an array of NoteRecord.
import type { NoteRecord } from "./types.ts";

export interface Edge {
  from: string;
  to: string;
  target: string;
  display: string;
}

export interface BrokenLink {
  from: string;
  target: string;
  display: string;
}

export interface VaultGraph {
  /** Note paths, sorted. */
  notes: string[];
  /** Resolved outgoing edges per note path (one per distinct target, self-links included). */
  outgoing: Map<string, Edge[]>;
  /** Sorted, deduplicated source paths linking to each note (self-links excluded). */
  backlinks: Map<string, string[]>;
  /** Notes with no backlinks, no resolved outgoing edges and no broken links. */
  orphans: string[];
  /** Wiki-links whose target does not resolve to any note. */
  broken: BrokenLink[];
}

export function compareStrings(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

export function byPath(a: NoteRecord, b: NoteRecord): number {
  return compareStrings(a.path, b.path);
}

/** Same rules as the Rust `normalize_key`: trim, `\` to `/`, drop `.md`, drop outer `/`, collapse spaces, lowercase. */
export function normalizeKey(s: string): string {
  let t = s.trim().replace(/\\/g, "/");
  if (t.toLowerCase().endsWith(".md")) t = t.slice(0, -3);
  return t
    .replace(/^\/+|\/+$/g, "")
    .split(/\s+/)
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
}

/**
 * Lookup from normalized key to note. Title keys win over path keys;
 * ties are resolved by path order so results are deterministic.
 */
export function buildIndex(notes: NoteRecord[]): Map<string, NoteRecord> {
  const sorted = [...notes].sort(byPath);
  const index = new Map<string, NoteRecord>();
  for (const note of sorted) {
    const key = normalizeKey(note.title);
    if (!index.has(key)) index.set(key, note);
  }
  for (const note of sorted) {
    const key = normalizeKey(note.path);
    if (!index.has(key)) index.set(key, note);
  }
  return index;
}

export function resolveTarget(index: Map<string, NoteRecord>, target: string): NoteRecord | undefined {
  return index.get(normalizeKey(target));
}

export function buildGraph(notes: NoteRecord[]): VaultGraph {
  const sorted = [...notes].sort(byPath);
  const index = buildIndex(sorted);
  const outgoing = new Map<string, Edge[]>();
  const incoming = new Map<string, Set<string>>();
  const broken: BrokenLink[] = [];

  for (const note of sorted) {
    outgoing.set(note.path, []);
    incoming.set(note.path, new Set<string>());
  }

  for (const note of sorted) {
    const seenTargets = new Set<string>();
    const seenBroken = new Set<string>();
    const edges = outgoing.get(note.path) ?? [];
    for (const link of note.links) {
      const target = resolveTarget(index, link.target);
      if (target === undefined) {
        const key = normalizeKey(link.target);
        if (!seenBroken.has(key)) {
          seenBroken.add(key);
          broken.push({ from: note.path, target: link.target, display: link.display });
        }
        continue;
      }
      if (seenTargets.has(target.path)) continue;
      seenTargets.add(target.path);
      edges.push({ from: note.path, to: target.path, target: link.target, display: link.display });
      if (target.path !== note.path) {
        (incoming.get(target.path) ?? new Set<string>()).add(note.path);
      }
    }
  }

  const backlinks = new Map<string, string[]>();
  for (const note of sorted) {
    const sources = [...(incoming.get(note.path) ?? [])].sort(compareStrings);
    backlinks.set(note.path, sources);
  }

  const brokenFrom = new Set(broken.map((b) => b.from));
  const orphans = sorted
    .filter(
      (n) =>
        (outgoing.get(n.path) ?? []).length === 0 &&
        (backlinks.get(n.path) ?? []).length === 0 &&
        !brokenFrom.has(n.path),
    )
    .map((n) => n.path);

  return {
    notes: sorted.map((n) => n.path),
    outgoing,
    backlinks,
    orphans,
    broken,
  };
}

/** Backlinks for a note, found by title or path (normalized). Empty if the note is unknown. */
export function backlinksFor(notes: NoteRecord[], graph: VaultGraph, titleOrPath: string): string[] {
  const note = resolveTarget(buildIndex(notes), titleOrPath);
  return note ? graph.backlinks.get(note.path) ?? [] : [];
}
