// View layer: resolves engine-rendered wiki-links and formats CLI output. Pure.

import type { ParsedNote } from "./types.ts";
import type { Resolver, VaultIndex } from "./graph.ts";
import type { SearchHit } from "./search.ts";
import type { VaultStats } from "./stats.ts";

function unescapeAttr(s: string): string {
  return s.replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
}

function escapeHtml(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

/** URL of the rendered page for a vault path (`a/My Note.md` -> `a/My%20Note.html`). */
export function noteHref(path: string): string {
  return path.replace(/\.md$/i, "").split("/").map(encodeURIComponent).join("/") + ".html";
}

// Matches only markup produced by the Rust renderer: user text can never
// contain a literal `<a` because the engine escapes `<`.
const WIKILINK_RE = /<a class="wikilink" data-target="([^"]*)" href="([^"]*)">/g;

/**
 * Rewrites engine wiki-link anchors: resolved links point at the target's
 * page (keeping `#fragment`), unresolved ones get `class="wikilink broken"`.
 */
export function resolveHtmlLinks(html: string, resolve: Resolver): string {
  return html.replace(WIKILINK_RE, (_m, target: string, href: string) => {
    const path = resolve(unescapeAttr(target));
    if (path === null) return `<a class="wikilink broken" data-target="${target}" href="${href}">`;
    const rawHref = unescapeAttr(href);
    const hashPos = rawHref.indexOf("#", 1);
    const frag = hashPos === -1 ? "" : rawHref.slice(hashPos);
    return `<a class="wikilink" data-target="${target}" href="${escapeHtml(noteHref(path) + frag)}">`;
  });
}

/** Standalone HTML page for a note with a backlinks section. */
export function renderPage(note: ParsedNote, index: VaultIndex, resolve: Resolver, titles: Record<string, string> = {}): string {
  const backlinks = index.backlinks[note.path] ?? [];
  const items = backlinks
    .map((p) => `<li><a href="${escapeHtml(noteHref(p))}">${escapeHtml(titles[p] ?? p)}</a></li>`)
    .join("\n");
  return [
    "<!DOCTYPE html>",
    `<html><head><meta charset="utf-8"><title>${escapeHtml(note.title)}</title></head><body>`,
    `<article>\n${resolveHtmlLinks(note.html, resolve)}</article>`,
    `<aside><h2>Backlinks</h2>\n<ul>\n${items}${items ? "\n" : ""}</ul></aside>`,
    "</body></html>",
    "",
  ].join("\n");
}

export function formatBacklinks(note: ParsedNote, index: VaultIndex): string {
  const out = index.outgoing[note.path] ?? [];
  const back = index.backlinks[note.path] ?? [];
  const broken = index.broken.filter((b) => b.source === note.path);
  const lines = [`# ${note.title} (${note.path})`, `Backlinks (${back.length}):`, ...back.map((p) => `  <- ${p}`)];
  lines.push(`Outgoing (${out.length}):`, ...out.map((p) => `  -> ${p}`));
  if (broken.length) lines.push(`Broken (${broken.length}):`, ...broken.map((b) => `  x  [[${b.target}]] (line ${b.line})`));
  return lines.join("\n") + "\n";
}

export function formatSearch(hits: readonly SearchHit[]): string {
  if (hits.length === 0) return "No matches.\n";
  return hits.map((h, i) => `${i + 1}. ${h.title} (${h.path}) [title:${h.titleMatches} body:${h.bodyMatches}]\n   ${h.snippet}`).join("\n") + "\n";
}

export function formatStats(s: VaultStats, index: VaultIndex): string {
  const lines = [
    `Notes:        ${s.noteCount}`,
    `Links:        ${s.linkCount} (${s.resolvedLinkCount} resolved, ${s.brokenLinkCount} broken)`,
    `Edges:        ${s.edgeCount}`,
    `Orphans:      ${s.orphanCount}${index.orphans.length ? " - " + index.orphans.join(", ") : ""}`,
    `Tags:         ${s.tagCounts.map((t) => `#${t.tag}(${t.count})`).join(" ") || "-"}`,
  ];
  for (const b of index.broken) lines.push(`Broken link:  ${b.source}:${b.line} -> [[${b.target}]]`);
  return lines.join("\n") + "\n";
}
