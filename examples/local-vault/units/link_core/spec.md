# link_core Specification

## Goal
- Provide a pure, deterministic Rust code-aware wiki-link & `#tag` extractor and safe rename rewriter for `local-vault`.

## Requirements
1. **`normalize_note_key(raw: &str) -> String`**: Trim surrounding whitespace, strip optional `.md` suffix (case-insensitive), collapse internal runs of whitespace to single spaces, and lowercase.
2. **`extract_links_and_tags(source: &str) -> NoteMeta`**: Scan `source` skipping fenced code blocks (lines starting with `` ``` ``) and inline code spans (`` `...` ``). Extract all `[[target]]` and `[[target|display]]` wiki-links (using `normalize_note_key` for `normalized`, trimmed target for `target`, trimmed display or target for `display`, skipping empty targets) and all `#tag` tokens (preceded by start-of-line or whitespace, tag chars ASCII alphanumeric, `_`, `-`, `/`, normalized to lowercase, deduplicated in sorted order). Return `NoteMeta { links, tags }`.
3. **`rewrite_renamed_links(source: &str, old_title: &str, new_title: &str) -> String`**: Using `normalize_note_key(old_title)` for case-insensitive matching, rewrite every `[[target]]` -> `[[new_title]]` and `[[target|alias]]` -> `[[new_title|alias]]` whose `normalize_note_key(target) == normalize_note_key(old_title)`, **strictly leaving fenced code blocks and inline code spans untouched** and preserving all other text and newlines verbatim.

## Scope & Boundaries
- Rust 2021 standard library only (`std`), zero external crates, zero unsafe, no unwrap or expect panics.
- Shared structs `WikiLink` and `NoteMeta` in `型別.rs`.
- Zero disk/network I/O.
