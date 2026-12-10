"""Tests for [models.gate] command/API dispatch and structure_map rule loading in zunft gate diff."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from zunft.scout import gate


def _git(repo: Path, *args: str) -> None:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Tester",
        "GIT_AUTHOR_EMAIL": "tester@example.com",
        "GIT_COMMITTER_NAME": "Tester",
        "GIT_COMMITTER_EMAIL": "tester@example.com",
    }
    res = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env)
    assert res.returncode == 0, res.stderr


def test_gate_diff_dispatches_to_command_slot_with_structure_map(tmp_path: Path, monkeypatch):
    repo = tmp_path / "big_app"
    repo.mkdir()
    _git(repo, "init")
    (repo / "structure_map.md").write_text("# big_app\n## 4. Units\n1. core (lang: python | deps: none): pure\n", encoding="utf-8")
    (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "init")

    # Modify app.py so git diff HEAD is non-empty
    (repo / "app.py").write_text("x = 2\n", encoding="utf-8")

    cfg = tmp_path / "zunft.toml"
    cfg.write_text(
        '[zunft]\nlang = "en"\nmode = "cloud"\n\n'
        '[models.gate]\nmode = "command"\ncommand = ["claude", "-p", "--tools", "", "--setting-sources", "project"]\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("ZUNFT_CONFIG", str(cfg))

    captured: dict[str, str] = {}

    def _fake_cmd(slot, sys_p, usr_p, label="gate"):
        captured["label"] = label
        captured["cmd0"] = slot["command"][0]
        captured["usr_p"] = usr_p
        return json.dumps({"checks": [{"rule_id": "R1", "result": "PASS", "evidence": "safe edit"}]}), 1.2

    monkeypatch.setattr(gate.command_backend, "validate_command_slot", lambda slot, label="gate": None)
    monkeypatch.setattr(gate.command_backend, "run_command_slot", _fake_cmd)
    monkeypatch.setattr(gate, "_ensure_server", lambda: (_ for _ in ()).throw(AssertionError("should not touch local GPU")))

    out = gate.run_gate_diff(str(repo))
    assert out.startswith("VERDICT: PASS")
    assert "[gate-diff:command:claude]" in out
    assert captured["label"] == "gate"
    assert captured["cmd0"] == "claude"
    assert "STRUCTURE MAP (structure_map.md):" in captured["usr_p"]
    assert "GIT DIFF:" in captured["usr_p"]
