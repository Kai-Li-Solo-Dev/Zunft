# md_core Specification

## Goal
- Provide a pure, deterministic Rust CommonMark-subset Markdown-to-HTML renderer for `local-vault`.

## Requirements
1. **`escape_html(input: &str) -> String`**: Escape `&` -> `&amp;`, `<` -> `&lt;`, `>` -> `&gt;`, `"` -> `&quot;` in a single pass.
2. **`render_inline(text: &str) -> String`**: Render inline Markdown left-to-right with HTML escaping on plain text via `escape_html`:
   - Inline code `` `code` `` -> `<code>escaped</code>` (never parses `*`, `[`, or `[[` inside code spans).
   - Wiki-links `[[target|display]]` or `[[target]]` -> `<a class="wikilink" data-target="normalized_target">escaped_display</a>` where `normalized_target` is trimmed lowercase target and `display` defaults to trimmed target if no `|`.
   - Standard links `[label](url)` -> `<a href="escaped_url">rendered_label</a>`.
   - Bold `**text**` -> `<strong>rendered</strong>`.
   - Italic `*text*` -> `<em>rendered</em>`.
   - Plain characters escaped via `escape_html`.
3. **`render_markdown(source: &str) -> String`**: Block-level state machine over `source.lines()`:
   - Fenced code blocks starting with `` ``` `` (optional language tag `lang`): emit `<pre><code class="language-lang">` (or `<pre><code>` if no lang), HTML-escape every body line with `escape_html` + `\n`, close with `</code></pre>` on closing `` ``` `` or EOF.
   - ATX headings (`# ` through `###### `, 1..=6 `#` followed by space): emit `<hN>render_inline(rest)</hN>`.
   - Unordered list items (`- ` or `* `): group consecutive items into `<ul>\n<li>...</li>\n</ul>`.
   - Ordered list items (`<digits>. `): group consecutive items into `<ol>\n<li>...</li>\n</ol>`.
   - Blank lines separate blocks; consecutive plain lines form `<p>...</p>` (joined by `\n`, rendered with `render_inline`).
   - Join emitted blocks with `\n`.

## Scope & Boundaries
- Rust 2021 standard library only (`std`), zero external crates, zero unsafe, no unwrap or expect panics.
- Zero disk/network I/O.
