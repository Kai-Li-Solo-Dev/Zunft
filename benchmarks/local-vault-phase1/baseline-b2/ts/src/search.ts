// Full-text and tag search. Pure: operates only on ParsedNote values.

import type { ParsedNote } from "./types.ts";
import { cmp } from "./normalize.ts";

export interface ParsedQuery {
  /** Lowercase keyword terms (AND semantics). */
  terms: string[];
  /** Lowercase tag filters without `#` (AND semantics). */
  tags: string[];
}

export interface SearchOptions {
  /** Extra tag filters (with or without leading `#`). */
  tags?: string[];
  /** Maximum number of hits (default: unlimited). */
  limit?: number;
}

export interface SearchHit {
  path: string;
  title: string;
  /** Number of distinct query terms found in the title. */
  titleMatches: number;
  /** Total occurrences of query terms in the body. */
  bodyMatches: number;
  /** Ranking score (title hits dominate body hits). */
  score: number;
  snippet: string;
}

/** Splits a query into keyword terms and `#tag` filters. */
export function parseQuery(query: string): ParsedQuery {
  const terms: string[] = [];
  const tags: string[] = [];
  for (const tok of query.toLowerCase().split(/\s+/).filter(Boolean)) {
    if (tok.startsWith("#") && tok.length > 1) tags.push(tok.slice(1));
    else terms.push(tok);
  }
  return { terms: [...new Set(terms)], tags: [...new Set(tags)] };
}

/** True if the note has `tag` or a nested tag below it (`project` matches `project/x`). */
export function hasTag(note: ParsedNote, tag: string): boolean {
  const t = tag.replace(/^#/, "").toLowerCase();
  return note.tags.some((nt) => nt === t || nt.startsWith(t + "/"));
}

/** Notes carrying `tag` (or a nested tag), sorted by title then path. */
export function filterByTag(notes: readonly ParsedNote[], tag: string): ParsedNote[] {
  return notes.filter((n) => hasTag(n, tag)).sort((a, b) => cmp(a.title.toLowerCase(), b.title.toLowerCase()) || cmp(a.path, b.path));
}

function countOccurrences(haystack: string, needle: string): number {
  let count = 0;
  for (let i = haystack.indexOf(needle); i !== -1; i = haystack.indexOf(needle, i + needle.length)) count++;
  return count;
}

function makeSnippet(body: string, terms: string[], radius = 40): string {
  const lower = body.toLowerCase();
  let pos = -1;
  for (const t of terms) {
    const p = lower.indexOf(t);
    if (p !== -1 && (pos === -1 || p < pos)) pos = p;
  }
  const flat = (s: string) => s.replace(/\s+/g, " ").trim();
  if (pos === -1) return flat(body).slice(0, radius * 2);
  const start = Math.max(0, pos - radius);
  const end = Math.min(body.length, pos + radius);
  return (start > 0 ? "…" : "") + flat(body.slice(start, end)) + (end < body.length ? "…" : "");
}

/**
 * Case-insensitive search. Every term must occur (as a substring) in the title
 * or the body, and every tag filter must match. Ranking: more title matches
 * first, then more body occurrences, then title, then path (deterministic).
 * A query with only tags lists all notes carrying those tags.
 */
export function search(notes: readonly ParsedNote[], query: string, options: SearchOptions = {}): SearchHit[] {
  const q = parseQuery(query);
  const tags = [...q.tags, ...(options.tags ?? []).map((t) => t.replace(/^#/, "").toLowerCase())];
  if (q.terms.length === 0 && tags.length === 0) return [];
  const hits: SearchHit[] = [];
  for (const n of notes) {
    if (!tags.every((t) => hasTag(n, t))) continue;
    const title = n.title.toLowerCase();
    const body = n.body.toLowerCase();
    let titleMatches = 0;
    let bodyMatches = 0;
    let ok = true;
    for (const term of q.terms) {
      const inTitle = title.includes(term);
      const inBody = countOccurrences(body, term);
      if (!inTitle && inBody === 0) {
        ok = false;
        break;
      }
      if (inTitle) titleMatches++;
      bodyMatches += inBody;
    }
    if (!ok) continue;
    hits.push({
      path: n.path,
      title: n.title,
      titleMatches,
      bodyMatches,
      score: titleMatches * 1000 + Math.min(bodyMatches, 999),
      snippet: makeSnippet(n.body, q.terms),
    });
  }
  hits.sort(
    (a, b) =>
      b.titleMatches - a.titleMatches ||
      b.bodyMatches - a.bodyMatches ||
      cmp(a.title.toLowerCase(), b.title.toLowerCase()) ||
      cmp(a.path, b.path),
  );
  return options.limit !== undefined ? hits.slice(0, options.limit) : hits;
}
