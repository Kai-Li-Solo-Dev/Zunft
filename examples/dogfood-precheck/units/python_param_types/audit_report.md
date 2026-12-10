[PASS] kp-audit python_param_types (83.2s)

0. Spec Self-Contradictions & Precision Traps (MANDATORY):
- The spec requires blocking `re.Pattern` but the `annotation_blocked` logic uses `ast.unparse(n)` and `getattr(n, "attr", "")`. For an `ast.Attribute` node representing `re.Pattern`, `ast.unparse` returns `"re.Pattern"` and `attr` returns `"Pattern"`. Since `"re.Pattern"` is in the blocked set, this is precise.
- The spec requires blocking `date`, `datetime`, and `Path`. For `datetime.date`, `ast.unparse` returns `"datetime.date"` and `attr` returns `"date"`. Since `"date"` is in the blocked set, this is precise.
- No float-precision traps or undefined tie-breaking rules found.

1. Field / Naming / Spec Drift:
- `structure_map.md` lists `datetime.date` and `datetime.datetime` as specific targets. `spec.md` lists `date` and `datetime`. The `design.md` implementation of `annotation_blocked` correctly captures both via the `attr` check (for `datetime.date`) and the `unparse` check (for `datetime.datetime`).

2. Redundancy or Over-Engineering:
- `annotation_blocked` re-parses a string that was just unparsed by `python_param_types`. While slightly inefficient, this is an intentional design choice in `design.md` to allow independent testing of the blocking logic.

3. Business Logic / Mutual-Exclusion Bugs:
- `python_param_types` loop: `filter(None, [*args.posonlyargs, *args.args, args.vararg, *args.kwonlyargs, args.kwarg])` correctly preserves the Python signature order while skipping `None` slots (like a missing `*args`).
- `annotation_blocked` uses a set intersection/disjoint check on `ast.unparse(n)` and `getattr(n, "attr", "")`. This correctly identifies the blocked terms regardless of whether they appear as standalone names or as attributes of other modules (e.g., `pathlib.Path`).

4. Missing Critical Edge-Case Tests:
- `python_param_types` handles `SyntaxError` by returning `[]` (REQ-2).
- `annotation_blocked` handles `SyntaxError` by returning `False`.
- Test cases cover: empty strings, broken syntax, positional-only, varargs, kwargs, default values, and nested types (e.g., `list[date]`).
- Test cases cover: string literals (e.g., `'date'`), which should not be blocked (handled by `ast.unparse` including quotes).

5. Requirement-by-Requirement Audit (MANDATORY):
REQ-1: PASS - `python_param_types` defined as entry point in `design.md`.
REQ-2: PASS - `ast.parse` used with `try/except SyntaxError` returning `[]` in `design.md`.
REQ-3: PASS - Loop order in `design.md` follows `posonlyargs`, `args`, `vararg`, `kwonlyargs`, `kwarg`.
REQ-4: PASS - `annotation_blocked` checks `ast.unparse` and `attr` against the required set.
REQ-5: PASS - Return format `{"param": a.arg, "annotation": text}` matches `spec.md`.

VERDICT: PASS
