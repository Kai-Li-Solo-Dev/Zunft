"""Unit & 3-language end-to-end tests for mini-just (Rust -> Python -> TypeScript)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from core.plan_core import build_execution_plan, plan_order, validate_graph  # noqa: E402


def test_plan_core_dag_diamond_and_cycle_detection():
    recipes = [
        {"name": "lint", "deps": [], "commands": ["echo lint"]},
        {"name": "build", "deps": ["lint"], "commands": ["echo build"]},
        {"name": "test", "deps": ["lint", "build"], "commands": ["echo test"]},
    ]
    g = validate_graph(recipes)
    assert plan_order(g, "test") == ["lint", "build", "test"]

    plan = build_execution_plan(recipes, "test")
    assert [s["recipe"] for s in plan] == ["lint", "build", "test"]
    assert [s["step"] for s in plan] == [1, 2, 3]

    # Cycle detection
    cyc = [
        {"name": "a", "deps": ["b"], "commands": []},
        {"name": "b", "deps": ["a"], "commands": []},
    ]
    with pytest.raises(ValueError, match="cycle"):
        build_execution_plan(cyc, "a")

    # Unknown dep
    with pytest.raises(ValueError):
        validate_graph([{"name": "a", "deps": ["missing"], "commands": []}])


def test_three_language_end_to_end_pipeline():
    rustc = shutil.which("rustc")
    node = shutil.which("node")
    if not rustc or not node:
        pytest.skip("rustc and node required for 3-language E2E test")

    sample_justfile = (
        '# mini-just sample\n'
        'ver := "1.0"\n'
        'lint:\n'
        '  echo lint\n'
        'build: lint\n'
        '  echo build-{{ver}}\n'
        'test: lint build\n'
        '  echo test-{{ver}}\n'
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        rust_bin = Path(tmpdir) / "mini_just_parse"
        comp = subprocess.run(
            [rustc, "--edition", "2021", str(ROOT / "rust_cli.rs"), "-o", str(rust_bin)],
            capture_output=True, text=True, check=False,
        )
        assert comp.returncode == 0, comp.stderr

        # Stage 1: Rust parse_core
        r_out = subprocess.run(
            [str(rust_bin)], input=sample_justfile, capture_output=True, text=True, check=True
        )
        recipes = json.loads(r_out.stdout)
        assert [r["name"] for r in recipes] == ["lint", "build", "test"]

        # Stage 2: Python plan_core (diamond dedup: lint runs once)
        plan = build_execution_plan(recipes, "test")
        assert [s["recipe"] for s in plan] == ["lint", "build", "test"]
        assert plan[1]["commands"] == ["echo build-1.0"]

        # Stage 3: TypeScript view_core
        ts_out = subprocess.run(
            [node, str(ROOT / "test_view_core.ts"), "--stdin"],
            input=json.dumps(plan), capture_output=True, text=True, check=True,
        )
        view = json.loads(ts_out.stdout)
        assert view["summary"] == {
            "total_steps": 3,
            "total_commands": 3,
            "recipes": ["lint", "build", "test"],
        }
        assert view["dry_run"] == (
            "[1] lint\n  $ echo lint\n"
            "[2] build\n  $ echo build-1.0\n"
            "[3] test\n  $ echo test-1.0"
        )
