//! Integration tests for the `vault-core` binary (disk I/O layer).

use std::fs;
use std::path::PathBuf;
use std::process::Command;

fn bin() -> Command {
    Command::new(env!("CARGO_BIN_EXE_vault-core"))
}

fn temp_vault(name: &str) -> PathBuf {
    let dir = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(name);
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(dir.join("Sub")).unwrap();
    fs::create_dir_all(dir.join(".obsidian")).unwrap();
    fs::write(dir.join("A.md"), "# A\nLink to [[b]] and [[Sub/C|see c]] #x\n```\n[[B]]\n```\n").unwrap();
    fs::write(dir.join("Sub/C.md"), "Back to [[A]]. `[[A]]`").unwrap();
    fs::write(dir.join("b.md"), "plain").unwrap();
    fs::write(dir.join(".obsidian/ignored.md"), "[[A]]").unwrap();
    fs::write(dir.join("notes.txt"), "[[A]]").unwrap();
    dir
}

#[test]
fn parse_outputs_sorted_json_for_md_files_only() {
    let dir = temp_vault("parse");
    let out = bin().arg("parse").arg(&dir).output().unwrap();
    assert!(out.status.success());
    let s = String::from_utf8(out.stdout).unwrap();
    assert!(s.starts_with("{\"version\":1,\"notes\":[{\"path\":\"A.md\""), "{s}");
    let a = s.find("\"path\":\"A.md\"").unwrap();
    let c = s.find("\"path\":\"Sub/C.md\"").unwrap();
    let b = s.find("\"path\":\"b.md\"").unwrap();
    assert!(a < c && c < b, "paths sorted bytewise");
    assert!(!s.contains("ignored"));
    assert_eq!(s.matches("\"target\":").count(), 3, "code-block link excluded: {s}");
}

#[test]
fn rename_rewrites_and_moves_file() {
    let dir = temp_vault("rename");
    let dry = bin().args(["rename", dir.to_str().unwrap(), "A", "Alpha", "--dry-run"]).output().unwrap();
    assert!(dry.status.success());
    assert!(dir.join("A.md").exists(), "dry run must not touch disk");

    let out = bin().args(["rename", dir.to_str().unwrap(), "A", "Alpha"]).output().unwrap();
    assert!(out.status.success(), "{}", String::from_utf8_lossy(&out.stderr));
    let s = String::from_utf8(out.stdout).unwrap();
    assert!(s.contains("\"renamed\":{\"from\":\"A.md\",\"to\":\"Alpha.md\"}"), "{s}");
    assert!(!dir.join("A.md").exists());
    assert_eq!(fs::read_to_string(dir.join("Sub/C.md")).unwrap(), "Back to [[Alpha]]. `[[A]]`");
}

#[test]
fn render_reads_stdin_and_bad_usage_fails() {
    use std::io::Write;
    let mut child = bin().arg("render").stdin(std::process::Stdio::piped()).stdout(std::process::Stdio::piped()).spawn().unwrap();
    child.stdin.take().unwrap().write_all(b"# Hi & bye").unwrap();
    let out = child.wait_with_output().unwrap();
    assert_eq!(String::from_utf8(out.stdout).unwrap(), "<h1>Hi &amp; bye</h1>\n");
    let bad = bin().arg("bogus").output().unwrap();
    assert_eq!(bad.status.code(), Some(2));
}
