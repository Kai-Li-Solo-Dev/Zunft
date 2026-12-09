# parse_core Specification

## Goal
- Provide a pure, deterministic Rust Justfile parser and `{{var}}` expander inspired by `casey/just`.

## Requirements
1. **`is_valid_ident(name: &str) -> bool`**: Return `true` if `name` is non-empty, starts with an ASCII alphabetic char or `_`, and all remaining chars are ASCII alphanumeric, `_`, or `-`; otherwise `false`.
2. **`expand_vars(template: &str, vars: &[(String, String)]) -> Result<String, String>`**: Replace every `{{key}}` (trimming spaces around `key` inside braces) with the matching value from `vars`. Return `Err("invalid template".to_string())` if `{{` is unclosed, key is empty, or key is not found in `vars`.
3. **`parse_justfile(source: &str) -> Result<Justfile, String>`**: Parse lines skipping blank lines and `#` comments (trimmed). Variable binding lines have format `key := "value"` (trimmed key must pass `is_valid_ident`, value wrapped in double quotes, duplicate key returns `Err("invalid justfile".to_string())`). Recipe header lines have format `name: dep1 dep2` (no leading whitespace; `name` and every dep must pass `is_valid_ident`; duplicate recipe name returns `Err("invalid justfile".to_string())`). Indented lines (leading space or tab) belong to the current recipe: trim and expand via `expand_vars`, returning `Err("invalid justfile".to_string())` if no active recipe or expansion fails. Any unrecognized line returns `Err("invalid justfile".to_string())`. Return `Ok(Justfile { vars, recipes })`.

## Scope & Boundaries
- Rust 2021 standard library only (`std`), zero external crates, zero unsafe, no unwrap or expect panics.
- Shared structs `Recipe` and `Justfile` in `型別.rs`.
- Zero disk/network I/O.
