"""寫_architect_dsh.py：將 Architect 交給 dsh / 本機 AI 執行（兩端守關鍵點、中間完全自由、失敗即停不重試）。

關鍵檢查點：
  1. 入口門檻：`KP.check_prep(folder)`（比對產品驗收.json 並驗施工準備）。
  2. 中間自由：Architect 自由讀檔、自由思考、跑 `compare-save` 比較結構、寫 `設計.md` 與 `cases_<fn>.json`。
  3. System 幫手＋出口門檻：`KP.scaffold_prompts(folder, overwrite=True)` 標準化 Prompt 格式 → `KP.check_design(folder)` 檢查通過才放行；未過當場停下回報錯誤。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent / "core"))

import 函式清單  # noqa: E402
import 已有的函式  # noqa: E402
import 關鍵點 as KP  # noqa: E402

DSH = os.environ.get("ZUNFT_DSH_BIN") or str(Path.home() / "Projects" / "dsh-app" / "node_modules" / ".bin" / "dsh")
PATCH_DEEPSEEK = str(HERE / "dsh_deepseek.patch.yml")
PATCH_INKLING = str(HERE / "dsh_inkling.patch.yml")
PATCH_MCP = str(HERE / "dsh_工人.patch.yml")
HARNESS_BIN_DIR = str((HERE.parent / "cli" / "bin") if (HERE.parent / "cli" / "bin").is_dir() else (HERE.parent / "出口" / "bin"))
TIMEOUT_SECS = int(os.environ.get("JUDGE1_ARCH_SECONDS", "600"))
REPAIR_TIMEOUT_SECS = int(os.environ.get("JUDGE1_ARCH_REPAIR_SECONDS", "120"))


def _dsh_patch() -> tuple[str, str]:
    backend = os.environ.get("JUDGE1_ARCH_BACKEND", "deepseek").strip().lower()
    if backend in ("inkling", "local"):
        return PATCH_INKLING, "本機 AI (inkling)"
    return PATCH_DEEPSEEK, "DeepSeek 1017 (dsh)"


def _run_dsh(folder: Path, prompt: str, log_path: Path, timeout_secs: int = TIMEOUT_SECS) -> int:
    patch, _ = _dsh_patch()
    key_path = Path.home() / ".config" / "openrouter" / "key"
    or_key = key_path.read_text(encoding="utf-8").strip() if key_path.exists() else ""
    env = dict(
        os.environ,
        OPENROUTER_API_KEY=or_key,
        BOLT_API_KEY="none",
        DSH_TELEMETRY_DISABLED="1",
        DSH_TELEMETRY_MODE="DISABLED",
        PATH=f"{HARNESS_BIN_DIR}:{os.environ.get('PATH', '')}",
    )
    cmd = [
        DSH,
        "--profile", "headless",
        "--patch", patch,
        "--patch", PATCH_MCP,
        "--permission-mode", "workspace-write",
        "--approval-policy", "never",
        "--json", prompt,
    ]
    with open(log_path, "w", encoding="utf-8") as out:
        try:
            done = subprocess.run(
                cmd, cwd=str(folder), env=env,
                stdout=out, stderr=subprocess.DEVNULL, timeout=timeout_secs,
            )
            return done.returncode
        except subprocess.TimeoutExpired:
            return 124


def _earlier_fns_summary(folder: Path) -> str:
    parts = 已有的函式.earlier_parts(folder)
    if not parts:
        return ""
    lines = ["\nUpstream functions from earlier units (system auto-injects both direct function names AND `<unit>.<fn>` module namespace):"]
    for p in parts:
        for fn_name, code, prm in 已有的函式.part_functions(p):
            t = 已有的函式.task_of(prm)
            lines.append(
                f"  - [{p.name}] {已有的函式.signature(code, fn_name)} | gets: {t.get('gets', '')} -> returns: {t.get('returns', '')}"
            )
    return "\n".join(lines) + "\n" if len(lines) > 1 else ""


def _build_prompt(folder: Path, lang: str, feedback: str, only_fns: list[str] | None = None) -> str:
    shared_file = {"python": "import.txt", "rust": "型別.rs", "c": "型別.h"}[lang]
    locked = 函式清單.record_of(folder)
    law_note = f"\nLaw (locked function list — do NOT add/remove/rename): {locked['函式']}\n" if locked else ""
    only_note = f"\nScoped edit — ONLY modify these functions (do NOT touch other functions): {only_fns}\n" if only_fns else ""
    fb_note = f"\nContext / feedback:\n{feedback}\n" if feedback else ""
    return f"""You are the judge1.0 Architect for unit `{folder.name}` ({lang}).
Read `原話.md` (and `外面/` if present).{_earlier_fns_summary(folder)}{law_note}{only_note}{fb_note}
How downstream (Key Point 3: Code Builder + test runner) actually uses your output:
- Code Builder ONLY sees `{shared_file}` and `prompt_<fn>.txt` (compiled from `設計.md`). It NEVER sees `cases_<fn>.json`.
- The test runner checks exact equality (`got == expected`) against `cases_<fn>.json`. Any exact string (including `Err(...)` text or special input encoding) asserted in `cases_<fn>.json` MUST be visible in `設計.md` / `prompt_<fn>.txt`.
- Each `### <fn>` is compiled and tested in isolation — there is no hidden helper file; every function you plan to call must be listed as its own `### <fn>` (or in upstream units / `{shared_file}`).
- Decomposition: do NOT pack parsing + filtering + aggregation into 1-2 giant functions; split multi-step work into small, single-responsibility `### <fn>` helpers (Rust: <=40 lines, <=10 branches; Python: <=25 lines, <=6 branches).
- Integrity: NEVER delete `Err(...)` cases or invent fake sample data just to pass `check-design`. Every `Result<...>` function MUST have both `Ok(...)` and `Err(...)` cases grounded in real data from `外面/`.
- Rust precheck compiles `let _ = got == (<預期>);` directly, so every `參數` and `預期` in `cases_<fn>.json` MUST be a valid Rust code expression string (e.g. `"Ok(...)"`, `"Err(\"...\" .to_string())"`).

You have complete freedom in the design zone — deliver what Key Point 2 (`harness check-design`) checks:
1. `{shared_file}`: shared imports / types. (For Python, use JSON-serializable parameter/return types.)
2. `設計.md`: list EVERY function you plan to call as `### <fn>` with `- 拿到：`, `- 交出：`, `- 要做的事：`.
3. `cases_<fn>.json` (and `假的.py` if `{{"$假的": "mock_fn"}}` mocks are needed): `{{"函式": "<fn>", "題": [{{"名字": "...", "參數": [...], "預期": ...}}]}}` with >= 2 cases matching the signature (Rust/C: code strings; Python: JSON values).
4. Optional tool `harness compare-save`: use ONLY if you want to check whether a tricky function stays simple.
5. Run `harness scaffold-prompts .` and `harness check-design .` early and whenever you update a function, and glance at the generated `prompt_<fn>.txt` to make sure a Code Builder seeing ONLY that prompt can pass `cases_<fn>.json`. Stop as soon as `check-design` passes."""


def run_architect(folder_str: str, feedback: str = "", only_fns: list[str] | None = None) -> str:
    folder = Path(folder_str).expanduser().resolve()
    print(KP.check_prep(folder))
    lang = KP.parse_mode(folder)["language"]
    _, label = _dsh_patch()
    log_dir = Path("/tmp/judge1_arch_dsh") / folder.name
    log_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    is_repair = feedback.strip().startswith("報告")
    t_limit = REPAIR_TIMEOUT_SECS if is_repair else TIMEOUT_SECS
    rc = _run_dsh(folder, _build_prompt(folder, lang, feedback, only_fns=only_fns), log_dir / "architect.jsonl", timeout_secs=t_limit)
    if is_repair and rc == 124:
        raise ValueError(f"Architect 重修超過短熔斷上限（{t_limit}s），結構可能過於複雜，請退回 Maintainer 檢視切分")
    scaf_msg = KP.scaffold_prompts(folder, overwrite=bool(only_fns), only_fns=only_fns)
    gate_msg = KP.check_design(folder)
    return f"{scaf_msg}\n{gate_msg}\n[Architect 完成｜模型：{label}｜耗時：{round(time.time() - t0, 1)}s]"


def main():
    args = sys.argv[1:]
    only_fns = None
    if "--only" in args:
        i = args.index("--only")
        if i + 1 >= len(args):
            sys.exit("用法：python3 寫_architect_dsh.py [--only fn1,fn2] <單元資料夾> [說明]")
        only_fns = [x.strip() for x in args[i + 1].split(",") if x.strip()]
        args = args[:i] + args[i + 2:]
    if len(args) < 1:
        sys.exit("用法：python3 寫_architect_dsh.py [--only fn1,fn2] <單元資料夾> [說明]")
    try:
        print(run_architect(args[0], " ".join(args[1:]).strip(), only_fns=only_fns))
    except ValueError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
