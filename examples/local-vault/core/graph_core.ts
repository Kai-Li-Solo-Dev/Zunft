export interface ParsedNote {
  key: string;
  title: string;
  links: string[];
  tags: string[];
}

export interface VaultGraph {
  outgoing: Record<string, string[]>;
  backlinks: Record<string, string[]>;
}

export interface BrokenLink {
  source: string;
  target: string;
}

export interface VaultSummary {
  note_count: number;
  link_count: number;
  broken_link_count: number;
  orphan_count: number;
  tag_counts: Record<string, number>;
}

export function buildVaultGraph(notes: ParsedNote[]): VaultGraph {
  if (!Array.isArray(notes) || notes.length === 0) throw new Error("Invalid notes");
  const outgoing: Record<string, string[]> = {};
  const backSets: Record<string, Set<string>> = {};
  notes.forEach((n) => {
    const valid = [typeof n?.key === "string", Boolean(n?.key), typeof n?.title === "string", Boolean(n?.title), Array.isArray(n?.links), Array.isArray(n?.tags)].every(Boolean);
    if (!valid) throw new Error("Invalid note");
    outgoing[n.key] = [...new Set(n.links)].sort();
    backSets[n.key] = new Set();
  });
  Object.entries(outgoing).forEach(([src, targets]) => targets.forEach((t) => backSets[t]?.add(src)));
  const backlinks = Object.fromEntries(Object.entries(backSets).map(([k, s]) => [k, [...s].sort()]));
  return { outgoing, backlinks };
}

export function findOrphansAndBroken(notes: ParsedNote[], graph: VaultGraph): { orphans: string[]; broken: BrokenLink[] } {
  const keys = new Set(notes.map((note) => note.key));
  const orphans: string[] = [];
  const broken: BrokenLink[] = [];

  for (const note of notes) {
    const outgoing = graph.outgoing[note.key] ?? [];
    const backlinks = graph.backlinks[note.key] ?? [];

    if (outgoing.length === 0 && backlinks.length === 0) {
      orphans.push(note.key);
    }

    for (const target of outgoing) {
      if (!keys.has(target)) {
        broken.push({ source: note.key, target });
      }
    }
  }

  orphans.sort();
  broken.sort((a, b) => (a.source === b.source ? a.target.localeCompare(b.target) : a.source.localeCompare(b.source)));

  return { orphans, broken };
}

export function summarizeVault(notes: ParsedNote[], graph: VaultGraph): VaultSummary {
  const note_count = notes.length;
  let link_count = 0;
  for (const key of Object.keys(graph.outgoing)) {
    link_count += graph.outgoing[key].length;
  }
  const { orphans, broken } = findOrphansAndBroken(notes, graph);
  const broken_link_count = broken.length;
  const orphan_count = orphans.length;
  const tagCounts: Record<string, number> = {};
  for (const note of notes) {
    for (const tag of note.tags) {
      tagCounts[tag] = (tagCounts[tag] ?? 0) + 1;
    }
  }
  const tag_counts: Record<string, number> = {};
  for (const key of Object.keys(tagCounts).sort()) {
    tag_counts[key] = tagCounts[key];
  }
  return { note_count, link_count, broken_link_count, orphan_count, tag_counts };
}
