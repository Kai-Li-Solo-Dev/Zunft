// HTML view layer: resolves wiki-links in Rust-rendered HTML and builds pages. Pure.

import { posix } from "node:path";
import type { NoteRecord, VaultGraph } from "./types.ts";
import type { Resolver } from "./graph.ts";
import type { VaultStats } from "./stats.ts";

export function escapeHtml(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function unescapeAttr(s: string): string {
  return s.replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
}

/** "Projects/Alpha Plan.md" -> "Projects/Alpha Plan.html" */
export function noteHtmlPath(notePath: string): string {
  return notePath.replace(/\.md$/i, "") + ".html";
}

/** Relative, URL-encoded href from one note's page to another's. */
export function relativeHref(fromNotePath: string, toNotePath: string): string {
  const rel = posix.relative(posix.dirname(noteHtmlPath(fromNotePath)), noteHtmlPath(toNotePath));
  return rel.split("/").map((seg) => (seg === ".." ? seg : encodeURIComponent(seg))).join("/");
}

const WIKILINK_RE = /<a class="wikilink" href="([^"]*)" data-target="([^"]*)">/g;

/**
 * Point every wiki-link anchor rendered by Rust at the resolved note page,
 * and mark unresolved ones with class "wikilink broken".
 */
export function linkWikiLinks(html: string, fromNotePath: string, resolve: Resolver): string {
  return html.replace(WIKILINK_RE, (whole, href: string, target: string) => {
    const key = unescapeAttr(target);
    if (key === "") return whole;
    const resolved = resolve(key);
    if (resolved === null) return `<a class="wikilink broken" href="${href}" data-target="${target}">`;
    const hash = href.indexOf("#");
    const anchor = hash === -1 ? "" : href.slice(hash);
    return `<a class="wikilink" href="${escapeHtml(relativeHref(fromNotePath, resolved) + anchor)}" data-target="${target}">`;
  });
}

const STYLE =
  "body{font:16px/1.55 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;color:#222}" +
  "a.wikilink.broken{color:#b00;text-decoration:underline dotted}.tag{color:#666;background:#f2f2f2;padding:0 .25em;border-radius:3px}" +
  "pre{background:#f6f6f6;padding:.75em;overflow:auto}aside{border-top:1px solid #ddd;margin-top:2rem;font-size:.9em}";

function page(title: string, body: string, rootPrefix: string): string {
  return (
    `<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>${escapeHtml(title)}</title>\n` +
    `<style>${STYLE}</style>\n</head>\n<body>\n<nav><a href="${rootPrefix}index.html">Index</a></nav>\n${body}</body>\n</html>\n`
  );
}

/** Full standalone HTML page for one note, with a backlinks section. */
export function renderNotePage(note: NoteRecord, graph: VaultGraph, resolve: Resolver, titles: Map<string, string>): string {
  const depth = note.path.split("/").length - 1;
  const rootPrefix = "../".repeat(depth);
  const back = graph.backlinks[note.path] ?? [];
  const backHtml =
    back.length === 0
      ? "<p>No backlinks.</p>\n"
      : "<ul>\n" +
        back
          .map((p) => `<li><a href="${escapeHtml(relativeHref(note.path, p))}">${escapeHtml(titles.get(p) ?? p)}</a></li>\n`)
          .join("") +
        "</ul>\n";
  const body =
    `<article>\n${linkWikiLinks(note.html, note.path, resolve)}</article>\n` +
    `<aside>\n<h2>Backlinks</h2>\n${backHtml}</aside>\n`;
  return page(note.title, body, rootPrefix);
}

/** Index page listing all notes, tags and vault stats. */
export function renderIndexPage(notes: readonly NoteRecord[], stats: VaultStats): string {
  const items = [...notes]
    .sort((a, b) => (a.path < b.path ? -1 : a.path > b.path ? 1 : 0))
    .map((n) => {
      const href = noteHtmlPath(n.path).split("/").map(encodeURIComponent).join("/");
      return `<li><a href="${escapeHtml(href)}">${escapeHtml(n.title)}</a> <small>${escapeHtml(n.path)}</small></li>\n`;
    })
    .join("");
  const tags = Object.entries(stats.tagCounts)
    .map(([t, c]) => `<li><span class="tag">#${escapeHtml(t)}</span> ${c}</li>\n`)
    .join("");
  const body =
    `<h1>Vault index</h1>\n<p>${stats.noteCount} notes, ${stats.linkCount} links, ` +
    `${stats.brokenLinkCount} broken, ${stats.orphanCount} orphans.</p>\n` +
    `<h2>Notes</h2>\n<ul>\n${items}</ul>\n<h2>Tags</h2>\n<ul>\n${tags}</ul>\n`;
  return page("Vault index", body, "");
}
