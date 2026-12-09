// Test fixtures: builds NoteRecords without going through Rust.

import type { LinkRef, NoteRecord } from "../src/core/types.ts";

export function link(target: string, line = 1): LinkRef {
  return { target, anchor: null, alias: null, line, start: 0, end: 0 };
}

export function note(
  path: string,
  opts: { links?: string[]; tags?: string[]; body?: string; title?: string } = {},
): NoteRecord {
  const title = opts.title ?? path.replace(/^.*\//, "").replace(/\.md$/, "");
  return {
    path,
    title,
    body: opts.body ?? `# ${title}\n`,
    html: "",
    links: (opts.links ?? []).map((t, i) => link(t, i + 1)),
    tags: opts.tags ?? [],
  };
}
