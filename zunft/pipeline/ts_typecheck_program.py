import json
from typing import Any

from zunft.pipeline import property_core


def is_throw_case(case):
    want = case.get("預期")
    return isinstance(want, dict) and "丟出" in want


def arg_text(params):
    if params is None:
        params = []
    return ", ".join(json.dumps(item, ensure_ascii=False) for item in params)


def has_typed_return(ret):
    stripped = (ret or "").strip()
    return stripped not in {"", "void"}


def _ts_path_expr(root, path):
    expr = root
    for seg in [] if path == "" else path.split("."):
        if seg == "*":
            expr = f"({expr})![0]"
        elif seg.isdigit():
            expr = f"({expr})![{seg}]"
        else:
            expr = f"({expr})!.{seg}"
    return expr


def _property_typecheck_lines(k, checks):
    if not isinstance(checks, list):
        return []
    lines = []
    for i, check in enumerate(checks, 1):
        if isinstance(check, list) and len(check) == 3 and property_core.path_ok(check[0]):
            expr = _ts_path_expr(f"__zunft_got_{k}", check[0])
            lines.append(f"const __zunft_prop_{k}_{i} = {expr};")
    return lines


def case_lines(name, k, case, typed):
    if is_throw_case(case):
        return []
    got = "const __zunft_got_" + str(k) + " = " + name + "(" + arg_text(case.get("參數")) + ");"
    lines = [got]
    want = case.get("預期")
    if typed and want is not None:
        if isinstance(want, dict) and property_core.KEY in want:
            lines.extend(_property_typecheck_lines(k, want.get(property_core.KEY)))
        else:
            lines.append("const __zunft_want_" + str(k) + ": Awaited<ReturnType<typeof " + name + ">> = " + json.dumps(want, ensure_ascii=False) + ";")
    return lines


def all_case_lines(name, ret, cases):
    if cases is None:
        cases = []
    typed = has_typed_return(ret)
    result = []
    for k, case in enumerate(cases, 1):
        result.extend(case_lines(name, k, case, typed))
    return result


def ts_typecheck_program(name, ret, types_txt, front, code, cases):
    block = "\n".join(all_case_lines(name, ret, cases))
    parts = [types_txt, front, code, block]
    stripped = [("" if p is None else p).strip() for p in parts]
    kept = [p for p in stripped if p]
    return "\n\n".join(kept) + "\n"
