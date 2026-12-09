# semver_core Specification

## Goal
- Provide a pure, zero-crate, panic-free Rust core for `semver-check`, modeled after `dtolnay/semver`.

## Requirements
1. **`parse_semver(input: &str) -> Result<SemVer, String>`**: Trim whitespace from `input`. Split by `'.'` and require exactly 3 parts. Each part must be non-empty, consist only of ASCII digits, have no leading `'0'` when length > 1, and parse as `u64`. On any violation return an error with message `"invalid semver"`. Otherwise return `SemVer { major, minor, patch }`.
2. **`satisfies_caret(ver: &SemVer, min: &SemVer) -> bool`**: Return `false` if `ver < min`. Otherwise follow SemVer 2.0 caret (`^`) rules: if `min.major > 0`, return `ver.major == min.major`; else if `min.minor > 0`, return `ver.major == 0 && ver.minor == min.minor`; else return `ver == min`.
3. **`pick_latest_matching(versions: &[&str], caret_min: &str) -> Result<Option<SemVer>, String>`**: Parse `min = parse_semver(caret_min)?`. Iterate over `versions`, parse each with `parse_semver(raw)?`, keep those where `satisfies_caret(&v, &min)` is true, and track the maximum `SemVer`. Return the best match or none if no version matches.

## Scope & Boundaries
- Pure Rust standard library only (`--edition 2021`).
- No unsafe code, no panicking unwraps/expects, no external crates.
- Fail-Closed: invalid version strings return an error with message `"invalid semver"`.
