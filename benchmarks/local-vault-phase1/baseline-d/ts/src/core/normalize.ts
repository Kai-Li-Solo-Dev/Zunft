// Pure string helpers shared by the graph, search, stats and rename code.

/**
 * Matching key for a note title or path: trims, turns backslashes into `/`,
 * drops a trailing `.md`, collapses whitespace and lowercases.
 * Mirrors `normalize_title` in the Rust crate.
 */
export function normalizeKey(s: string): string {
  let t = s.trim().replaceAll("\\", "/");
  if (/\.md$/i.test(t)) t = t.slice(0, -3);
  return t.split(/\s+/).filter((part) => part.length > 0).join(" ").toLowerCase();
}

/** Tag key: drops a leading `#` and lowercases. */
export function normalizeTag(tag: string): string {
  return tag.trim().replace(/^#/, "").toLowerCase();
}

/** Deterministic string order (UTF-16 code units, not locale-aware). */
export function byCodeUnit(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}
