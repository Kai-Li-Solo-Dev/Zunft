import type { NoteRecord } from "../src/types.ts";
import { normalizeKey } from "../src/normalize.ts";

/** Build a NoteRecord the way Rust would (links given as raw targets). */
export function note(path: string, opts: { links?: string[]; tags?: string[]; body?: string } = {}): NoteRecord {
  const title = path.split("/").pop()!.replace(/\.md$/i, "");
  return {
    path,
    title,
    key: normalizeKey(path),
    titleKey: normalizeKey(title),
    body: opts.body ?? "",
    html: "",
    links: (opts.links ?? []).map((target, i) => ({ target, key: normalizeKey(target), heading: null, display: null, line: i + 1 })),
    tags: [...new Set((opts.tags ?? []).map((t) => t.toLowerCase()))].sort(),
  };
}
