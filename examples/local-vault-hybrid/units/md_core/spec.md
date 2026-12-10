# md_core

## Goal
- Pure Rust CommonMark subset renderer (`escape_html`, `render_inline`, `render_markdown`) with zero external crates.

## Requirements
1. `escape_html(input: &str) -> String`: Escape `&` -> `&amp;`, `<` -> `&lt;`, `>` -> `&gt;`, `"` -> `&quot;`.
2. `render_inline(text: &str) -> String`: Scan left-to-right; render inline code spans `` `code` `` -> `<code>escaped</code>` (never interpret markdown inside code spans); wiki-links `[[target]]` / `[[target|display]]` -> `<a class="wikilink" data-target="normalized_target">escaped_display</a>` (normalized target trims, strips case-insensitive `.md`, collapses whitespace, lowercases); standard links `[label](url)` -> `<a href="escaped_url">rendered_label</a>`; bold `**text**` -> `<strong>rendered</strong>`; italic `*text*` -> `<em>rendered</em>`; escape remaining plain text via `escape_html`.
3. `render_markdown(source: &str) -> String`: Render block-level Markdown joined by `\n`: fenced code blocks (`` ```lang `` ... `` ``` `` -> `<pre><code class="language-lang">escaped</code></pre>` or `<pre><code>escaped</code></pre>` when lang is empty), ATX headings strictly 1 to 6 `#` followed by space (`<h1>`..`<h6>`; 7+ `#` is a plain paragraph, never `<h7>`), unordered lists (`- ` or `* ` -> `<ul><li>...</li>\n...</ul>`), ordered lists (`1. `, `2. ` -> `<ol><li>...</li>\n...</ol>`), and paragraphs (`<p>...</p>`).

## Scope & Boundaries
- Pure Rust stdlib only; no external crates and no file I/O.
