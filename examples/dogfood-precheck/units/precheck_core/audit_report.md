[PASS] kp-audit precheck_core (207.6s)

0. Spec Self-Contradictions & Precision Traps:
- `case_file_problems` (Spec) states: "A list with fewer than 2 items -> reason `too_few_cases` ... still check its items."
- `list_problems` (Design) states: "if len(cases) < 2, append ... and keep going (do not return); then loop ... call case_problem".
- These are consistent. No precision traps found regarding float/integer conversions as all counts are handled as strings or integers.

1. Field / Naming / Spec Drift:
- `file` naming is consistent: `case_file_problems` generates `cases_<fn>.json`, which is passed down through `file_problems`, `data_problems`, `list_problems`, and `case_problem`.
- `runner_problems` correctly uses the `file` argument provided by the shell.

2. Redundancy or Over-Engineering:
- `missing_keys` is correctly abstracted to support `case_problem`.
- `make_problem` centralizes the record schema.

3. Business Logic / Mutual-Exclusion Bugs:
- `case_problem` early-return order: `case_not_object` -> `case_missing_keys` -> `args_not_list`.
- If an item is `{"名字": "a", "參數": "x"}`, `missing_keys` returns `["預期"]`. `case_missing_keys` triggers. `args_not_list` is never reached. This correctly enforces "at most one problem per item".
- `data_problems` logic: If `函式` is wrong, it appends a problem and *continues* to check if `題` is a list. This matches the spec "keep checking this file".

4. Missing Critical Edge-Case Tests:
- `case_file_problems`: Test for `fn_names` containing duplicates (not specified, but behavior is implicit).
- `case_file_problems`: Test for `case_files` containing keys not in `fn_names` (should be ignored).
- `runner_problems`: Test for `result` missing the `題` key entirely (should return empty list).
- `runner_problems`: Test for `result` having `載入` and `題` simultaneously (should only report `load_failed`).

5. Requirement-by-Requirement Audit:
REQ-1: PASS - `case_file_problems` correctly delegates to `file_problems`, which handles `missing`, `bad_json`, and `ok` statuses. `data_problems` handles `not_object`, `wrong_function_name`, and `cases_not_list`. `list_problems` handles `too_few_cases` and iterates to `case_problem`. `case_problem` uses `missing_keys` to identify `case_missing_keys` and `args_not_list`.
REQ-2: PASS - `runner_problems` checks for `載入` first to return `load_failed`, then iterates through `題` to check for `marker` in `給了`, reporting `did_not_reach_stub` with the correct `名字` and `給了` detail.

VERDICT: PASS
