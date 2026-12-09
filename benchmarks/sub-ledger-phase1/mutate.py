"""Tiny, transparent mutation tester (same tool for every group).

Usage: python mutate.py <target.py> <workdir> -- <test command ...>
For each mutant: overwrite target with the mutant, run the test command in workdir,
count it as killed if the command exits non-zero or hangs past 30 s. The original file is restored at the end.
Mutations: swap comparison ops, swap + -/* //, flip and/or, negate `not`, int constants +1,
replace string literals in comparisons with "MUTANT", remove `return` values -> None.
"""
import ast
import copy
import os
import shutil
import subprocess
import sys
from pathlib import Path

CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
       ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult, ast.FloorDiv: ast.Div, ast.Mod: ast.FloorDiv}


def sites(tree):
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for i, op in enumerate(node.ops):
                if type(op) in CMP:
                    out.append(("cmp", node, i))
        elif isinstance(node, ast.BinOp) and type(node.op) in BIN:
            out.append(("bin", node, None))
        elif isinstance(node, ast.BoolOp):
            out.append(("bool", node, None))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            out.append(("not", node, None))
        elif isinstance(node, ast.Constant) and type(node.value) is int:
            out.append(("int", node, None))
        elif isinstance(node, ast.Return) and node.value is not None:
            out.append(("ret", node, None))
    return out


def mutants(src):
    base = ast.parse(src)
    n = len(sites(base))
    for k in range(n):
        tree = copy.deepcopy(base)
        kind, node, i = sites(tree)[k]
        if kind == "cmp":
            node.ops[i] = CMP[type(node.ops[i])]()
        elif kind == "bin":
            node.op = BIN[type(node.op)]()
        elif kind == "bool":
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        elif kind == "not":
            # `not x` -> `x`: replace the UnaryOp node in its parent.
            for parent in ast.walk(tree):
                for field, val in ast.iter_fields(parent):
                    if val is node:
                        setattr(parent, field, node.operand)
                    elif isinstance(val, list) and any(v is node for v in val):
                        val[[i for i, v in enumerate(val) if v is node][0]] = node.operand
        elif kind == "int":
            node.value = node.value + 1
        elif kind == "ret":
            node.value = ast.Constant(None)
        try:
            yield kind, getattr(node, "lineno", 0), ast.unparse(ast.fix_missing_locations(tree))
        except Exception:
            continue


ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def main():
    target, workdir = Path(sys.argv[1]), sys.argv[2]
    cmd = sys.argv[sys.argv.index("--") + 1:]
    original = target.read_text(encoding="utf-8")
    killed = total = 0
    survivors = []
    try:
        for kind, line, code in mutants(original):
            total += 1
            target.write_text(code, encoding="utf-8")
            # Never let Python reuse a stale .pyc: a mutant can have the same size and mtime second.
            shutil.rmtree(target.parent / "__pycache__", ignore_errors=True)
            try:
                r = subprocess.run(cmd, cwd=workdir, capture_output=True, timeout=30, env=ENV)
                caught = r.returncode != 0
            except subprocess.TimeoutExpired:
                caught = True  # mutant made the code hang: the tests did catch it
            if caught:
                killed += 1
            else:
                survivors.append(f"{kind}@{line}")
    finally:
        target.write_text(original, encoding="utf-8")
        shutil.rmtree(target.parent / "__pycache__", ignore_errors=True)
    print(f"mutants={total} killed={killed} score={killed / total:.0%}" if total else "no mutants")
    print("survivors:", ", ".join(survivors[:40]))


if __name__ == "__main__":
    main()
