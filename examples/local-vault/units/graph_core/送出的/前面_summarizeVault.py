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
