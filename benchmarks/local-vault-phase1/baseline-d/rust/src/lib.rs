//! notes-engine: pure Markdown/link core plus a thin vault reader.
//!
//! Pure modules (no I/O): `scan`, `markdown`, `links`, `rename`, `index`, `json`.
//! Disk access lives only in `vault`.

pub mod index;
pub mod json;
pub mod links;
pub mod markdown;
pub mod rename;
pub mod scan;
pub mod vault;
