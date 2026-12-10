use std::path::Path;

use notes_engine::note::build_note;
use notes_engine::vault::read_vault;

#[test]
fn sample_vault_is_read_and_parsed() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../sample-vault");
    let files = read_vault(&root).expect("sample vault readable");
    let paths: Vec<&str> = files.iter().map(|f| f.path.as_str()).collect();
    assert_eq!(
        paths,
        vec!["Index.md", "Meeting Notes.md", "Orphan Idea.md", "Project Alpha.md", "projects/Beta.md"]
    );
    let notes: Vec<_> = files.iter().map(|f| build_note(&f.path, &f.body)).collect();
    let index = notes.iter().find(|n| n.title == "Index").unwrap();
    let targets: Vec<&str> = index.links.iter().map(|l| l.target.as_str()).collect();
    assert_eq!(targets, vec!["Project Alpha", "beta", "Meeting Notes", "Missing Note"]);
    let alpha = notes.iter().find(|n| n.title == "Project Alpha").unwrap();
    assert_eq!(alpha.tags, vec!["alpha/status".to_string(), "project".to_string()]);
    assert_eq!(alpha.links.len(), 2);
    assert_eq!(alpha.html.matches("class=\"wikilink\"").count(), 2);
}
