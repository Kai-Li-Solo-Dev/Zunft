"""Thin I/O shell for product-level cross-unit contract, classification flow, and E2E auditing."""
from __future__ import annotations

import ast
import json
import re
from collections import defaultdict
from pathlib import Path

from zunft.pipeline import product_audit_core as core


def _extract_named_dicts(obj, parent_key: str | None, out: dict[str, list[set[str]]]):
    if isinstance(obj, dict):
        if "丟出" in obj and set(obj.keys()) <= {"丟出", "訊息"}:
            return
        if parent_key:
            out[parent_key].append(set(obj.keys()))
        for k, v in obj.items():
            if isinstance(v, dict):
                _extract_named_dicts(v, k, out)
            elif isinstance(v, list):
                for item in v:
                    if isinstance(item, dict):
                        _extract_named_dicts(item, f"{k}[]", out)
    elif isinstance(obj, list):
        for item in obj:
            if isinstance(item, dict):
                _extract_named_dicts(item, f"{parent_key}[]" if parent_key else None, out)


def _collect_field_values(obj, out: dict[str, set[str]], boundary_roles: dict[str, set[str]]):
    if isinstance(obj, dict):
        if "丟出" in obj and set(obj.keys()) <= {"丟出", "訊息"}:
            return
        for f in ("boundary", "role", "status"):
            val = obj.get(f)
            if isinstance(val, str) and val.strip():
                out[f].add(val.strip())
        if isinstance(obj.get("boundary"), str) and isinstance(obj.get("role"), str):
            boundary_roles[obj["boundary"].strip()].add(obj["role"].strip())
        for v in obj.values():
            _collect_field_values(v, out, boundary_roles)
    elif isinstance(obj, list):
        for item in obj:
            _collect_field_values(item, out, boundary_roles)


def _extract_string_literals(py_file: Path) -> set[str]:
    if not py_file.is_file():
        return set()
    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    except SyntaxError:
        return set()
    return {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def _extract_const_set(py_file: Path, name_substr: str) -> set[str]:
    if not py_file.is_file():
        return set()
    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
    except SyntaxError:
        return set()
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and name_substr in t.id.upper():
                    for sub in ast.walk(node.value):
                        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                            found.add(sub.value)
    return found


def _scan_unit_cases(repo_dir: Path, unit_names: list[str]):
    units_dir = repo_dir / "units"
    unit_produced: dict[str, dict[str, list[str]]] = {}
    unit_consumed: dict[str, dict[str, list[dict]]] = {}
    producers: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    reader_roles: dict[str, set[str]] = defaultdict(set)

    for u in unit_names:
        prod_raw: dict[str, list[set[str]]] = defaultdict(list)
        cons_raw: dict[str, list[dict]] = defaultdict(list)
        vals: dict[str, set[str]] = defaultdict(set)
        b_roles: dict[str, set[str]] = defaultdict(set)
        for cp in sorted((units_dir / u).glob("cases_*.json")):
            try:
                data = json.loads(cp.read_text(encoding="utf-8"))
            except Exception:
                continue
            fn_name = data.get("函式") or cp.stem.removeprefix("cases_")
            for idx, case in enumerate(data.get("題") or [], 1):
                if not isinstance(case, dict):
                    continue
                exp = case.get("預期")
                if isinstance(exp, dict) and "丟出" not in exp:
                    for suffix in ("decision", "fact", "verdict", "undecided", "coverage", "provenance"):
                        if suffix in fn_name.lower():
                            prod_raw[suffix].append(set(exp.keys()))
                _extract_named_dicts(exp, None, prod_raw)
                _collect_field_values(exp, vals, b_roles)

                args = case.get("參數")
                tmp_in: dict[str, list[set[str]]] = defaultdict(list)
                if isinstance(args, list):
                    for a in args:
                        _extract_named_dicts(a, None, tmp_in)
                elif isinstance(args, dict):
                    for k, v in args.items():
                        _extract_named_dicts(v, k, tmp_in)
                loc = f"{cp.name}#{idx}"
                for field, keysets in tmp_in.items():
                    for ks in keysets:
                        cons_raw[field].append({"loc": loc, "keys": sorted(ks)})

        unit_produced[u] = {f: sorted(set().union(*kss)) for f, kss in prod_raw.items() if kss}
        unit_consumed[u] = dict(cons_raw)
        for f, vs in vals.items():
            for v in vs:
                producers[f][v].add(u)
        if u.startswith("reader_"):
            for b, rs in b_roles.items():
                reader_roles[b] |= rs

    return unit_produced, unit_consumed, producers, reader_roles


def _scan_ast_ghosts(repo_dir: Path, unit_names: list[str], deps: dict[str, list[str]], unit_produced: dict[str, dict[str, list[str]]]) -> list[dict]:
    ast_findings: list[dict] = []
    for u in unit_names:
        py_file = repo_dir / f"{u}.py"
        if not py_file.is_file():
            continue
        ancestors = core.transitive_ancestors(u, deps)
        if not ancestors:
            continue
        allowed: dict[str, tuple[list[str], set[str]]] = {}
        for anc in sorted(ancestors):
            for field, ks in unit_produced.get(anc, {}).items():
                if not ks:
                    continue
                srcs, uks = allowed.get(field, ([], set()))
                if anc not in srcs:
                    srcs.append(anc)
                uks.update(ks)
                allowed[field] = (srcs, uks)
        for field, ks in unit_produced.get(u, {}).items():
            if field in allowed:
                allowed[field][1].update(ks)

        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        except SyntaxError:
            continue
        for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            var_to_field: dict[str, str] = {}
            for node in ast.walk(fn):
                if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                    val = node.value
                    key = None
                    if isinstance(val, ast.Call) and isinstance(val.func, ast.Attribute) and val.func.attr == "get" and val.args:
                        if isinstance(val.args[0], ast.Constant) and isinstance(val.args[0].value, str):
                            key = val.args[0].value
                    elif isinstance(val, ast.Subscript) and isinstance(val.slice, ast.Constant) and isinstance(val.slice.value, str):
                        key = val.slice.value
                    if key and key in allowed:
                        var_to_field[node.targets[0].id] = key
            for node in ast.walk(fn):
                av = ak = None
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get":
                    if isinstance(node.func.value, ast.Name) and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                        av, ak = node.func.value.id, node.args[0].value
                elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                    av, ak = node.value.id, node.slice.value
                if av in var_to_field and ak:
                    field = var_to_field[av]
                    srcs, valid = allowed[field]
                    if valid and ak not in valid:
                        ast_findings.append({
                            "kind": "AST_GHOST_KEY_ACCESS",
                            "file": py_file.name,
                            "function": fn.name,
                            "line": node.lineno,
                            "field": field,
                            "accessed_key": ak,
                            "upstream": srcs,
                            "allowed_keys": sorted(valid),
                        })
    return ast_findings


def _looks_like_rel_path(s: str) -> bool:
    if "\n" in s or " " in s or len(s) > 80:
        return False
    return any(s.endswith(ext) for ext in (".py", ".ts", ".js", ".rs", ".yml", ".yaml", ".sh", ".env", ".example", ".toml", ".tf", ".go")) or s == "Dockerfile"


def _scan_e2e_tests(repo_dir: Path, smap_text: str):
    tests_dir = repo_dir / "tests"
    test_cases: list[dict] = []
    if tests_dir.is_dir():
        for tf in sorted(tests_dir.glob("test_*.py")):
            try:
                tree = ast.parse(tf.read_text(encoding="utf-8"), filename=str(tf))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                    lits = sorted({n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)})
                    files = sorted(s for s in lits if _looks_like_rel_path(s))
                    test_cases.append({"name": f"{tf.name}::{node.name}", "files": files, "literals": lits})

    defined_cmds: list[str] = []
    m = re.search(r"`[a-zA-Z0-9_-]+\s+([a-z0-9_-]+(?:\|[a-z0-9_-]+)+)", smap_text)
    if m:
        defined_cmds = [c.strip() for c in m.group(1).split("|") if c.strip()]
    defined_verdicts = sorted(_extract_const_set(repo_dir / "model.py", "VERDICT"))
    return test_cases, defined_cmds, defined_verdicts


def run_product_audit(repo_path: str) -> dict:
    repo_dir = Path(repo_path).expanduser().resolve()
    smap_p = repo_dir / "structure_map.md"
    smap_text = smap_p.read_text(encoding="utf-8") if smap_p.is_file() else ""
    deps = core.parse_unit_deps(smap_text)

    units_dir = repo_dir / "units"
    unit_names = sorted(d.name for d in units_dir.iterdir() if d.is_dir()) if units_dir.is_dir() else []

    unit_produced, unit_consumed, producers, reader_roles = _scan_unit_cases(repo_dir, unit_names)
    contract_res = core.check_contract_drift(deps, unit_produced, unit_consumed)
    ast_findings = _scan_ast_ghosts(repo_dir, unit_names, deps, unit_produced)

    canon_b = sorted(_extract_const_set(repo_dir / "rules_default.py", "BOUNDAR"))
    canon_s = sorted(_extract_const_set(repo_dir / "model.py", "STATUS"))
    canonical_values: dict[str, list[str]] = {}
    if canon_b:
        canonical_values["boundary"] = canon_b
        for b in canon_b:
            producers["boundary"][b].add("rules_default")
    if canon_s:
        canonical_values["status"] = canon_s
        for s in canon_s:
            producers["status"][s].add("model")

    engine_lits: set[str] = set()
    shell_lits: set[str] = set()
    for u in unit_names:
        if u.startswith("core_"):
            engine_lits |= _extract_string_literals(repo_dir / f"{u}.py")
        elif u in ("cli", "store"):
            shell_lits |= _extract_string_literals(repo_dir / f"{u}.py")

    prod_lists = {f: {v: sorted(us) for v, us in vm.items()} for f, vm in producers.items()}
    rr_lists = {b: sorted(rs) for b, rs in reader_roles.items()}
    flow_res = core.check_classification_flow(canonical_values, prod_lists, rr_lists, sorted(engine_lits), sorted(shell_lits))

    test_cases, defined_cmds, defined_verdicts = _scan_e2e_tests(repo_dir, smap_text)
    e2e_findings = core.audit_e2e_coverage(test_cases, defined_cmds, defined_verdicts)

    summary = core.format_audit_summary(contract_res, flow_res, e2e_findings, ast_findings)
    return {
        "repo": str(repo_dir),
        "summary": summary,
        "contracts": contract_res,
        "ast_ghosts": ast_findings,
        "classification_flow": flow_res,
        "e2e_audit": e2e_findings,
    }
