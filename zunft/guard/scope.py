"""Single-task change-boundary guard (Brownfield / Scope-Locked Mode).

Zero-LLM-cost, fail-closed boundary enforcement for adding new units or
changes into an existing codebase without touching neighbor files:
- Scope lock lives per-worktree in `<git-dir>/zunft-scope.json` (outside the
  working tree, so working-tree edits or `zunft rules` cannot tamper with it).
- All scope violations and lock removals are recorded in an append-only
  `<git-dir>/zunft-scope-events.jsonl` audit log (`FLAG` / `BLOCK`).
- Commit-time `[BLOCK]` events trigger a best-effort desktop notification so
  the human owner is alerted immediately.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SCOPE_FILENAME = "zunft-scope.json"
EVENTS_FILENAME = "zunft-scope-events.jsonl"


def _norm_path(raw: str) -> str:
    text = raw.strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text.lstrip("/")


def _glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Translate a POSIX path glob to regex (* stays within one segment; ** crosses /)."""
    pat = _norm_path(pattern)
    if pat.endswith("/"):
        pat = pat + "**"
    out: list[str] = ["^"]
    i = 0
    n = len(pat)
    while i < n:
        if pat[i:i + 3] == "**/":
            out.append("(?:[^/]+/)*")
            i += 3
        elif pat[i:i + 2] == "**":
            out.append(".*")
            i += 2
        elif pat[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pat[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pat[i]))
            i += 1
    out.append("$")
    return re.compile("".join(out))


def match_scope_pattern(path: str, pattern: str) -> bool:
    """Strictly match a repo-relative POSIX path against a glob pattern."""
    clean_path = _norm_path(path)
    clean_pat = _norm_path(pattern)
    if not clean_path or not clean_pat:
        return False
    return _glob_to_regex(clean_pat).match(clean_path) is not None


def check_paths(
    touched: list[str],
    allow: list[str] | None = None,
    forbid: list[str] | None = None,
) -> dict[str, Any]:
    """Check touched paths against forbid (highest priority) and allow lists."""
    allow_list = [p for p in (allow or []) if p and p.strip()]
    forbid_list = [p for p in (forbid or []) if p and p.strip()]
    forbidden: list[str] = []
    out_of_scope: list[str] = []
    for raw in sorted({_norm_path(p) for p in touched if p and p.strip()}):
        if any(match_scope_pattern(raw, pat) for pat in forbid_list):
            forbidden.append(raw)
        elif allow_list and not any(match_scope_pattern(raw, pat) for pat in allow_list):
            out_of_scope.append(raw)
    return {
        "ok": not forbidden and not out_of_scope,
        "forbidden": forbidden,
        "out_of_scope": out_of_scope,
    }


def _git_dir(repo: Path | None = None) -> Path:
    cmd = ["git"]
    if repo is not None:
        cmd.extend(["-C", str(Path(repo).resolve())])
    cmd.extend(["rev-parse", "--path-format=absolute", "--git-dir"])
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not res.stdout.strip():
        raise ValueError(f"[SCOPE] Not a git repository: {repo or Path.cwd()}")
    return Path(res.stdout.strip())


def scope_path(repo: Path | None = None) -> Path:
    return _git_dir(repo) / SCOPE_FILENAME


def events_path(repo: Path | None = None) -> Path:
    return _git_dir(repo) / EVENTS_FILENAME


def record_event(
    level: str,
    action: str,
    message: str,
    paths: list[str] | None = None,
    repo: Path | None = None,
) -> dict[str, Any]:
    """Append an audit event (INFO / FLAG / BLOCK) to `<git-dir>/zunft-scope-events.jsonl`."""
    entry = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "level": level,
        "action": action,
        "message": message,
        "paths": sorted(paths or []),
    }
    ep = events_path(repo)
    ep.parent.mkdir(parents=True, exist_ok=True)
    with ep.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def notify_user(title: str, message: str) -> bool:
    """Best-effort desktop notification for [BLOCK] events; silent on headless/CI."""
    if os.environ.get("ZUNFT_NO_NOTIFY") == "1" or os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    summary = message[:240]
    try:
        if sys.platform.startswith("linux"):
            bin_path = shutil.which("notify-send")
            if bin_path:
                subprocess.run([bin_path, "-u", "critical", title, summary], check=False, timeout=3)
                return True
        elif sys.platform == "darwin":
            bin_path = shutil.which("osascript")
            if bin_path:
                safe_title = title.replace('"', "'")
                safe_msg = summary.replace('"', "'")
                script = f'display notification "{safe_msg}" with title "{safe_title}"'
                subprocess.run([bin_path, "-e", script], check=False, timeout=3)
                return True
    except Exception:
        return False
    return False


def load_scope(repo: Path | None = None) -> dict[str, Any] | None:
    """Load active task scope from `<git-dir>/zunft-scope.json`, or None if inactive."""
    sp = scope_path(repo)
    if not sp.is_file():
        return None
    try:
        data = json.loads(sp.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"[BLOCK] Corrupt scope lock file {sp}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"[BLOCK] Invalid scope lock structure in {sp}")
    return {
        "allow": [str(x).strip() for x in (data.get("allow") or []) if str(x).strip()],
        "forbid": [str(x).strip() for x in (data.get("forbid") or []) if str(x).strip()],
        "note": str(data.get("note") or ""),
        "set_at": str(data.get("set_at") or ""),
        "scope_file": str(sp),
    }


def set_scope(
    allow: list[str] | None = None,
    forbid: list[str] | None = None,
    note: str = "",
    repo: Path | None = None,
) -> dict[str, Any]:
    """Activate or update the per-worktree scope lock."""
    allow_clean = sorted({p.strip() for p in (allow or []) if p and p.strip()})
    forbid_clean = sorted({p.strip() for p in (forbid or []) if p and p.strip()})
    if not allow_clean and not forbid_clean:
        raise ValueError("[SCOPE] Provide at least one --allow or --forbid pattern.")
    payload = {
        "allow": allow_clean,
        "forbid": forbid_clean,
        "note": note.strip(),
        "set_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    sp = scope_path(repo)
    sp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    record_event("INFO", "scope_set", f"allow={allow_clean} forbid={forbid_clean}", repo=repo)
    return {**payload, "scope_file": str(sp)}


def clear_scope(reason: str = "", repo: Path | None = None) -> dict[str, Any]:
    """Clear the active scope lock and always leave a [FLAG] audit event."""
    sp = scope_path(repo)
    existed = sp.is_file()
    if existed:
        sp.unlink()
        msg = f"[FLAG] Scope lock cleared ({reason.strip() or 'no reason given'})"
        record_event("FLAG", "scope_clear", msg, repo=repo)
    return {"cleared": existed, "flagged": existed, "scope_file": str(sp)}


def _parse_name_status_z(raw: bytes) -> list[str]:
    entries = raw.decode(errors="surrogateescape").split("\0")
    touched: list[str] = []
    fields = iter(entries[:-1])
    for status in fields:
        src = next(fields, "")
        if status and status[0] in "RC":
            dst = next(fields, "")
            touched.extend([src, dst])
        else:
            touched.append(src)
    return [p for p in touched if p]


def collect_working_changes(repo: Path | None = None) -> list[str]:
    """Collect staged (with rename src+dst), unstaged, and untracked paths."""
    base = ["git"] + (["-C", str(Path(repo).resolve())] if repo is not None else [])
    touched: set[str] = set()
    for extra in (
        ["diff", "--cached", "--name-status", "-z", "-M", "-C"],
        ["diff", "--name-status", "-z", "-M", "-C"],
    ):
        res = subprocess.run(base + extra, capture_output=True)
        if res.returncode == 0 and res.stdout:
            touched.update(_parse_name_status_z(res.stdout))
    untracked = subprocess.run(base + ["ls-files", "--others", "--exclude-standard", "-z"], capture_output=True)
    if untracked.returncode == 0 and untracked.stdout:
        touched.update(p for p in untracked.stdout.decode(errors="surrogateescape").split("\0") if p)
    return sorted(touched)


def _format_violation_msg(prefix: str, result: dict[str, Any]) -> str:
    parts: list[str] = []
    if result["forbidden"]:
        parts.append("forbidden: " + ", ".join(result["forbidden"]))
    if result["out_of_scope"]:
        parts.append("out-of-scope: " + ", ".join(result["out_of_scope"]))
    return f"{prefix} Scope boundary violated ({'; '.join(parts)})"


def check_working_scope(repo: Path | None = None) -> dict[str, Any]:
    """Check current working-tree changes against active scope; flags violations."""
    active = load_scope(repo)
    touched = collect_working_changes(repo)
    if active is None:
        return {"active": False, "ok": True, "touched": touched, "forbidden": [], "out_of_scope": []}
    res = check_paths(touched, allow=active["allow"], forbid=active["forbid"])
    if not res["ok"]:
        bad = sorted(set(res["forbidden"] + res["out_of_scope"]))
        msg = _format_violation_msg("[FLAG]", res)
        record_event("FLAG", "scope_check_fail", msg, paths=bad, repo=repo)
    return {"active": True, **res, "touched": touched, "allow": active["allow"], "forbid": active["forbid"]}


def enforce_commit_scope(touched: list[str], repo: Path | None = None) -> None:
    """Fail-closed commit-time check; logs [BLOCK], pops desktop alert, and raises ValueError."""
    active = load_scope(repo)
    if active is None:
        return
    res = check_paths(touched, allow=active["allow"], forbid=active["forbid"])
    if res["ok"]:
        return
    bad = sorted(set(res["forbidden"] + res["out_of_scope"]))
    msg = _format_violation_msg("[BLOCK]", res)
    record_event("BLOCK", "scope_commit_block", msg, paths=bad, repo=repo)
    notify_user("Zunft [BLOCK] — Scope Violation", msg)
    raise ValueError(msg)


def recent_alerts(repo: Path | None = None, limit: int = 20) -> list[dict[str, Any]]:
    """Return recent FLAG/BLOCK scope events since the last scope_set (for status & Board)."""
    try:
        ep = events_path(repo)
    except ValueError:
        return []
    if not ep.is_file():
        return []
    alerts: list[dict[str, Any]] = []
    for line in ep.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("action") == "scope_set":
            alerts = []
        elif ev.get("level") in ("FLAG", "BLOCK"):
            alerts.append(ev)
    return alerts[-limit:]
