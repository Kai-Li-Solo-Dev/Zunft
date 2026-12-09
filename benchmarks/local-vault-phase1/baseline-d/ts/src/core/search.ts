// Keyword and tag search over NoteRecords. Pure.

import type { NoteRecord } from "./types.ts";
import { byCodeUnit, normalizeTag } from "./normalize.ts";

export interface SearchOptions {
  /** Keep only notes carrying this tag (with or without `#`, any case). */
  readonly tag?: string;
  readonly limit?: number;
}

export interface SearchHit {
  readonly path: string;
  readonly title: string;
  /** How many distinct query tokens occur in the title. */
  readonly titleMatches: number;
  /** Total occurrences of query tokens in the body. */
  readonly bodyMatches: number;
  readonly snippet: string;
}

/** Lowercased word tokens (letters, digits, underscore), de-duplicated in order of appearance. */
export function tokenize(query: string): string[] {
  const found = query.toLowerCase().match(/[\p{L}\p{N}_]+/gu) ?? [];
  return [...new Set(found)];
}

function countOccurrences(haystack: string, needle: string): number {
  return haystack.split(needle).length - 1;
}

function snippetFor(body: string, tokens: readonly string[]): string {
  const lower = body.toLowerCase();
  let at = -1;
  let len = 0;
  for (const token of tokens) {
    const i = lower.indexOf(token);
    if (i >= 0 && (at < 0 || i < at)) {
      at = i;
      len = token.length;
    }
  }
  const center = at < 0 ? 0 : at;
  const from = Math.max(0, center - 40);
  const to = Math.min(body.length, center + len + 40);
  const fragment = body.slice(from, to).replace(/\s+/g, " ").trim();
  return `${from > 0 ? "…" : ""}${fragment}${to < body.length ? "…" : ""}`;
}

/**
 * Every token must occur (as a case-insensitive substring) in the title or the
 * body. Ranking: more query tokens in the title first, then more body
 * occurrences, then path (code-unit order) as the final tie-break.
 * An empty query with a tag returns every tagged note, ordered by path.
 */
export function search(
  notes: readonly NoteRecord[],
  query: string,
  opts: SearchOptions = {},
): SearchHit[] {
  const tokens = tokenize(query);
  const tag = opts.tag === undefined ? null : normalizeTag(opts.tag);
  if (tokens.length === 0 && tag === null) return [];

  const hits: SearchHit[] = [];
  for (const note of notes) {
    if (tag !== null && !note.tags.some((t) => normalizeTag(t) === tag)) continue;

    const titleLower = note.title.toLowerCase();
    const bodyLower = note.body.toLowerCase();
    let titleMatches = 0;
    let bodyMatches = 0;
    let everyTokenFound = true;
    for (const token of tokens) {
      const inTitle = titleLower.includes(token);
      const inBody = countOccurrences(bodyLower, token);
      if (inTitle) titleMatches += 1;
      if (!inTitle && inBody === 0) everyTokenFound = false;
      bodyMatches += inBody;
    }
    if (!everyTokenFound) continue;

    hits.push({
      path: note.path,
      title: note.title,
      titleMatches,
      bodyMatches,
      snippet: snippetFor(note.body, tokens),
    });
  }

  hits.sort(
    (a, b) =>
      b.titleMatches - a.titleMatches ||
      b.bodyMatches - a.bodyMatches ||
      byCodeUnit(a.path, b.path),
  );
  return opts.limit === undefined ? hits : hits.slice(0, opts.limit);
}
