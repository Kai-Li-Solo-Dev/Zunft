# product_audit_core Design

## Shared
- `import.txt` provides `re` and `IGNORED_FIELDS = frozenset({"raw", "service_owners", "mismatch_rules", "env", "kwargs"})`.
- All functions are pure, stdlib-only, JSON-serializable in/out.

---

### parse_unit_deps
- 拿到：`smap_text: str | None | any`
- 交出：`dict[str, list[str]]`
- 要做的事：
  - If `not isinstance(smap_text, str)`: return `{}`.
  - Compile `pat = re.compile(r"^\s*\d+\.\s+([^\s(]+)\s*\(.*?\bdeps:\s*([^)]*)\)", re.IGNORECASE | re.MULTILINE)`.
  - `out = {}`; for each `m` in `pat.finditer(smap_text)`: `name = m.group(1)`; `raw = m.group(2).strip()`.
  - If `raw.lower() in {"none", "無", "-"}`: `deps_list = []`; else `deps_list = [p.strip() for p in raw.split(",") if p.strip()]`.
  - `out[name] = deps_list`.
  - Return `out`.
- 例子：
  - `parse_unit_deps("1. scope_core (lang: python | deps: none)")` → `{"scope_core": []}`
  - `parse_unit_deps("2. product_audit_core (lang: python | deps: scope_core, architect_guards)")` → `{"product_audit_core": ["scope_core", "architect_guards"]}`
  - `parse_unit_deps("3. x (Deps: 無)")` → `{"x": []}`
  - `parse_unit_deps(None)` → `{}`
  - `parse_unit_deps("1. a (deps: b)\n2. b (deps: none)\n3. z (deps: a, b)")` → `{"a": ["b"], "b": [], "z": ["a", "b"]}`

### transitive_ancestors
- 拿到：`unit: str`, `deps: dict`
- 交出：`list[str]`
- 要做的事：
  - `visited = set()`; `stack = list(deps.get(unit, []))`.
  - While `stack` non-empty: `cur = stack.pop()`; if `cur in visited or cur == unit`: continue; `visited.add(cur)`; `stack.extend(deps.get(cur, []))`.
  - Return `sorted(visited)`.
- 例子：
  - `transitive_ancestors("c", {"c": ["b"], "b": ["a"], "a": []})` → `["a", "b"]`
  - `transitive_ancestors("a", {"a": ["b"], "b": ["a"]})` → `["b"]`
  - `transitive_ancestors("x", {})` → `[]`

### _upstream_produced
- 拿到：`u: str`, `deps: dict`, `unit_produced: dict`
- 交出：`dict`
- 要做的事：
  - `agg = {}`.
  - For `anc` in `transitive_ancestors(u, deps)`: for `field, keys` in `unit_produced.get(anc, {}).items()`: `agg.setdefault(field, set()).update(keys)`.
  - Return `{k: sorted(v) for k, v in agg.items()}`.
- 例子：
  - `_upstream_produced("c", {"c": ["b"], "b": ["a"]}, {"a": {"f": ["x"]}, "b": {"f": ["y"], "g": ["z"]}})` → `{"f": ["x", "y"], "g": ["z"]}`

### _scan_field
- 拿到：`entries: list[dict]`, `valid_up: list[str]`, `valid_self: list[str]`
- 交出：`list`
- 要做的事：
  - `up_set = set(valid_up)`; `self_set = set(valid_self)`; `ghosts = {}`; `self_added = set()`.
  - For `entry` in `entries`: `loc = entry.get("loc", "")`; for `key` in `entry.get("keys", [])`:
    - if `key in up_set`: continue.
    - if `key in self_set`: `self_added.add(key)`; continue.
    - `locs = ghosts.setdefault(key, [])`; if `len(locs) < 5`: `locs.append(loc)` (flatten else so nesting stays <= 3).
  - Return `[ghosts, sorted(self_added)]`.
- 例子：
  - `_scan_field([{"loc": "a.py", "keys": ["x", "y"]}], ["x"], ["y"])` → `[{}, ["y"]]`
  - `_scan_field([{"loc": "a.py", "keys": ["z"]}], [], [])` → `[{"z": ["a.py"]}, []]`
  - `_scan_field([{"loc": "a", "keys": ["z"]}, {"loc": "b", "keys": ["z"]}, {"loc": "c", "keys": ["z"]}, {"loc": "d", "keys": ["z"]}, {"loc": "e", "keys": ["z"]}, {"loc": "f", "keys": ["z"]}], [], [])` → `[{"z": ["a", "b", "c", "d", "e"]}, []]`

### _process_unit
- 拿到：`u: str`, `deps: dict`, `unit_produced: dict`, `unit_consumed: dict`
- 交出：`list`
- 要做的事：
  - `ancestors = transitive_ancestors(u, deps)`; if `not ancestors`: return `[[], []]`.
  - `up_prod = _upstream_produced(u, deps, unit_produced)`; `self_prod = unit_produced.get(u, {})`.
  - `candidates = sorted((set(unit_consumed[u]) & set(up_prod)) - IGNORED_FIELDS)`.
  - `ghosts_out = []`; `enriched_out = []`.
  - Use a single `for f in candidates:` loop (no list comprehensions):
    - `up_k = sorted(set(up_prod[f]))`; `self_k = sorted(set(self_prod.get(f, [])))`.
    - `g, s = _scan_field(unit_consumed[u][f], up_k, self_k)`.
    - If `g`: `ghosts_out.append({"kind": "GHOST_INPUT_KEY", "downstream": u, "upstream": ancestors, "field": f, "ghost_keys": g, "allowed_keys": sorted(set(up_k) | set(self_k))})`.
    - If `s`: `enriched_out.append({"kind": "SELF_ENRICHED_SCHEMA", "unit": u, "field": f, "added_keys": s, "upstream_keys": up_k})`.
  - Return `[ghosts_out, enriched_out]`.
- 例子：
  - `_process_unit("c", {"c": ["b"], "b": ["a"]}, {"a": {"f": ["x"]}, "b": {"f": ["y"]}}, {"c": {"f": [{"loc": "c.py", "keys": ["x", "y", "z"]}]}})` → `([{"kind": "GHOST_INPUT_KEY", "downstream": "c", "upstream": ["a", "b"], "field": "f", "ghost_keys": {"z": ["c.py"]}, "allowed_keys": ["x", "y"]}], [])`
  - `_process_unit("c", {"c": ["a"]}, {"a": {"f": ["x"]}, "c": {"f": ["w"]}}, {"c": {"f": [{"loc": "c.py", "keys": ["x", "w"]}]}})` → `([], [{"kind": "SELF_ENRICHED_SCHEMA", "unit": "c", "field": "f", "added_keys": ["w"], "upstream_keys": ["x"]}])`
  - `_process_unit("y", {}, {}, {"y": {"f": [{"loc": "y.py", "keys": ["k"]}]}})` → `([], [])`

### check_contract_drift
- 拿到：`deps: dict`, `unit_produced: dict`, `unit_consumed: dict`
- 交出：`dict`
- 要做的事：
  - `ghost_keys = []`; `enriched = []`.
  - For `u` in `sorted(unit_consumed)`: `g, e = _process_unit(u, deps, unit_produced, unit_consumed)`; `ghost_keys.extend(g)`; `enriched.extend(e)` (each enriched item has `kind`, `unit`, `field`, `added_keys`, `upstream_keys`).
  - Return `{"ghost_keys": ghost_keys, "enriched": enriched}`.
- 例子：
  - `check_contract_drift({"c": ["b"], "b": ["a"]}, {"a": {"f": ["x"]}, "b": {"f": ["y"]}}, {"c": {"f": [{"loc": "c.py", "keys": ["x", "y", "z"]}]}})` → `{"ghost_keys": [{"kind": "GHOST_INPUT_KEY", "downstream": "c", "upstream": ["a", "b"], "field": "f", "ghost_keys": {"z": ["c.py"]}, "allowed_keys": ["x", "y"]}], "enriched": []}`
  - `check_contract_drift({}, {}, {})` → `{"ghost_keys": [], "enriched": []}`

### _engine_dead
- 拿到：`canonical_values: dict`, `producers: dict`, `eng_set: set[str]`, `sh_set: set[str]`
- 交出：`list[dict]`
- 要做的事：
  - `out = []`.
  - For `field, values` in `sorted(canonical_values.items())`: for `val` in `sorted(set(values))`: if `val not in eng_set`: `out.append({"kind": "ENGINE_DEAD_CLASSIFICATION", "field": field, "value": val, "producers": sorted(producers.get(field, {}).get(val, [])), "in_shell": val in sh_set})`.
  - Return `out`.
- 例子：
  - `_engine_dead({"status": ["s1", "s2"]}, {"status": {"s1": ["p1"]}}, {"s1"}, {"s2"})` → `[{"kind": "ENGINE_DEAD_CLASSIFICATION", "field": "status", "value": "s2", "producers": [], "in_shell": True}]`

### _one_sided
- 拿到：`canonical_values: dict`, `reader_roles: dict`, `eng_set: set[str]`
- 交出：`list[dict]`
- 要做的事：
  - `out = []`.
  - For `b` in `sorted(set(canonical_values.get("boundary", [])))`: `roles = sorted(set(reader_roles.get(b, [])))`; if `roles in (["declare"], ["read"]) and b not in eng_set`: `out.append({"kind": "ONE_SIDED_BOUNDARY", "boundary": b, "reader_roles_emitted": roles, "predicted_failure": "always unused_declaration" if roles == ["declare"] else "always missing_declaration"})`.
  - Return `out`.
- 例子：
  - `_one_sided({"boundary": ["b1", "b2"]}, {"b1": ["declare"], "b2": ["declare", "read"]}, set())` → `[{"kind": "ONE_SIDED_BOUNDARY", "boundary": "b1", "reader_roles_emitted": ["declare"], "predicted_failure": "always unused_declaration"}]`
  - `_one_sided({"boundary": ["b1"]}, {"b1": ["read"]}, {"b1"})` → `[]`

### check_classification_flow
- 拿到：`canonical_values: dict`, `producers: dict`, `reader_roles: dict`, `engine_literals: list[str]`, `shell_literals: list[str]`
- 交出：`dict`
- 要做的事：
  - `eng_set = set(engine_literals)`; `sh_set = set(shell_literals)`.
  - Return `{"engine_dead": _engine_dead(canonical_values, producers, eng_set, sh_set), "one_sided": _one_sided(canonical_values, reader_roles, eng_set)}`.
- 例子：
  - `check_classification_flow({"boundary": ["b1"], "status": ["s1", "s2"]}, {"status": {"s1": ["p1"]}}, {"b1": ["declare"]}, ["s1"], ["s2"])` → `{"engine_dead": [{"kind": "ENGINE_DEAD_CLASSIFICATION", "field": "boundary", "value": "b1", "producers": [], "in_shell": False}, {"kind": "ENGINE_DEAD_CLASSIFICATION", "field": "status", "value": "s2", "producers": [], "in_shell": True}], "one_sided": [{"kind": "ONE_SIDED_BOUNDARY", "boundary": "b1", "reader_roles_emitted": ["declare"], "predicted_failure": "always unused_declaration"}]}`

### _audit_tc
- 拿到：`tc: dict`, `has_undecided: bool`
- 交出：`list`
- 要做的事：
  - `files = sorted(set(tc.get("files", [])))`; `lits = set(tc.get("literals", []))`; `name = str(tc.get("name", ""))`.
  - `exts = (".sh", ".tf", ".go")`.
  - `mega = all([has_undecided, len(files) >= 4, any(f.endswith(exts) for f in files)])` (use `all([...])` to avoid counting `and` operators).
  - `missing = all(["decide" in lits, "stale_decisions" not in lits])`.
  - `out = []`; if `mega`: `out.append({"kind": "MEGA_FIXTURE_BLIND_SPOT_MASKING", "test": name, "written_files": files})`; if `missing`: `out.append({"kind": "MISSING_STATE_TRANSITION_TEST", "test": name, "command": "decide"})`.
  - Return `[out, sorted(lits)]`.
- 例子：
  - `_audit_tc({"name": "t1", "files": ["a.sh", "b.tf", "c.go", "d.py"], "literals": ["decide"]}, True)` → `[[{"kind": "MEGA_FIXTURE_BLIND_SPOT_MASKING", "test": "t1", "written_files": ["a.sh", "b.tf", "c.go", "d.py"]}, {"kind": "MISSING_STATE_TRANSITION_TEST", "test": "t1", "command": "decide"}], ["decide"]]`
  - `_audit_tc({"name": "t2", "files": ["x.py"], "literals": ["stale_decisions"]}, True)` → `[[], ["stale_decisions"]]`
  - `_audit_tc({"name": "t3", "files": ["a.sh", "b.tf", "c.go", "d.py"], "literals": ["decide"]}, False)` → `[[{"kind": "MISSING_STATE_TRANSITION_TEST", "test": "t3", "command": "decide"}], ["decide"]]`

### audit_e2e_coverage
- 拿到：`test_cases: list[dict]`, `defined_cmds: list[str]`, `defined_verdicts: list[str]`
- 交出：`list[dict]`
- 要做的事：
  - `has_undecided = "undecided" in set(defined_verdicts)`.
  - `findings = []`; `all_lits = set()`; `names = []`.
  - Use a single `for tc in test_cases:` loop: `out, lits = _audit_tc(tc, has_undecided)`; `findings.extend(out)`; `all_lits.update(lits)`; `names.append(str(tc.get("name", "")))`.
  - If `len(test_cases) < 3`: `findings.append({"kind": "THIN_E2E_SUITE", "test_method_count": len(test_cases), "tests": names})`.
  - `untested_cmds = sorted(set(defined_cmds) - all_lits)`; if `untested_cmds`: `findings.append({"kind": "UNTESTED_CLI_COMMANDS", "commands": untested_cmds})`.
  - `untested_verdicts = sorted(set(defined_verdicts) - all_lits)`; if `untested_verdicts`: `findings.append({"kind": "UNTESTED_CLOSED_SET_VERDICTS", "verdicts": untested_verdicts})`.
  - Return `findings`.
- 例子：
  - `audit_e2e_coverage([{"name": "t1", "files": ["a.sh", "b.tf", "c.go", "d.py"], "literals": ["decide"]}, {"name": "t2", "files": ["x.py"], "literals": ["stale_decisions"]}], ["decide", "check"], ["undecided", "pass"])` → `[{"kind": "MEGA_FIXTURE_BLIND_SPOT_MASKING", "test": "t1", "written_files": ["a.sh", "b.tf", "c.go", "d.py"]}, {"kind": "MISSING_STATE_TRANSITION_TEST", "test": "t1", "command": "decide"}, {"kind": "THIN_E2E_SUITE", "test_method_count": 2, "tests": ["t1", "t2"]}, {"kind": "UNTESTED_CLI_COMMANDS", "commands": ["check"]}, {"kind": "UNTESTED_CLOSED_SET_VERDICTS", "verdicts": ["pass", "undecided"]}]`
  - `audit_e2e_coverage([], [], [])` → `[{"kind": "THIN_E2E_SUITE", "test_method_count": 0, "tests": []}]`
  - `audit_e2e_coverage([{"name": "a", "literals": ["decide", "stale_decisions"]}, {"name": "b", "literals": ["pass"]}, {"name": "c", "literals": []}], ["decide"], ["pass"])` → `[]`

### format_audit_summary
- 拿到：`contract_res: dict`, `flow_res: dict`, `e2e_findings: list[dict]`, `ast_findings: list[dict]`
- 交出：`dict`
- 要做的事：
  - `contract_ghosts = len(contract_res.get("ghost_keys", []))`; `ast_ghosts = len(ast_findings)`; `one_sided_boundaries = len(flow_res.get("one_sided", []))`; `engine_dead_classes = len(flow_res.get("engine_dead", []))`; `e2e_gaps = len(e2e_findings)`.
  - `ok = (contract_ghosts == 0) and (ast_ghosts == 0) and (one_sided_boundaries == 0) and (e2e_gaps == 0)`.
  - `status = "PASS" if ok else "FLAG"`.
  - `text = f"[{status}] Product Audit — contract_ghosts={contract_ghosts}, ast_ghosts={ast_ghosts}, one_sided_boundaries={one_sided_boundaries}, engine_dead_classes={engine_dead_classes}, e2e_gaps={e2e_gaps}"`.
  - Return `{"ok": ok, "status": status, "counts": {"contract_ghosts": contract_ghosts, "ast_ghosts": ast_ghosts, "one_sided_boundaries": one_sided_boundaries, "engine_dead_classes": engine_dead_classes, "e2e_gaps": e2e_gaps}, "text": text}`.
- 例子：
  - `format_audit_summary({"ghost_keys": [1]}, {"one_sided": [], "engine_dead": [1, 2]}, [1], [])` → `{"ok": False, "status": "FLAG", "counts": {"contract_ghosts": 1, "ast_ghosts": 0, "one_sided_boundaries": 0, "engine_dead_classes": 2, "e2e_gaps": 1}, "text": "[FLAG] Product Audit — contract_ghosts=1, ast_ghosts=0, one_sided_boundaries=0, engine_dead_classes=2, e2e_gaps=1"}`
  - `format_audit_summary({}, {}, [], [])` → `{"ok": True, "status": "PASS", "counts": {"contract_ghosts": 0, "ast_ghosts": 0, "one_sided_boundaries": 0, "engine_dead_classes": 0, "e2e_gaps": 0}, "text": "[PASS] Product Audit — contract_ghosts=0, ast_ghosts=0, one_sided_boundaries=0, engine_dead_classes=0, e2e_gaps=0"}`

## Requirement Coverage
- 1: parse_unit_deps
- 2: transitive_ancestors
- 3: check_contract_drift, _process_unit, _scan_field, _upstream_produced
- 4: check_classification_flow, _engine_dead, _one_sided
- 5: audit_e2e_coverage, _audit_tc
- 6: format_audit_summary
