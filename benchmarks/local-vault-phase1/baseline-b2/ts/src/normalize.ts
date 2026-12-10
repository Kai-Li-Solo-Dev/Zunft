// Mirror of Rust `normalize_title` so TS-side lookups match engine output.

/** Lowercases, trims, collapses whitespace, uses `/` separators, drops `.md`. */
export function normalizeTitle(s: string): string {
  let t = s.trim().replace(/\\/g, "/");
  if (t.length >= 3 && t.slice(-3).toLowerCase() === ".md") t = t.slice(0, -3);
  return t
    .split("/")
    .map((seg) => seg.trim().split(/\s+/).filter(Boolean).join(" "))
    .filter((seg) => seg.length > 0)
    .join("/")
    .toLowerCase();
}

/** Deterministic, locale-independent string comparison. */
export function cmp(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}
