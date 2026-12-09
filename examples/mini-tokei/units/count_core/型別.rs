#[derive(Debug, PartialEq)]
pub enum LineKind {
    Blank,
    Comment,
    Code,
}

#[derive(Debug, PartialEq)]
pub struct LangSyntax {
    pub name: String,
    pub line_comment: String,
    pub block_start: String,
    pub block_end: String,
    pub nested: bool,
}

#[derive(Debug, PartialEq)]
pub struct FileStats {
    pub blanks: usize,
    pub comments: usize,
    pub code: usize,
    pub lines: usize,
}
