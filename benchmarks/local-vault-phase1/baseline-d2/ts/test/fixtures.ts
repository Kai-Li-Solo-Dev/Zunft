import type { NoteRecord, WikiLink } from "../src/types.ts";
import { normalizeKey } from "../src/graph.ts";

/** Build a NoteRecord directly (no Rust involved) for pure-logic tests. */
export function note(path: string, opts: { links?: string[]; tags?: string[]; body?: string } = {}): NoteRecord {
  const title = path.replace(/^.*\//, "").replace(/\.md$/i, "");
  const links: WikiLink[] = (opts.links ?? []).map((target) => ({ target, display: target }));
  return {
    path,
    title,
    key: normalizeKey(title),
    body: opts.body ?? "",
    html: "",
    links,
    tags: opts.tags ?? [],
  };
}
