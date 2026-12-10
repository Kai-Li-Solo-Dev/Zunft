//! notes_engine: a zero-dependency Markdown and wiki-link engine.
//!
//! Every public function here is pure (string in, value out). Disk access
//! lives only in the `notes-engine` binary (`main.rs`).

pub mod json;
pub mod links;
pub mod markdown;
pub mod note;
pub mod rename;
pub mod scan;

pub use links::{extract_tags, extract_wikilinks, normalize_title, WikiLink};
pub use markdown::{escape_html, render_html, render_inline};
pub use note::{parse_note, rename_to_json, title_from_path, vault_to_json, ParsedNote};
pub use rename::{rename_in_notes, rename_links, validate_title, RenameChange, RenameError};
