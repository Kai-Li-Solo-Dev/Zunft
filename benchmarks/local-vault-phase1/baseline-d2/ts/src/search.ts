// Keyword and tag search over NoteRecords. Pure.
import type { NoteRecord } from "./types.ts";
import { byPath, compareStrings } from "./graph.ts";

export interface SearchHit {
  path: string;
  title: string;
  score: number;
  /** True when every query token occurs in the title. */
  titleMatch: boolean;
}

export function tokenize(query: string): string[] {
  return query.toLowerCase().split(/\s+/).filter(Boolean);
}

/**
 * Case-insensitive substring search. A note matches only if every token occurs in
 * its title or body. Score: +10 per token in the title, +1 per token in the body.
 * Order: title-complete matches first, then score (desc), title (asc), path (asc).
 */
export function searchNotes(notes: NoteRecord[], query: string): SearchHit[] {
  const tokens = [...new Set(tokenize(query))];
  if (tokens.length === 0) return [];
  const hits: SearchHit[] = [];
  for (const note of notes) {
    const title = note.title.toLowerCase();
    const body = note.body.toLowerCase();
    let score = 0;
    let titleMatch = true;
    let matchedAll = true;
    for (const token of tokens) {
      const inTitle = title.includes(token);
      const inBody = body.includes(token);
      if (!inTitle && !inBody) {
        matchedAll = false;
        break;
      }
      if (inTitle) score += 10;
      else titleMatch = false;
      if (inBody) score += 1;
    }
    if (matchedAll) hits.push({ path: note.path, title: note.title, score, titleMatch });
  }
  hits.sort(
    (a, b) =>
      Number(b.titleMatch) - Number(a.titleMatch) ||
      b.score - a.score ||
      compareStrings(a.title, b.title) ||
      compareStrings(a.path, b.path),
  );
  return hits;
}

/** Strip a leading `#` and lowercase. */
export function normalizeTag(tag: string): string {
  return tag.trim().replace(/^#/, "").toLowerCase();
}

/** Notes carrying `tag` or a nested child (`project` matches `project/beta`). Sorted by path. */
export function filterByTag(notes: NoteRecord[], tag: string): NoteRecord[] {
  const wanted = normalizeTag(tag);
  if (wanted === "") return [];
  return notes
    .filter((n) => n.tags.some((t) => t === wanted || t.startsWith(wanted + "/")))
    .sort(byPath);
}
