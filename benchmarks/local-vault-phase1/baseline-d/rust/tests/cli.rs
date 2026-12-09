//! Integration test: runs the real binary against the sample vault.

use std::path::Path;
use std::process::Command;

fn sample_vault() -> String {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../sample-vault")
        .to_string_lossy()
        .into_owned()
}

#[test]
fn index_command_emits_all_sample_notes() {
    let out = Command::new(env!("CARGO_BIN_EXE_notes-engine"))
        .args(["index", &sample_vault()])
        .output()
        .expect("binary runs");
    assert!(out.status.success(), "stderr: {}", String::from_utf8_lossy(&out.stderr));
    let json = String::from_utf8(out.stdout).unwrap();
    assert!(json.starts_with("{\"version\":1,\"notes\":["));
    assert_eq!(json.matches("\"path\":").count(), 7, "hidden dir and .txt must be skipped");
    assert!(json.contains("\"path\":\"daily/2026-12-01.md\""));
    assert!(!json.contains("Should be skipped"));
}

#[test]
fn rename_body_command_round_trips_through_stdin() {
    use std::io::Write;
    let mut child = Command::new(env!("CARGO_BIN_EXE_notes-engine"))
        .args(["rename-body", "Alpha", "Alpha Prime"])
        .stdin(std::process::Stdio::piped())
        .stdout(std::process::Stdio::piped())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(b"[[Alpha|a]] `[[Alpha]]`")
        .unwrap();
    let out = child.wait_with_output().unwrap();
    let json = String::from_utf8(out.stdout).unwrap();
    assert_eq!(
        json,
        "{\"body\":\"[[Alpha Prime|a]] `[[Alpha]]`\",\"replacements\":1}\n"
    );
}

#[test]
fn bad_usage_exits_with_code_two() {
    let out = Command::new(env!("CARGO_BIN_EXE_notes-engine"))
        .arg("nonsense")
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
}
