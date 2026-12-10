export function findOrphansAndBroken(notes: ParsedNote[], graph: VaultGraph): { orphans: string[]; broken: BrokenLink[] } {
    const keys = new Set(notes.map(n => n.key));
    const orphans: string[] = [];

    for (const note of notes) {
        const outgoing = graph.outgoing[note.key] ?? [];
        const backlinks = graph.backlinks[note.key] ?? [];
        if (outgoing.length === 0 && backlinks.length === 0) {
            orphans.push(note.key);
        }
    }
    orphans.sort();

    const seen = new Set<string>();
    const broken: BrokenLink[] = [];

    for (const note of notes) {
        for (const link of note.links) {
            if (!keys.has(link.normalized)) {
                const id = note.key + "\u0000" + link.normalized;
                if (!seen.has(id)) {
                    seen.add(id);
                    broken.push({ source: note.key, target: link.normalized });
                }
            }
        }
    }

    broken.sort((a, b) => {
        if (a.source < b.source) return -1;
        if (a.source > b.source) return 1;
        if (a.target < b.target) return -1;
        if (a.target > b.target) return 1;
        return 0;
    });

    return { orphans, broken };
}
