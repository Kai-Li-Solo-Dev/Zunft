"""Harness smoke tests: a safety net for the package refactor (issue #15).

These tests change nothing and call no model. They fail when a file move or
rename breaks the harness in ways the functional tests may not reach:

1. Every harness source file still compiles.
2. Every import in the harness resolves to the standard library, an installed
   package, or a harness module that still exists (imports inside functions
   included, since server.py loads most modules lazily).
3. Every script the harness runs by file name (for example `送.sh`) still exists.
4. `zunft <command> --help` works for every registered command.
"""
from __future__ import annotations

import ast
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS = REPO_ROOT / "tools"
CLI_BIN = TOOLS / "cli" / "bin" / "zunft"

sys.path.insert(0, str(TOOLS / "cli"))
import server as mcp_server  # noqa: E402

CLI_SCRIPTS = [TOOLS / "cli" / "bin" / "zunft", TOOLS / "cli" / "bin" / "harness"]


def _python_sources() -> list[Path]:
    files = [p for p in TOOLS.rglob("*.py") if "__pycache__" not in p.parts]
    files += [p for p in CLI_SCRIPTS if p.exists()]
    return sorted(files)


def _local_module_names() -> set[str]:
    return {p.stem for p in TOOLS.rglob("*.py") if "__pycache__" not in p.parts}


def _optional_import_nodes(tree: ast.AST) -> set[int]:
    """Import nodes inside `try:` blocks whose handlers catch ImportError (optional deps)."""
    optional: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Try):
            continue
        names = set()
        for handler in node.handlers:
            t = handler.type
            if t is None:
                names.add("*")
            for n in ast.walk(t) if t is not None else []:
                if isinstance(n, ast.Name):
                    names.add(n.id)
        if names & {"ImportError", "ModuleNotFoundError", "Exception", "*"}:
            for stmt in node.body:
                for inner in ast.walk(stmt):
                    if isinstance(inner, (ast.Import, ast.ImportFrom)):
                        optional.add(id(inner))
    return optional


def _top_level_imports(path: Path) -> list[tuple[int, str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    optional = _optional_import_nodes(tree)
    found = []
    for node in ast.walk(tree):
        if id(node) in optional:
            continue
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((node.lineno, alias.name.split(".")[0]))
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.append((node.lineno, node.module.split(".")[0]))
    return found


@pytest.mark.parametrize("path", _python_sources(), ids=lambda p: str(p.relative_to(REPO_ROOT)))
def test_source_compiles(path: Path) -> None:
    compile(path.read_text(encoding="utf-8"), str(path), "exec")


# Imports known to point outside this repo. Each entry is a legacy experiment environment
# from the author's old `實驗/` folder, reachable only when a case file names that env.
# They are scheduled for removal in refactor Phase 1 (issue #15); remove entries as they go.
KNOWN_LEGACY_IMPORTS = {
    ("tools/judge1/core/箱子_inner.py", "pack_format"),
    ("tools/judge1/core/箱子_inner.py", "question_producer"),
    ("tools/judge1/core/箱子_inner.py", "condition_label"),
    ("tools/judge1/core/箱子_inner.py", "md_hook"),
    ("tools/judge1/core/箱子_inner.py", "bolt_lines"),
    ("tools/judge1/core/箱子_inner.py", "系統檢查"),
}

# Declared in `pyproject.toml` [project.optional-dependencies] dev.
DEV_DEPENDENCIES = {"pytest", "hypothesis", "bandit"}


def test_all_imports_resolve() -> None:
    local = _local_module_names()
    stdlib = set(sys.stdlib_module_names)
    missing = []
    for path in _python_sources():
        rel = path.relative_to(REPO_ROOT).as_posix()
        for lineno, name in _top_level_imports(path):
            if name in local or name in stdlib or name == "__future__" or name in DEV_DEPENDENCIES:
                continue
            if (rel, name) in KNOWN_LEGACY_IMPORTS:
                continue
            if importlib.util.find_spec(name) is not None:
                continue
            missing.append(f"{path.relative_to(REPO_ROOT)}:{lineno} imports '{name}'")
    assert not missing, "Unresolvable imports:\n" + "\n".join(missing)


SCRIPT_REF = re.compile(r"""["']([^"'\s/{}]+\.(?:py|sh))["']""")


def test_scripts_run_by_name_exist() -> None:
    """Scripts that the CLI and 送.sh launch by file name must exist under tools/."""
    existing = {p.name for p in TOOLS.rglob("*") if p.is_file()}
    launchers = [TOOLS / "cli" / "server.py", TOOLS / "judge1" / "送.sh"]
    # Names that are created at run time, not shipped with the harness.
    generated = {"寫_code.py", "假的.py", "inner.py", "f.py", "x.py", "examples.py", "md_input.py"}
    missing = []
    for launcher in launchers:
        text = launcher.read_text(encoding="utf-8")
        refs = set(SCRIPT_REF.findall(text))
        refs |= set(re.findall(r'\$\(dirname "\$0"\)/([^"\s]+\.(?:py|sh))', text))
        for ref in sorted(refs - generated):
            if ref not in existing:
                missing.append(f"{launcher.relative_to(REPO_ROOT)} refers to missing script '{ref}'")
    assert not missing, "\n".join(missing)


def _clean_env(tmp_path: Path) -> dict[str, str]:
    home = tmp_path / "home"
    data = tmp_path / "data"
    home.mkdir()
    data.mkdir()
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "USERPROFILE": str(home),
        "ZUNFT_DATA_DIR": str(data),
        "ZUNFT_LANG": "en",
        "LANG": "C.UTF-8",
        "PYTHONIOENCODING": "utf-8",
    }


@pytest.mark.parametrize("command", [t["name"] for t in mcp_server.TOOLS])
def test_every_command_has_help(command: str, tmp_path: Path) -> None:
    res = subprocess.run(
        [sys.executable, str(CLI_BIN), command, "--help"],
        env=_clean_env(tmp_path),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert res.returncode == 0, res.stderr
    assert f"Usage: zunft {command}" in res.stdout or f"Usage: {CLI_BIN.name} {command}" in res.stdout
