// search_core: pure ranked full-text search and tag filter (no I/O, no dependencies).

export interface SearchableNote {
  path: string;
  title: string;
  key?: string;
  body: string;
  tags: string[];
}

export interface SearchHit {
  path: string;
  title: string;
  key?: string;
  /** number of query tokens found in the title */
  titleHits: number;
  /** total occurrences of query tokens in the body */
  bodyHits: number;
}

const cmp = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0);

function countOccurrences(hay: string, needle: string): number {
  let n = 0;
  for (let i = hay.indexOf(needle); i !== -1; i = hay.indexOf(needle, i + needle.length)) n++;
  return n;
}

function normTag(tag: string): string {
  return tag.trim().replace(/^#+/, "").toLowerCase();
}

function hasTag(note: SearchableNote, tag: string): boolean {
  const t = normTag(tag);
  return t !== "" && note.tags.some((x) => {
    const y = x.toLowerCase();
    return y === t || y.startsWith(t + "/"); // nested tags: #project matches #project/alpha
  });
}

/** Notes carrying `tag` (with or without `#`, case-insensitive, includes nested sub-tags), sorted by title then path. */
export function filterByTag<T extends SearchableNote>(notes: T[], tag: string): T[] {
  return notes
    .filter((n) => hasTag(n, tag))
    .sort((a, b) => cmp(a.title.toLowerCase(), b.title.toLowerCase()) || cmp(a.path, b.path));
}

/**
 * Case-insensitive keyword search. The query is split on whitespace; `#tag` tokens act
 * as tag filters, every other token must occur (substring) in the title or the body.
 * Ranking: title hits desc (title matches ahead of body matches), body hits desc,
 * then title asc, path asc.
 */
export function searchNotes(notes: SearchableNote[], query: string): SearchHit[] {
  const raw = query.toLowerCase().split(/\s+/).filter(Boolean);
  const tagFilters = raw.filter((t) => t.startsWith("#") && t.length > 1);
  const words = [...new Set(raw.filter((t) => !t.startsWith("#")))];
  if (words.length === 0 && tagFilters.length === 0) return [];
  const hits: SearchHit[] = [];
  for (const n of notes) {
    if (!tagFilters.every((t) => hasTag(n, t))) continue;
    const title = n.title.toLowerCase();
    const body = n.body.toLowerCase();
    let titleHits = 0;
    let bodyHits = 0;
    let ok = true;
    for (const w of words) {
      const inTitle = title.includes(w);
      const b = countOccurrences(body, w);
      if (!inTitle && b === 0) {
        ok = false;
        break;
      }
      if (inTitle) titleHits++;
      bodyHits += b;
    }
    if (ok) hits.push({ path: n.path, title: n.title, key: n.key, titleHits, bodyHits });
  }
  return hits.sort(
    (a, b) =>
      b.titleHits - a.titleHits ||
      b.bodyHits - a.bodyHits ||
      cmp(a.title.toLowerCase(), b.title.toLowerCase()) ||
      cmp(a.path, b.path),
  );
}
