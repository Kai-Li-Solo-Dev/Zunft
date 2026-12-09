# `semver-check` — Rust SemVer Caret Range Matcher (Zunft Example)

Built end-to-end through Zunft's **Rust** `KP1 -> KP4` pipeline (**All-Cloud, 0 GPU**, referencing [`dtolnay/semver`](https://github.com/dtolnay/semver) in `structure_map.md`).

- **Verified Core (`core/semver_core.rs`)**: 3/3 functions (`satisfies_caret`, `parse_semver`, `pick_latest_matching`) written by the blind Code Builder inside `bwrap` (`rustc` verification) and assembled by `zunft build` — **zero hand-edited lines**.

## Run Locally (Zero External Crates)

```bash
# Run tests
rustc --edition 2021 --test examples/semver-check/main.rs -o /tmp/test_semver_check
/tmp/test_semver_check

# Run CLI
rustc --edition 2021 examples/semver-check/main.rs -o /tmp/semver_check
/tmp/semver_check 1.2.0 1.0.0 1.4.2 1.9.1 2.0.0
```
