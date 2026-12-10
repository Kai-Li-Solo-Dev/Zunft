//! Integration tests for the `notes-engine` binary over the sample vault.

use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, Stdio};

fn bin() -> Command {
    Command::new(env!("CARGO_BIN_EXE_notes-engine"))
}

fn vault() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../sample-vault")
}

fn run(args: &[&str]) -> String {
    let out = bin().args(args).output().unwrap();
    assert!(out.status.success(), "stderr: {}", String::from_utf8_lossy(&out.stderr));
    String::from_utf8(out.stdout).unwrap()
}

#[test]
fn parse_emits_all_notes_sorted() {
    let v = vault();
    let json = run(&["parse", v.to_str().unwrap()]);
    let paths = ["Home.md", "Ideas.md", "Orphan.md", "Rust Notes.md", "journal/2026-12-10.md", "projects/Project Alpha.md"];
    let mut last = 0;
    for p in paths {
        let idx = json.find(&format!("\"path\":\"{p}\"")).unwrap_or_else(|| panic!("missing {p}"));
        assert!(idx >= last, "{p} out of order");
        last = idx;
    }
    assert!(!json.contains("\"target\":\"Fake Link\""));
    assert!(!json.contains("\"faketag\""));
    assert!(json.contains("\"display\":\"my ideas\""));
}

#[test]
fn render_reads_stdin() {
    let mut child = bin().arg("render").stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all(b"# Hi & bye\n").unwrap();
    let out = child.wait_with_output().unwrap();
    assert_eq!(String::from_utf8(out.stdout).unwrap(), "<h1>Hi &amp; bye</h1>\n");
}

#[test]
fn rename_is_read_only_and_reports_changes() {
    let v = vault();
    let before = std::fs::read_to_string(v.join("Rust Notes.md")).unwrap();
    let json = run(&["rename", v.to_str().unwrap(), "Project Alpha", "Project Beta"]);
    assert!(json.contains("\"path\":\"Rust Notes.md\""));
    assert!(json.contains("[[Project Beta|Alpha]]"));
    assert!(json.contains("\"replacements\":2"));
    assert_eq!(before, std::fs::read_to_string(v.join("Rust Notes.md")).unwrap());
}

#[test]
fn bad_usage_fails() {
    let out = bin().arg("bogus").output().unwrap();
    assert!(!out.status.success());
    let v = vault();
    let out = bin().args(["rename", v.to_str().unwrap(), "a", "b]]"]).output().unwrap();
    assert!(!out.status.success());
}
