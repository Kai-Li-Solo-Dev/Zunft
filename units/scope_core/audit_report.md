[PASS] kp-audit scope_core (92.7s)

0. Spec Self-Contradictions & Precision Traps (MANDATORY):
- REQ-1: "A trailing `/` in `pattern` means directory prefix (equivalent to appending `**`...)".
- If `pattern` is `src/legacy/`, it becomes `src/legacy/**`.
- If `path` is `src/legacy/`, `_normalize_scope_path` preserves the trailing slash.
- `re.fullmatch("src/legacy/.*", "src/legacy/")` is `True`.
- If `path` is `src/legacy` (no slash), `re.fullmatch("src/legacy/.*", "src/legacy")` is `False`.
- This is consistent with "directory prefix" logic (the path must be *inside* or *be* the directory). No contradiction found.
- REQ-1: `*` matches `[^/]*` (single segment). `**` matches `.*` (any). `**/` matches `(?:[^/]+/)*`.
- If `pattern` is `src/**`, it becomes `src/.*`.
- If `pattern` is `src/**/`, it becomes `src/**/**` (due to trailing slash rule).
- `_scope_glob_to_regex` for `src/**/**` would result in `src/.*.*`. This is technically valid regex but redundant. However, the spec does not forbid redundant regex.
- No precision traps found.

1. Field / Naming / Spec Drift:
- None. `design.md` aligns with `spec.md` naming and return types.

2. Redundancy or Over-Engineering:
- None.

3. Business Logic / Mutual-Exclusion Bugs:
- `check_paths` Logic:
  - `forbidden` is calculated first.
  - `out_of_scope` is calculated by filtering `paths` where `p not in forbidden` AND `p not match allow`.
  - This correctly ensures that if a path is `forbidden`, it is not also listed in `out_of_scope` (mutual exclusion).
- `extract_recent_alerts` Logic:
  - `scope_set` resets the list.
  - `limit` is applied at the very end (`alerts[-limit:]`).
  - If `limit` is 0, it returns `[]`.
  - This correctly handles the "last N" requirement.

4. Missing Critical Edge-Case Tests:
- `parse_name_status_z`: Missing test for `status` starting with `R` or `C` but having only 1 path (e.g., `R100\0path1\0`). The design handles this via `tokens[i+1:i+step]`, which would return an empty list or partial list, but the spec says "keeping BOTH src_path and dst_path". If only one exists, it returns one. This is acceptable.
- `match_scope_pattern`: Missing test for `pattern` being just `**`. `_scope_glob_to_regex` would return `.*`. `re.fullmatch(".*", "any/path")` is `True`. Correct.
- `check_paths`: Missing test where `touched` contains a path that is both in `allow` and `forbid`. The design handles this via `p not in forbidden` check in the `out_of_scope` filter, ensuring `forbidden` takes precedence.

5. Requirement-by-Requirement Audit (MANDATORY):
REQ-1: PASS - `_normalize_scope_path`, `_scope_glob_to_regex`, and `match_scope_pattern` implement all normalization, case-sensitivity, and glob rules (including trailing slash `**` append).
REQ-2: PASS - `check_paths` implements normalization, deduplication, sorting, `forbid` precedence, and whitelist/blacklist logic correctly.
REQ-3: PASS - `parse_name_status_z` handles NUL-delimited pairs and triples for `R`/`C` statuses.
REQ-4: PASS - `extract_recent_alerts` handles JSONL scanning, `scope_set` reset, `FLAG`/`BLOCK` filtering, and `limit` slicing.
REQ-5: PASS - `format_violation_msg` correctly joins `forbidden` and `out_of_scope` with the specified delimiters and prefix.

VERDICT: PASS
