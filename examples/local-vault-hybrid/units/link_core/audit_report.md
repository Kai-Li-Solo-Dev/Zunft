[PASS] kp-audit link_core (79.2s)

0. Spec Self-Contradictions & Precision Traps:
- REQ-2: "skipping empty targets" is slightly ambiguous. Does it mean `target.is_empty()` or `normalize_note_key(target).is_empty()`? The test cases (e.g., `[[ |Alias]]` being skipped) suggest the latter, but the design doesn't explicitly state `normalize_note_key(target).is_empty()`.
- REQ-3: "new_title with alias" - The spec says `[[new_title|alias]]`. If `alias` is empty (e.g., `[[target|]]`), the result should be `[[new_title|]]`. The design says `new_title` and `alias` are "原樣保留" (kept as is). This is consistent.
- [HUMAN_DECISION] The "empty target" definition in REQ-2 needs a strict rule (e.g., "a target is considered empty if its normalized key is an empty string").

1. Field / Naming / Spec Drift:
- No drift detected. `WikiLink` and `NoteMeta` structures are consistent across `spec.md` and `design.md`.

2. Redundancy or Over-Engineering:
- No redundancy detected. The use of `BTreeSet` for tags correctly handles deduplication and sorting in one step.

3. Business Logic / Mutual-Exclusion Bugs:
- `extract_links_and_tags`: The logic "only process even segments" correctly handles the `text` (0) `code` (1) `text` (2) structure to ignore inline code.
- `rewrite_renamed_links`: The use of `split_inclusive('\n')` combined with `in_fence` state ensures that newlines are preserved exactly as required.
- `normalize_note_key`: The logic `t.to_lowercase().ends_with(".md")` followed by removing 3 bytes is correct for stripping the suffix regardless of case.

4. Missing Critical Edge-Case Tests:
- `extract_links_and_tags`: Missing a test case for a link that is exactly `[[ ]]` (space only).
- `rewrite_renamed_links`: Missing a test case where `old_title` is empty or only whitespace (should result in no matches).
- `rewrite_renamed_links`: Missing a test case where `new_title` contains characters that would normally be escaped (though the spec says "leave untouched", it's good to verify).

5. Requirement-by-Requirement Audit:
REQ-1: PASS - `normalize_note_key` logic in `design.md` covers trim, suffix stripping, whitespace collapsing, and lowercasing.
REQ-2: PASS - `extract_links_and_tags` covers fence/inline code exclusion, `[[target|alias]]` extraction, `normalize_note_key` application, and `#tag` filtering/sorting.
REQ-3: PASS - `rewrite_renamed_links` covers `old_norm` calculation, fence/inline code preservation, and conditional replacement of `[[target]]` and `[[target|alias]]`.

VERDICT: PASS
