//! `vault_core` — pure Markdown & wiki-link engine for a local-first notes vault.
//!
//! All public functions operate on strings; disk I/O lives only in `main.rs`.
//!
//! * [`render_html`] — CommonMark-subset Markdown to HTML.
//! * [`extract`] / [`extract_wikilinks`] / [`extract_tags`] — wiki-links and tags
//!   (never from fenced code or inline code).
//! * [`rename_wikilinks`] / [`plan_rename`] — safe rename refactoring.
//! * [`analyze_vault`] + [`vault_to_json`] — the JSON contract consumed by TypeScript.

pub mod ast;
pub mod block;
mod inline;
pub mod extract;
pub mod json;
pub mod normalize;
pub mod rename;
pub mod render;
pub mod vault;

pub use block::{parse_document, Document};
pub use extract::{extract, extract_tags, extract_wikilinks, Extracted, ExtractedLink};
pub use normalize::{normalize_key, title_from_path};
pub use rename::{rename_wikilinks, rename_wikilinks_many, RenameError, RenameOutcome};
pub use render::{escape_html, render_html};
pub use vault::{analyze_note, analyze_vault, plan_rename, vault_to_json, NoteInput, NoteRecord, RenamePlan};
