export interface SearchableNote {
  key: string;
  title: string;
  body: string;
  tags: string[];
}

export interface SearchHit {
  key: string;
  title: string;
  score: number;
}

export function searchNotes(notes: SearchableNote[], query: string): SearchHit[] {
  if (!Array.isArray(notes) || typeof query !== "string") throw new Error("invalid input");
  const tokens = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (tokens.length === 0) return [];
  const hits: SearchHit[] = [];
  for (const n of notes) {
    const t = n.title.toLowerCase();
    const b = n.body.toLowerCase();
    const perTok = tokens.map((tok) => Number(t.includes(tok)) * 10 + Number(b.includes(tok)));
    if (perTok.every((s) => s > 0)) {
      hits.push({ key: n.key, title: n.title, score: perTok.reduce((a, c) => a + c, 0) });
    }
  }
  return hits.sort((a, b) => (b.score - a.score) || a.key.localeCompare(b.key));
}

export function filterByTag(notes: SearchableNote[], tag: string): SearchableNote[] {
  if (!Array.isArray(notes) || typeof tag !== "string") {
    throw new Error("Invalid arguments");
  }

  let normalizedTag = tag.trim();
  if (normalizedTag.startsWith("#")) {
    normalizedTag = normalizedTag.slice(1);
  }
  normalizedTag = normalizedTag.toLowerCase();

  if (normalizedTag === "") {
    return [];
  }

  return notes
    .filter((note) => note.tags.map((t) => t.toLowerCase()).includes(normalizedTag))
    .map((note) => ({ ...note }))
    .sort((a, b) => (a.key < b.key ? -1 : a.key > b.key ? 1 : 0));
}
