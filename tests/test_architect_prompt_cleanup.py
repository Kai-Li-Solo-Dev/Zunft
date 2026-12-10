"""Regression tests for stateless Architect prompt cleanup and KP3 complexity feedback."""
from __future__ import annotations

from pathlib import Path

from zunft.pipeline import architect_direct as arch_direct
from zunft.pipeline import kp_build


def test_stateless_architect_contract_has_no_impossible_cli_commands():
    py_note = arch_direct._load_architect_skill_excerpt("python")
    assert "Architect" in py_note
    assert "CCN <= 6" in py_note
    assert "<= 25 lines" in py_note
    # Must NOT ask a tool-less Architect to run CLI commands or compare-save
    assert "compare-save" not in py_note
    assert "zunft check-prep" not in py_note
    assert "zunft audit" not in py_note

    rs_note = arch_direct._load_architect_skill_excerpt("rust")
    assert "CCN <= 10" in rs_note
    assert "<= 40 lines" in rs_note


def test_kp3_complexity_diagnosis_omits_compare_save_and_gives_exact_only_command(tmp_path: Path):
    unit = tmp_path / "demo_unit"
    unit.mkdir()
    drift = {
        "drift_warnings": [],
        "over_limit": [("check_paths", "路數 17 > 6"), ("parse_z", "路數 8 > 6")],
    }
    msg = kp_build.diagnose_failure(unit, failed_fns=[], drift_info=drift)
    assert "compare-save" not in msg
    assert "check_paths（簡單分數超線：路數 17 > 6）" in msg
    assert f"Next: zunft architect {unit.resolve()} --only check_paths,parse_z" in msg
    assert "check_paths (路數 17 > 6); parse_z (路數 8 > 6)" in msg
