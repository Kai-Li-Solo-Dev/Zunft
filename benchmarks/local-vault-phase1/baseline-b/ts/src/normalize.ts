// Mirrors rust/src/normalize.rs exactly so TS lookups agree with Rust keys.

/** Lookup key for note titles, paths and wiki-link targets (case-insensitive). */
export function normalizeKey(input: string): string {
  let s = input.trim().replace(/\\/g, "/");
  for (;;) {
    if (s.startsWith("./")) s = s.slice(2);
    else if (s.startsWith("/")) s = s.slice(1);
    else break;
  }
  if (s.length >= 3 && s.slice(-3).toLowerCase() === ".md") s = s.slice(0, -3);
  return s
    .split("/")
    .map((seg) => seg.split(/\s+/).filter(Boolean).join(" "))
    .join("/")
    .toLowerCase();
}

/** Deterministic, locale-independent string comparison (UTF-16 code units). */
export function compareStrings(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}
