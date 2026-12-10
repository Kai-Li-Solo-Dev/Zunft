//! Pure Markdown / wiki-link core. Only `vault` touches the disk; everything
//! else works on in-memory strings so it can be reused for sync later.

pub mod inline;
pub mod json;
pub mod links;
pub mod markdown;
pub mod note;
pub mod protocol;
pub mod rename;
pub mod vault;
