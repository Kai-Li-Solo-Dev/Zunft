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
  if (!Array.isArray(notes)) {
    throw new Error("notes must be an array");
  }
  if (typeof query !== "string") {
    throw new Error("query must be a string");
  }

  const tokens = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (tokens.length === 0) {
    return [];
  }

  const hits: SearchHit[] = [];

  for (const note of notes) {
    const t = note.title.toLowerCase();
    const b = note.body.toLowerCase();
    const scores = tokens.map((tok) => Number(t.includes(tok)) * 10 + Number(b.includes(tok)));

    if (scores.every((s) => s > 0)) {
      hits.push({
        key: note.key,
        title: note.title,
        score: scores.reduce((a, c) => a + c, 0),
      });
    }
  }

  return hits.sort((a, b) => (b.score - a.score) || (Number(a.key > b.key) - Number(a.key < b.key)));
}

export function filterByTag(notes: SearchableNote[], tag: string): SearchableNote[] {
    if (!Array.isArray(notes)) {
        throw new Error("notes must be an array");
    }
    if (typeof tag !== "string") {
        throw new Error("tag must be a string");
    }
    let normalized = tag.trim();
    if (normalized.startsWith("#")) {
        normalized = normalized.slice(1);
    }
    normalized = normalized.toLowerCase();
    if (normalized.length === 0) {
        return [];
    }
    const result = notes.filter(note => note.tags.some(t => t.toLowerCase() === normalized));
    result.sort((a, b) => {
        if (a.key < b.key) return -1;
        if (a.key > b.key) return 1;
        return 0;
    });
    return result;
}
