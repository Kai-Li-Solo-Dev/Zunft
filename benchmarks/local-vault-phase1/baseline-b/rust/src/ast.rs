//! Document model shared by the renderer, the extractor and the rename refactoring.
//!
//! Every wiki-link and tag carries byte spans into the *original* source so
//! that refactorings can rewrite the text surgically without re-serialising
//! the whole document.

/// Half-open byte range `[start, end)` into the original source text.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Span {
    pub start: usize,
    pub end: usize,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Block {
    Heading { level: u8, content: Vec<Inline> },
    Paragraph(Vec<Inline>),
    CodeBlock { lang: Option<String>, body: String },
    List { ordered: bool, start: u64, tight: bool, items: Vec<Vec<Block>> },
    ThematicBreak,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Inline {
    Text(String),
    Code(String),
    Strong(Vec<Inline>),
    Emph(Vec<Inline>),
    Link { url: String, children: Vec<Inline> },
    WikiLink(WikiLink),
    Tag(Tag),
    SoftBreak,
}

#[derive(Debug, Clone, PartialEq)]
pub struct WikiLink {
    /// Note part of the target as written (trimmed), without `#heading`. May be
    /// empty for same-note heading links such as `[[#Section]]`.
    pub target: String,
    /// Optional `#heading` suffix (without the `#`).
    pub heading: Option<String>,
    /// Optional alias after `|` (trimmed, `None` when absent or empty).
    pub display: Option<String>,
    /// Raw text between `[[` and `|`/`]]`, trimmed (target + `#heading`).
    pub raw_target: String,
    /// Span of the whole `[[...]]` construct.
    pub span: Span,
    /// Span of the note part of the target (what a rename rewrites).
    pub target_span: Span,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Tag {
    /// Tag name as written, without the leading `#`.
    pub name: String,
    pub span: Span,
}
