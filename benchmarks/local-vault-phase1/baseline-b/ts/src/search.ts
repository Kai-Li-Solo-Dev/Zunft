// Full-text and tag search over parsed notes. Pure.

import type { NoteRecord } from "./types.ts";
import { compareStrings } from "./normalize.ts";

export interface ParsedQuery {
  /** Lowercased search terms (quoted phrases kept as one term). */
  terms: string[];
  /** Lowercased tag filters without '#'. */
  tags: string[];
}

export interface SearchOptions {
  /** Extra tag filters (with or without '#'); combined with tags in the query. */
  tags?: string[];
  /** Maximum number of hits (default: unlimited). */
  limit?: number;
}

export interface SearchHit {
  path: string;
  title: string;
  /** Ranking score; any title match outranks every body-only match. */
  score: number;
  /** Terms found in the title. */
  titleMatches: string[];
  /** Total occurrences of all terms in the body. */
  bodyMatches: number;
  /** Body excerpt around the first match ('' when no body match). */
  snippet: string;
}

/**
 * Parse a query string. Whitespace separates terms, `"..."` groups a phrase,
 * and tokens starting with `#` are tag filters: `alpha "release plan" #project`.
 */
export function parseQuery(query: string): ParsedQuery {
  const terms: string[] = [];
  const tags: string[] = [];
  const re = /"([^"]*)"|(\S+)/g;
  for (let m = re.exec(query); m !== null; m = re.exec(query)) {
    if (m[1] !== undefined) {
      const phrase = m[1].trim().toLowerCase();
      if (phrase) terms.push(phrase);
      continue;
    }
    const tok = m[2];
    if (tok.startsWith("#") && tok.length > 1) tags.push(normalizeTag(tok));
    else terms.push(tok.toLowerCase());
  }
  return { terms: unique(terms), tags: unique(tags) };
}

export function normalizeTag(tag: string): string {
  return tag.trim().replace(/^#/, "").toLowerCase();
}

/** True if the note has `tag` or a nested child of it (`project` matches `project/alpha`). */
export function hasTag(note: NoteRecord, tag: string): boolean {
  const t = normalizeTag(tag);
  return note.tags.some((nt) => nt === t || nt.startsWith(t + "/"));
}

/** Notes carrying `tag` (or a nested child tag), sorted by path. */
export function filterByTag(notes: readonly NoteRecord[], tag: string): NoteRecord[] {
  return notes.filter((n) => hasTag(n, tag)).sort((a, b) => compareStrings(a.path, b.path));
}

function unique(xs: string[]): string[] {
  return [...new Set(xs)];
}

function countOccurrences(haystack: string, needle: string): number {
  let count = 0;
  for (let i = haystack.indexOf(needle); i !== -1; i = haystack.indexOf(needle, i + needle.length)) count++;
  return count;
}

function makeSnippet(body: string, lowerBody: string, terms: string[], radius = 40): string {
  let first = -1;
  let len = 0;
  for (const t of terms) {
    const i = lowerBody.indexOf(t);
    if (i !== -1 && (first === -1 || i < first)) {
      first = i;
      len = t.length;
    }
  }
  if (first === -1) return "";
  const start = Math.max(0, first - radius);
  const end = Math.min(body.length, first + len + radius);
  const text = body.slice(start, end).replace(/\s+/g, " ").trim();
  return (start > 0 ? "…" : "") + text + (end < body.length ? "…" : "");
}

/**
 * Search notes. Every term must occur (case-insensitive substring) in the title
 * or body, and every tag filter must match. Ranking:
 *   score = 1000 * [any term in title] + 500 * [title equals whole query]
 *         + 100 * (#terms in title) + min(body occurrences, 99)
 * Ties are broken by lowercased title, then path (code-unit order).
 * A query with only tag filters returns all matching notes with score 0.
 */
export function search(notes: readonly NoteRecord[], query: string, options: SearchOptions = {}): SearchHit[] {
  const parsed = parseQuery(query);
  const tags = unique([...parsed.tags, ...(options.tags ?? []).map(normalizeTag).filter(Boolean)]);
  const { terms } = parsed;
  if (terms.length === 0 && tags.length === 0) return [];
  const whole = terms.join(" ");

  const hits: SearchHit[] = [];
  for (const note of notes) {
    if (!tags.every((t) => hasTag(note, t))) continue;
    const title = note.title.toLowerCase();
    const body = note.body.toLowerCase();
    const titleMatches = terms.filter((t) => title.includes(t));
    if (!terms.every((t) => titleMatches.includes(t) || body.includes(t))) continue;
    const bodyMatches = terms.reduce((sum, t) => sum + countOccurrences(body, t), 0);
    const score =
      (titleMatches.length > 0 ? 1000 : 0) +
      (terms.length > 0 && title === whole ? 500 : 0) +
      100 * titleMatches.length +
      Math.min(bodyMatches, 99);
    hits.push({
      path: note.path,
      title: note.title,
      score,
      titleMatches,
      bodyMatches,
      snippet: makeSnippet(note.body, body, terms),
    });
  }

  hits.sort(
    (a, b) =>
      b.score - a.score ||
      compareStrings(a.title.toLowerCase(), b.title.toLowerCase()) ||
      compareStrings(a.path, b.path),
  );
  return options.limit !== undefined ? hits.slice(0, Math.max(0, options.limit)) : hits;
}
