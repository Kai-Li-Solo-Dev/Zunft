// graph_core: pure in-memory vault link graph (no I/O, no dependencies).

export interface WikiLink {
  target: string;
  normalized: string;
  display: string;
}

/** A parsed note as produced by the Rust bridge (`html`/`body` optional for graph use). */
export interface VaultNote {
  path: string;
  title: string;
  /** normalized path key, e.g. "projects/project alpha" */
  key: string;
  body?: string;
  html?: string;
  links: WikiLink[];
  tags: string[];
}

export interface BrokenLink {
  source: string;
  target: string;
}

export interface VaultGraph {
  /** all note keys, sorted */
  nodes: string[];
  titles: Record<string, string>;
  /** resolved outgoing note keys per note (deduplicated, sorted) */
  outgoing: Record<string, string[]>;
  /** notes linking to each note (deduplicated, sorted) */
  backlinks: Record<string, string[]>;
  /** unresolved normalized targets per note (deduplicated, sorted) */
  unresolved: Record<string, string[]>;
}

export interface OrphansAndBroken {
  orphans: string[];
  broken: BrokenLink[];
}

export interface VaultSummary {
  note_count: number;
  link_count: number;
  broken_link_count: number;
  tag_counts: Record<string, number>;
}

/** Mirrors Rust `link_core::normalize_note_key`. */
export function normalizeNoteKey(s: string): string {
  let t = s.trim().replace(/\\/g, "/");
  while (t.startsWith("./")) t = t.slice(2);
  if (t.toLowerCase().endsWith(".md")) t = t.slice(0, -3);
  return t
    .split("/")
    .map((p) => p.split(/\s+/).filter(Boolean).join(" ").toLowerCase())
    .join("/");
}

const cmp = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0);
const uniqSorted = (xs: Iterable<string>): string[] => [...new Set(xs)].sort(cmp);

/**
 * Build a resolver from normalized link target to note key. A target resolves by
 * exact path key first, then by normalized title (ties broken by smallest key).
 */
export function buildResolver(notes: VaultNote[]): (normalized: string) => string | undefined {
  const byKey = new Map<string, string>();
  const byTitle = new Map<string, string>();
  for (const n of [...notes].sort((a, b) => cmp(a.key, b.key))) {
    byKey.set(n.key, n.key);
    const t = normalizeNoteKey(n.title);
    if (!byTitle.has(t)) byTitle.set(t, n.key);
  }
  return (normalized) => byKey.get(normalized) ?? byTitle.get(normalized);
}

export function buildVaultGraph(notes: VaultNote[]): VaultGraph {
  const resolve = buildResolver(notes);
  const nodes = uniqSorted(notes.map((n) => n.key));
  const titles: Record<string, string> = {};
  const out = new Map<string, Set<string>>();
  const back = new Map<string, Set<string>>();
  const unres = new Map<string, Set<string>>();
  for (const k of nodes) {
    out.set(k, new Set());
    back.set(k, new Set());
    unres.set(k, new Set());
  }
  for (const n of notes) {
    titles[n.key] ??= n.title;
    for (const l of n.links) {
      const dest = resolve(l.normalized);
      if (dest === undefined) {
        unres.get(n.key)!.add(l.normalized);
      } else {
        out.get(n.key)!.add(dest);
        back.get(dest)!.add(n.key);
      }
    }
  }
  const toRecord = (m: Map<string, Set<string>>): Record<string, string[]> =>
    Object.fromEntries(nodes.map((k) => [k, uniqSorted(m.get(k)!)]));
  return { nodes, titles, outgoing: toRecord(out), backlinks: toRecord(back), unresolved: toRecord(unres) };
}

/**
 * Orphans: notes with no incoming links and no outgoing wiki-links at all (a link to a
 * missing note still counts as outgoing). Broken: unresolved (source, target) pairs.
 */
export function findOrphansAndBroken(graph: VaultGraph): OrphansAndBroken {
  const orphans = graph.nodes.filter(
    (k) =>
      graph.outgoing[k].length === 0 && graph.backlinks[k].length === 0 && graph.unresolved[k].length === 0,
  );
  const broken: BrokenLink[] = [];
  for (const k of graph.nodes) for (const t of graph.unresolved[k]) broken.push({ source: k, target: t });
  return { orphans, broken };
}

/**
 * Vault stats. `link_count` = distinct (source, target) wiki-link edges, resolved or not;
 * `broken_link_count` = distinct unresolved edges; `tag_counts` = number of notes per tag.
 */
export function summarizeVault(notes: VaultNote[], graph: VaultGraph = buildVaultGraph(notes)): VaultSummary {
  let resolved = 0;
  let broken = 0;
  for (const k of graph.nodes) {
    resolved += graph.outgoing[k].length;
    broken += graph.unresolved[k].length;
  }
  const counts = new Map<string, number>();
  for (const n of notes) for (const t of new Set(n.tags.map((x) => x.toLowerCase()))) counts.set(t, (counts.get(t) ?? 0) + 1);
  const tag_counts: Record<string, number> = {};
  for (const t of [...counts.keys()].sort(cmp)) tag_counts[t] = counts.get(t)!;
  return { note_count: graph.nodes.length, link_count: resolved + broken, broken_link_count: broken, tag_counts };
}
