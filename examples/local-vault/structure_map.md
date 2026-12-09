# local-vault Structure Map

## 1. Reference Structure
- Peer Reference: **`pulldown-cmark`** (Rust CommonMark parser: decoupled block state machine, inline scanner, and HTML escaper) + **Obsidian Vault Index** (normalized note keys, bidirectional link graph, backlink index, and code-safe rename refactoring).
- Layering observed:
  1. `md_core` (Rust): decouples HTML escaping (`escape_html`), inline formatting (`render_inline`: code spans, `[[wikilinks]]`, `[links](url)`, `**bold**`, `*italic*`), and block-level state machine (`render_markdown`: ATX headings, fenced code blocks, unordered/ordered lists, paragraphs).
  2. `link_core` (Rust): code-aware scanner that ignores fenced code blocks and inline code spans while extracting `[[target]]` / `[[target|alias]]` + `#tag` tokens and safely rewriting renamed wiki-links.
  3. `graph_core` (TypeScript): pure in-memory vault graph computing deduplicated sorted outgoing links, backlinks, orphan notes, broken links, and vault stats.
  4. `search_core` (TypeScript): pure case-insensitive keyword search (title matches ranked ahead of body matches) and `#tag` filter.
  5. Thin Local-First Vault Shell: reads `.md` files from a folder -> Rust (`md_core` + `link_core`) -> JSON -> TypeScript (`graph_core` + `search_core`).

## 2. Current Structure
- Fresh Rust + TypeScript product initialized under `examples/local-vault/`; no core implementation code exists yet.

## 3. Target Structure
- **Unit 1 (`units/md_core`, Rust)**: `escape_html`, `render_inline`, `render_markdown`.
- **Unit 2 (`units/link_core`, Rust)**: `normalize_note_key`, `extract_links_and_tags`, `rewrite_renamed_links`.
- **Unit 3 (`units/graph_core`, TypeScript)**: `buildVaultGraph`, `findOrphansAndBroken`, `summarizeVault`.
- **Unit 4 (`units/search_core`, TypeScript)**: `searchNotes`, `filterByTag`.
- **Seam Dry-Run (1 real input end-to-end)**:
  - Vault has 2 notes:
    - `"Home"` (`Home.md`): `"# Home\nSee [[Project Alpha|Alpha]] #index\n```\n[[Ignored]] #nope\n```"`
    - `"Project Alpha"` (`Project Alpha.md`): `"# Project Alpha\nDetails & **bold**"`
  - Rust `md_core::render_markdown` on `"Home"` -> `"<h1>Home</h1>\n<p>See <a class=\"wikilink\" data-target=\"project alpha\">Alpha</a> #index</p>\n<pre><code>[[Ignored]] #nope\n</code></pre>"`.
  - Rust `link_core::extract_links_and_tags` on `"Home"` -> `links: [WikiLink { target: "Project Alpha", normalized: "project alpha", display: "Alpha" }]`, `tags: ["index"]` (ignores `[[Ignored]]` and `#nope` inside fenced code!).
  - Rust `link_core::rewrite_renamed_links` renaming `"Project Alpha"` -> `"Beta"` on `"Home"` -> rewrites `[[Project Alpha|Alpha]]` to `[[Beta|Alpha]]` while leaving `[[Ignored]]` untouched.
  - TypeScript `graph_core::buildVaultGraph` -> `"project alpha"` has backlink `"home"`; `findOrphansAndBroken` -> `orphans: []`, `broken: []`; `summarizeVault` -> `note_count: 2, link_count: 1, broken_link_count: 0, tag_counts: { index: 1 }`.
  - TypeScript `search_core::searchNotes(notes, "alpha")` -> returns `"Project Alpha"` (title match) ranked before `"Home"` (body match).

## 4. Units
1. `md_core` (lang: rust | deps: none): Pure Rust CommonMark subset HTML escaper, inline renderer, and block renderer
2. `link_core` (lang: rust | deps: none): Pure Rust code-aware wiki-link & tag extractor and safe rename rewriter
3. `graph_core` (lang: typescript | deps: none): Pure TypeScript vault link graph, backlinks, orphan/broken detector, and summary
4. `search_core` (lang: typescript | deps: none): Pure TypeScript ranked full-text search and tag filter
