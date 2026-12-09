"""寫_architect_direct.py：零工具迴圈的 Prompt-to-Prompt Architect（系統打包 → 2 次直接呼叫 → 系統驗 KP2）。

使用 `===FILE: <檔名>===` 分段輸出（避免多行 Rust/Python 程式碼塞進 JSON 造成跳脫字元錯誤）。
支援後端（JUDGE1_ARCH_BACKEND）：deepseek（預設）、bolt、inkling、flint。
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "core"))

import arch_structured  # noqa: E402
import design_patcher  # noqa: E402
import zunft_config  # noqa: E402
import 函式清單  # noqa: E402
import 已有的函式  # noqa: E402
import 關鍵點 as KP  # noqa: E402

BACKENDS = {
    "deepseek": ("http://127.0.0.1:8789/api/v1/chat/completions", "deepseek/deepseek-v4.1-flash-1017", "DeepSeek 1017 (direct)"),
    "bolt": ("http://127.0.0.1:8011/v1/chat/completions", "bolt", "NVIDIA Bolt (local direct)"),
    "inkling": ("http://127.0.0.1:8081/v1/chat/completions", "inkling", "Inkling 2 Mini (local direct)"),
    "flint": ("http://127.0.0.1:8071/v1/chat/completions", "flint", "Flint 40B (local direct)"),
    "gemma4": ("http://127.0.0.1:8019/v1/chat/completions", "gemma4", "Gemma 4 E4B (local direct)"),
}
FILE_HDR_RE = re.compile(r"^===FILE:\s*([^\n=]+?)\s*===\s*$", re.M)


def _backend_cfg() -> tuple[str, str, str, str]:
    explicit = os.environ.get("JUDGE1_ARCH_BACKEND", "").strip().lower()
    if not explicit:
        slot = zunft_config.get_slot("architect")
        if slot.get("url") and slot.get("model"):
            url = zunft_config.validate_http_url(str(slot["url"]), "models.architect.url")
            model = str(slot["model"]).strip()
            key = zunft_config.resolve_api_key(slot, "architect") or "none"
            label = str(slot.get("label") or f"{model} (zunft.toml)")
            return url, model, key, label
    name = explicit or "deepseek"
    if name not in BACKENDS:
        raise ValueError(f"不支援的後端：{name}（可選：{', '.join(BACKENDS)}）")
    url, model, label = BACKENDS[name]
    url = zunft_config.validate_http_url(url, f"architect backend {name}")
    key = "none"
    if name == "deepseek":
        key = zunft_config.resolve_api_key({}, "architect")
    return url, model, key, label


DEFAULT_MAX_TOKENS = int(os.environ.get("JUDGE1_DIRECT_MAX_TOKENS", "32768"))


def _step_down_effort(cur: str | None) -> str | None:
    order = ["high", "medium", "low", None]
    try:
        idx = order.index(cur)
        return order[min(idx + 1, len(order) - 1)]
    except ValueError:
        return None


def _chat_text(url: str, model: str, api_key: str, system: str, user: str, max_tokens: int = DEFAULT_MAX_TOKENS, effort: str | None = "medium", response_format: dict | None = None) -> tuple[str, dict]:
    url = zunft_config.validate_http_url(url, "architect chat url")
    cur_effort = effort
    data = {}
    for _try in range(3):
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
        if "8789" in url and cur_effort:
            payload["reasoning"] = {"effort": cur_effort}
        if response_format is not None:
            payload["response_format"] = response_format
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        )
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        msg = data["choices"][0]["message"]
        content = (msg.get("content") or "").strip()
        if content:
            return content, (data.get("usage") or {})
        finish = data["choices"][0].get("finish_reason")
        if finish == "length":
            cur_effort = _step_down_effort(cur_effort)
        time.sleep(1)
    raise ValueError(f"模型回傳空 content（finish_reason={data.get('choices', [{}])[0].get('finish_reason')}）")


def _parse_files(text: str) -> dict[str, str]:
    matches = list(FILE_HDR_RE.finditer(text))
    if not matches:
        raise ValueError("模型輸出未包含 `===FILE: <name>===` 區塊")
    out = {}
    for i, m in enumerate(matches):
        fname = m.group(1).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        body = re.sub(r"\n===END===\s*$", "", body).strip()
        if body.startswith("```"):
            body = re.sub(r"^```[A-Za-z0-9_-]*\n", "", body)
            body = re.sub(r"\n```\s*$", "", body)
        out[fname] = body
    return out


def _write_blocks(folder: Path, blocks: dict[str, str], allowed_shared: str) -> None:
    for fname, body in blocks.items():
        base = Path(fname).name
        if base not in (allowed_shared, "設計.md", "假的.py") and not (base.startswith("cases_") and base.endswith(".json")):
            continue
        if base.endswith(".json"):
            try:
                obj = json.loads(body)
            except json.JSONDecodeError as e:
                raise ValueError(f"[ARCHITECT] {base} JSON 格式錯誤：{e}") from e
            (folder / base).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        else:
            (folder / base).write_text(body.rstrip() + "\n", encoding="utf-8")


def _pack_context(folder: Path) -> str:
    parts = [f"## 原話.md\n{(folder / '原話.md').read_text(encoding='utf-8').strip()}"]
    ext = folder / "外面"
    if ext.is_dir():
        for p in sorted(ext.rglob("*")):
            if not p.is_file():
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if len(txt) > 4000:
                txt = txt[:4000] + "\n... (truncated)"
            parts.append(f"## 外面/{p.relative_to(ext)}\n{txt.strip()}")
    earlier = 已有的函式.earlier_parts(folder)
    if earlier:
        lines = []
        for ep in earlier:
            for fn_name, code, prm in 已有的函式.part_functions(ep):
                t = 已有的函式.task_of(prm)
                lines.append(f"- [{ep.name}] {已有的函式.signature(code, fn_name)} | gets: {t.get('gets', '')} -> returns: {t.get('returns', '')}")
        if lines:
            parts.append("## 上游單元已有函式\n" + "\n".join(lines))
    return "\n\n".join(parts)


def run_direct(folder_str: str, feedback: str = "", only_fns: list[str] | None = None) -> str:
    folder = Path(folder_str).expanduser().resolve()
    print(KP.check_prep(folder), flush=True)
    lang = KP.parse_mode(folder)["language"]
    shared_file = {"python": "import.txt", "rust": "型別.rs", "c": "型別.h"}[lang]
    locked = 函式清單.record_of(folder)
    law_note = f"\nLocked function list (do NOT add/remove/rename): {locked['函式']}" if locked else ""
    only_list = [x.strip() for x in (only_fns or []) if x.strip()]
    orig_design = (folder / "設計.md").read_text(encoding="utf-8") if (only_list and (folder / "設計.md").is_file()) else ""
    url, model, key, label = _backend_cfg()
    use_structured_spec = (model == "gemma4")
    use_structured_cases = (model == "gemma4")
    ctx = _pack_context(folder)

    t0 = time.time()
    tot_in = tot_out = calls = 0

    def _call(sys_p: str, usr_p: str, effort: str = "medium") -> dict[str, str]:
        nonlocal tot_in, tot_out, calls
        calls += 1
        txt, u = _chat_text(url, model, key, sys_p, usr_p, effort=effort)
        tot_in += int(u.get("prompt_tokens") or 0)
        tot_out += int(u.get("completion_tokens") or 0)
        return _parse_files(txt)

    def _call_json(sys_p: str, usr_p: str, schema_obj: dict) -> dict:
        nonlocal tot_in, tot_out, calls
        rf = {"type": "json_schema", "json_schema": schema_obj}
        calls += 1
        txt, u = _chat_text(url, model, key, sys_p, usr_p, effort="low", response_format=rf)
        tot_in += int(u.get("prompt_tokens") or 0)
        tot_out += int(u.get("completion_tokens") or 0)
        return json.loads(txt)

    def _valid_case_fns(fns: list[str]) -> list[str]:
        ok = []
        for fn_name in fns:
            p = folder / f"cases_{fn_name}.json"
            if not p.is_file():
                continue
            try:
                obj = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(obj.get("題"), list) and len(obj["題"]) >= 2:
                    ok.append(fn_name)
            except Exception:
                pass
        return ok

    # Step 1: Design (shared_file + 設計.md)
    if use_structured_spec and not orig_design:
        total_reqs = len(re.findall(r"(?m)^\s*\d+\.\s+", (folder / "原話.md").read_text(encoding="utf-8")))
        sys1_e4b = (
            f"You are the judge1.0 Architect for unit `{folder.name}` ({lang}). Output ONLY JSON matching the schema.\n"
            "- `imports`: stdlib imports and static constants only (NEVER define functions).\n"
            "- `functions`: list every function with `name`, `gets` (comma-separated typed params like `a: str | None, b: int`, always mark `| None` when None is allowed), `returns`, `steps` (exact rules & exact error strings, NO code blocks), `example` (include None/edge cases).\n"
            f"- `req_map`: cover ALL requirements 1..{total_reqs} from 原話.md."
        )
        spec_obj = _call_json(sys1_e4b, f"{ctx}{law_note}\n\n{feedback}\n\nOutput the unit spec JSON now.", arch_structured.spec_schema(True))
        design_md, missing_reqs = arch_structured.render_design_md(folder.name, spec_obj, total_reqs)
        if missing_reqs:
            print(f"[gemma4 Architect] 需求缺漏 {missing_reqs}，補齊重產規格...", flush=True)
            spec_obj = _call_json(sys1_e4b, f"{ctx}{law_note}\n\nPrevious spec missed requirement IDs: {missing_reqs}. Cover ALL requirements 1..{total_reqs}.", arch_structured.spec_schema(True))
            design_md, _ = arch_structured.render_design_md(folder.name, spec_obj, total_reqs)
        (folder / shared_file).write_text((spec_obj.get("imports") or "").rstrip() + "\n", encoding="utf-8")
        (folder / "設計.md").write_text(design_md, encoding="utf-8")
    else:
        sys1 = (
            f"You are the judge1.0 Architect for unit `{folder.name}` ({lang}).\n"
            f"Output ONLY file blocks formatted as:\n===FILE: {shared_file}===\n...\n===FILE: 設計.md===\n...\n===END===\n"
            "Critical downstream facts:\n"
            f"- `{shared_file}` MUST contain ONLY shared structs/enums/traits/imports — NEVER define functions in `{shared_file}`.\n"
            f"- Code Builder ONLY sees `{shared_file}` and `prompt_<fn>.txt` (compiled from `設計.md`). It NEVER sees `cases_<fn>.json`.\n"
            "- The test runner checks exact equality (`got == expected`). Any exact string (including `Err(...)` text or output format) you plan to assert in cases MUST be written explicitly in `設計.md`.\n"
            "- Each `### <fn>` is compiled and tested in isolation — there is no hidden helper file; list EVERY function you plan to call as its own `### <fn>` with exact single-line headers `- 拿到：...`, `- 交出：...`, `- 要做的事：...`, `- 例子：...`. Always mark nullable params explicitly (e.g. `list | None`) in `- 拿到：` and include None/edge examples in `- 例子：`. Keep each function small and simple (Rust: <=40 lines, <=10 branches; Python: <=25 lines, <=6 branches).\n"
            "- Micro-structure discipline (aligned with `architect` Skill): choose the simplest data representation using basic programming common sense and stdlib idioms (e.g., lookup dicts over branch chains, `sum()`/`next()`/comprehensions over verbose temp-var loops, compact dict literals over redundant 1-use variables) so Code Builder naturally lands well under the line/branch limit without cramming.\n"
            "- Before finalizing `設計.md`, dry-run one concrete input end-to-end across your functions: if input format and display format differ (e.g. `YYYYMM` vs `YYYY-MM`), state explicitly which function converts it and keep all specs and examples 100% consistent."
        )
        only_note = (
            f"\nPARTIAL UPDATE ONLY: Output ONLY the revised `### <fn>` sections for {only_list} in `設計.md` (and updated `{shared_file}` if needed). All other functions are locked verbatim.\nCurrent 設計.md:\n{orig_design}"
            if orig_design
            else ""
        )
        usr1 = f"{ctx}{law_note}{only_note}\n\n{feedback}\n\nOutput `===FILE: {shared_file}===` and `===FILE: 設計.md===` now."
        blocks1 = _call(sys1, usr1, effort="low")
        if orig_design and "設計.md" in blocks1:
            blocks1["設計.md"] = design_patcher.merge_design_sections(orig_design, blocks1["設計.md"], only_list)
        _write_blocks(folder, blocks1, shared_file)

    # Step 2: Cases (gemma4 走單函式 JSON Schema 多段續跑；DeepSeek 等維持 3 函式一批)
    design_txt = (folder / "設計.md").read_text(encoding="utf-8")
    shared_txt = (folder / shared_file).read_text(encoding="utf-8") if (folder / shared_file).is_file() else ""
    all_fns = [f["name"] for f in KP.parse_design_md(design_txt, strict=False)["functions"]]
    target_fns = [f for f in all_fns if f in set(only_list)] if orig_design else all_fns
    sys2 = (
        f"You are the judge1.0 Architect writing test cases for unit `{folder.name}` ({lang}).\n"
        "Output ONLY file blocks formatted as:\n===FILE: cases_<fn>.json===\n{\"函式\": \"<fn>\", \"題\": [{\"名字\": \"...\", \"參數\": [...], \"預期\": ...}]}\n===END===\n"
        "Rules:\n"
        "- Emit one `===FILE: cases_<fn>.json===` block for EACH requested function (>= 2 cases each).\n"
        "- For Rust/C, every element of `參數` and `預期` MUST be a valid code expression string matching the exact parameter/return types in `設計.md` and `型別.rs`.\n"
        "- For Python, use pure JSON values.\n"
        "- For Python exception cases, set `預期` to `{\"丟出\": \"<ExcType>\", \"訊息\": \"<exact message>\"}` (NEVER a plain string like `\"ValueError: ...\"`).\n"
        "- ONLY assert exact strings that are explicitly specified in `設計.md`.\n"
        "- Trace EVERY case's `參數` through that function's validation rules and branches in `設計.md` so `預期` never contradicts the spec."
    )

    def _emit_cases(fn_list: list[str], resume: bool) -> None:
        if use_structured_cases:
            todo = arch_structured.pending_case_fns(fn_list, _valid_case_fns(fn_list) if resume else [])
            sys2_one = (
                f"You are the judge1.0 Architect writing test cases for ONE function in `{folder.name}` ({lang}).\n"
                "Output ONLY valid JSON matching the schema (>= 2 cases). Match exact parameter count and types from `設計.md`."
            )
            for fn_name in todo:
                usr2_one = f"## {shared_file}\n{shared_txt}\n\n## 設計.md\n{design_txt}\n\nGenerate JSON test cases ONLY for function `{fn_name}`."
                obj = _call_json(sys2_one, usr2_one, arch_structured.cases_schema(True))
                obj["函式"] = fn_name
                (folder / f"cases_{fn_name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        else:
            for i in range(0, len(fn_list), 3):
                batch = fn_list[i:i + 3]
                usr2 = f"## {shared_file}\n{shared_txt}\n\n## 設計.md\n{design_txt}\n\nOutput `cases_<fn>.json` blocks ONLY for these functions: {batch}"
                _write_blocks(folder, _call(sys2, usr2, effort="low"), shared_file)

    _emit_cases(target_fns, resume=not orig_design)

    # Verify KP2 (at most 1 repair round if check_design fails)
    for attempt in range(2):
        try:
            scaf_msg = KP.scaffold_prompts(folder, overwrite=True, only_fns=only_list if orig_design else None)
            all_now = [f["name"] for f in KP.parse_design_md((folder / "設計.md").read_text(encoding="utf-8"), strict=False)["functions"]]
            missing_cases = arch_structured.pending_case_fns(all_now, _valid_case_fns(all_now))
            if missing_cases:
                design_txt = (folder / "設計.md").read_text(encoding="utf-8")
                shared_txt = (folder / shared_file).read_text(encoding="utf-8") if (folder / shared_file).is_file() else ""
                _emit_cases(missing_cases, resume=False)
            gate_msg = KP.check_design(folder)
            break
        except ValueError as err:
            if attempt == 1:
                raise
            rep_sys = (
                f"Fix the Key Point 2 check-design error for `{folder.name}` ({lang}). "
                "Output ONLY the modified file blocks using `===FILE: <name>===` ... `===END===`."
            )
            rep_usr = (
                f"Error:\n{err}\n\nCurrent {shared_file}:\n{shared_txt}\n\nCurrent 設計.md:\n{design_txt}\n\n"
                f"Existing case files: {sorted(p.name for p in folder.glob('cases_*.json'))}"
            )
            rep_blocks = _call(rep_sys, rep_usr)
            if orig_design and "設計.md" in rep_blocks:
                rep_blocks["設計.md"] = design_patcher.merge_design_sections(orig_design, rep_blocks["設計.md"], only_list)
            _write_blocks(folder, rep_blocks, shared_file)
            design_txt = (folder / "設計.md").read_text(encoding="utf-8")
            shared_txt = (folder / shared_file).read_text(encoding="utf-8") if (folder / shared_file).is_file() else ""

    dt = round(time.time() - t0, 1)
    est = (tot_in * 0.27 + tot_out * 1.10) / 1_000_000 if "DeepSeek" in label else 0.0
    mode_tag = f"｜only={','.join(only_list)}" if orig_design else ""
    return (
        f"{scaf_msg}\n{gate_msg}\n"
        f"[Direct Architect 完成｜模型：{label}{mode_tag}｜呼叫：{calls} 次｜耗時：{dt}s｜tokens: in={tot_in:,} out={tot_out:,}｜估計：${est:.4f}]"
    )


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit("用法：python3 寫_architect_direct.py <單元資料夾> [--only fn1,fn2] [說明]")
    folder_arg = args[0]
    only_fns = None
    rest = []
    i = 1
    while i < len(args):
        if args[i] == "--only" and i + 1 < len(args):
            only_fns = [x.strip() for x in args[i + 1].split(",") if x.strip()]
            i += 2
        elif args[i].startswith("--only="):
            only_fns = [x.strip() for x in args[i].split("=", 1)[1].split(",") if x.strip()]
            i += 1
        else:
            rest.append(args[i])
            i += 1
    try:
        print(run_direct(folder_arg, " ".join(rest).strip(), only_fns=only_fns))
    except Exception as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
