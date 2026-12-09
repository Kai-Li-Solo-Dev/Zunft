#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WikiLink {
    pub target: String,
    pub normalized: String,
    pub display: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NoteMeta {
    pub links: Vec<WikiLink>,
    pub tags: Vec<String>,
}
