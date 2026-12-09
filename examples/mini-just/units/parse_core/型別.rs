#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Recipe {
    pub name: String,
    pub deps: Vec<String>,
    pub commands: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Justfile {
    pub vars: Vec<(String, String)>,
    pub recipes: Vec<Recipe>,
}
