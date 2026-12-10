# link_core

## Goal
- Pure Rust code-aware wiki-link/tag extractor and safe rename rewriter (`normalize_note_key`, `extract_links_and_tags`, `rewrite_renamed_links`).

## Requirements
1. `normalize_note_key(raw: &str) -> String`: Trim leading/trailing whitespace, strip case-insensitive `.md` suffix, collapse internal whitespace runs to a single space, and lowercase.
2. `extract_links_and_tags(source: &str) -> NoteMeta`: Ignore fenced code blocks (lines starting with `` ``` ``) and inline code spans (`` `...` ``); extract all `[[target]]` and `[[target|display]]` wiki-links (skipping empty targets, setting `normalized = normalize_note_key(target)` and `display = target` when no alias); extract `#tag` tokens preceded by start-of-line or whitespace (ASCII alphanumeric, `_`, `-`, `/`, lowercased, deduplicated and sorted); return `NoteMeta { links, tags }`.
3. `rewrite_renamed_links(source: &str, old_title: &str, new_title: &str) -> String`: Normalize `old_title`; rewrite every `[[target]]` -> `[[new_title]]` and `[[target|alias]]` -> `[[new_title|alias]]` whose normalized target equals normalized `old_title`; strictly leave fenced code blocks, inline code spans, and all other text/newlines untouched.

## Scope & Boundaries
- Pure Rust stdlib only; shared structs `WikiLink` and `NoteMeta` live in `型別.rs`.
