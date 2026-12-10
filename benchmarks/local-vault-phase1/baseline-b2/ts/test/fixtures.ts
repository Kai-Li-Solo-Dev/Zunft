// Hand-built ParsedNote fixtures so TS unit tests do not need the Rust binary.
import type { ParsedNote, WikiLink } from "../src/types.ts";
import { normalizeTitle } from "../src/normalize.ts";

export function link(target: string, display: string | null = null, line = 1): WikiLink {
  return { target, normalized: normalizeTitle(target), fragment: null, display, line };
}

export function note(path: string, body: string, links: WikiLink[] = [], tags: string[] = []): ParsedNote {
  const title = path.split("/").pop()!.replace(/\.md$/i, "");
  return {
    path,
    title,
    normalizedPath: normalizeTitle(path),
    normalizedTitle: normalizeTitle(title),
    body,
    html: "",
    links,
    tags: [...new Set(tags.map((t) => t.toLowerCase()))].sort(),
  };
}
