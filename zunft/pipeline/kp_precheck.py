"""KP2B：Prompt 檢查、三語言空殼 precheck 與 check_design 放行。"""
"""關鍵點：judge1.0 從 kai → Maintainer → Architect → Code Builder → System → Product 的四道標準檢查點與對帳器。

核心原則（kai 12/03）：
- 不檢查所有細節，只守關鍵檢查點（Key Points），人跟系統讀同一套標準 .md。
- Core 與 Add-on 切開：
  1. check_prep(folder)      ：kai → Maintainer → Architect 放行檢查（比對產品驗收.json 並驗施工準備）。
  2. compare_save(...)       ：Architect 事前用簡單分數比兩種草稿，超線當場紅燈擋下，過線存進 compare紀錄.json 並同步 設計.md。
  3. scaffold_prompts(folder)：System 當幫手，從 設計.md 自動生出標準 4 段式 prompt_<fn>.txt 骨架。
  4. check_design(folder)    ：Architect → Code Builder 放行檢查（單一 設計.md 解析器、法、需求覆蓋、compare 門檻、Prompt 禁塞行數、Rust/Python/C 空殼 precheck）。
  5. check_post_drift(folder)：Code Builder 跑完後，拿實際寫出的程式分數對比 compare紀錄.json，抓出超線與預估落差警告 kai 與 Maintainer，失敗時給出明確歸因路由。
"""
import ast
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
CORE_DIR = THIS_DIR / "core"
for _p in (str(THIS_DIR), str(CORE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from zunft.pipeline import case_contract_check   # noqa: E402
from zunft import paths as zunft_paths   # noqa: E402
from zunft.pipeline import function_list   # noqa: E402
from zunft.pipeline import passed_functions   # noqa: E402
from zunft import data_dir   # noqa: E402
from zunft.pipeline import exam   # noqa: E402
from zunft.metrics import complexity   # noqa: E402

COMPARE_FILE = "compare紀錄.json"
VALID_LANGS = {"python": "python", "py": "python", "rust": "rust", "c": "c"}
VALID_WRITERS = {"gemma4", "gemma4-e4b", "gemma4-base", "deepseek"}
CHEAT_LINE_RE = re.compile(
    r"(?:at\s+most|under|max(?:imum)?|fewer\s+than|no\s+more\s+than|<=)\s*\d+\s*lines"
    r"|不超過\s*\d+\s*行|最多\s*\d+\s*行",
    re.IGNORECASE,
)


from zunft.pipeline.kp_prep import *  # noqa: F401,F403
from zunft.pipeline.kp_design import *  # noqa: F401,F403

def _parse_prompt_sections(text):
    """檢查標準 4 段式 prompt_<fn>.txt：task / must_do / terms / # job:，回 (info_dict, errors)。"""
    errors = []
    if CHEAT_LINE_RE.search(text):
        errors.append("Prompt 含有壓縮行數的禁用字眼（如 `at most N lines` / `不超過 N 行`）；超線必須改資料表示法，不准用 Prompt 硬壓")
    if "# job:" not in text:
        errors.append("缺少結尾 `# job: write the ...` 段落")

    ns = {}
    code_body = "\n".join(l for l in text.splitlines() if not l.strip().startswith("#"))
    try:
        tree = ast.parse(code_body)
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                key = node.targets[0].id
                if key in ("task", "must_do", "terms"):
                    ns[key] = ast.literal_eval(node.value)
    except Exception as e:
        errors.append(f"Prompt 的 task / must_do / terms 不是合法的 Python literal 格式：{e}")
        return ns, errors

    task = ns.get("task")
    if not isinstance(task, dict):
        errors.append("缺少 `task = {...}`")
    else:
        for req_k in ("def", "gets", "returns"):
            if not str(task.get(req_k, "")).strip():
                errors.append(f"`task` 缺少非空欄位 `{req_k}`")

    must_do = ns.get("must_do")
    if not isinstance(must_do, list) or not must_do:
        errors.append("缺少非空的 `must_do = [...]`")
    else:
        for idx, item in enumerate(must_do, 1):
            if not isinstance(item, dict) or not str(item.get("what", "")).strip():
                errors.append(f"`must_do` 第 {idx} 項必須有非空的 `what`")
            elif "TODO" in str(item.get("what", "")):
                errors.append(f"`must_do` 第 {idx} 項仍留有未填完的 TODO")

    if not isinstance(ns.get("terms"), dict):
        errors.append("缺少 `terms = {...}`")

    return ns, errors


def precheck_all(folder):
    """三語言統一空殼預檢（Rust / Python / C）：檢查所有 cases_<fn>.json 存在、>= 2 題、且語法與型別合法。"""
    folder = Path(folder).expanduser().resolve()
    design_path = zunft_paths.find_design(folder)
    if not design_path.is_file():
        raise ValueError(f"找不到 {design_path}")
    parsed = parse_design_md(design_path.read_text(encoding="utf-8"), strict=True)
    if parsed["errors"]:
        raise ValueError("設計.md 格式錯誤：\n- " + "\n- ".join(parsed["errors"]))

    lang = parse_mode(folder)["language"]
    errors = []
    case_map = {}
    for fn in parsed["functions"]:
        cpath = folder / f"cases_{fn['name']}.json"
        if not cpath.is_file():
            errors.append(f"缺少假例子檔：{cpath.name}")
            continue
        try:
            cdata = json.loads(cpath.read_text(encoding="utf-8"))
        except Exception as e:
            errors.append(f"{cpath.name} JSON 語法錯誤：{e}")
            continue
        if cdata.get("函式") != fn["name"]:
            errors.append(f"{cpath.name} 的「函式」欄位為 {cdata.get('函式')!r}，應為 {fn['name']!r}")
        cases = cdata.get("題")
        if not isinstance(cases, list) or len(cases) < 2:
            errors.append(f"{cpath.name} 的「題」至少要有 2 題（涵蓋正常與邊界／錯誤），目前只有 {len(cases) if isinstance(cases, list) else 0} 題")
            continue
        if lang == "rust" and "Result<" in (fn.get("returns") or ""):
            exps = [str(it.get("預期") or "") for it in cases if isinstance(it, dict)]
            has_ok = any(e.lstrip().startswith("Ok(") for e in exps)
            has_err = any(e.lstrip().startswith("Err(") for e in exps)
            if not (has_ok and has_err):
                errors.append(
                    f"{cpath.name} 回傳 Result<...>，必須同時包含至少 1 題 Ok(...) 與 1 題 Err(...)（禁止為過關而刪除 Err 測資）"
                )
                continue
        case_map[fn["name"]] = (fn, cdata)

    if errors:
        raise ValueError("precheck 失敗：\n- " + "\n- ".join(errors))

    if lang == "rust":
        hcore = next((p for p in (THIS_DIR / "harness_core", THIS_DIR.parents[1] / "tools" / "judge1" / "harness_core") if p.is_file()), THIS_DIR / "harness_core")   # #15：舊位置也找
        if hcore.is_file():
            done = subprocess.run([str(hcore), "precheck", str(folder)], capture_output=True, text=True)
            out = (done.stdout + done.stderr).strip()
            if done.returncode != 0:
                hint = '（提示：precheck 用 `let _ = got == (<預期>);` 驗證，Rust 參數與預期皆須為合法 Rust 運算式字串，例 `Ok(...)` 或 `Err("...".to_string())`）'
                raise ValueError(f"Rust 空殼預檢失敗：\n{out}\n{hint}")
            return f"PASS precheck（Rust，{len(case_map)} 個函式）：\n{out}"
        # Pure-Python rustc fallback when compiled harness_core binary is not present
        import shutil
        rustc_bin = shutil.which("rustc")
        if not rustc_bin:
            total_q = sum(len(c["題"]) for _, c in case_map.values())
            return f"PASS precheck（Rust 結構檢查，{len(case_map)} 個函式，共 {total_q} 題；未偵測到 rustc 略過編譯預檢）"
        types_rs = exam.types_text(folder)
        stubs = [types_rs]
        for fn in parsed["functions"]:
            sig = _canonical_def_sig(fn, "rust")
            stubs.append(f"{sig} {{ unimplemented!() }}")
        checks = ["#[allow(dead_code, unused_variables)]\nfn __precheck_all_cases() {"]
        for name, (fn, cdata) in case_map.items():
            for item in cdata["題"]:
                args = ", ".join(str(a) for a in item.get("參數", []))
                exp = str(item.get("預期", "()"))
                checks.append(f"    {{ let got = {name}({args}); let _ = got == ({exp}); }}")
        checks.append("}")
        rs_src = "\n\n".join(p for p in stubs + ["\n".join(checks)] if p.strip()) + "\n"
        with tempfile.NamedTemporaryFile("w", suffix=".rs", delete=False, encoding="utf-8") as tf:
            tf.write(rs_src)
            tmp_rs = Path(tf.name)
        tmp_rmeta = tmp_rs.with_suffix(".rmeta")
        try:
            done = subprocess.run(
                [rustc_bin, "--edition", "2021", "--crate-type", "lib", "--emit=metadata", "-o", str(tmp_rmeta), str(tmp_rs)],
                capture_output=True, text=True,
            )
        finally:
            tmp_rs.unlink(missing_ok=True)
            tmp_rmeta.unlink(missing_ok=True)
        if done.returncode != 0:
            hint = '（提示：precheck 用 `let _ = got == (<預期>);` 驗證，Rust 參數與預期皆須為合法 Rust 運算式字串，例 `Ok(...)` 或 `Err("...".to_string())`）'
            raise ValueError(f"Rust 空殼預檢失敗（rustc）：\n{done.stderr.strip()}\n{hint}")
        total_q = sum(len(c["題"]) for _, c in case_map.values())
        return f"PASS precheck（Rust，{len(case_map)} 個函式，共 {total_q} 題）"

    if lang == "python":
        import importlib.util
        for aux in ("import.txt", "假的.py"):
            ap = folder / aux
            if ap.is_file():
                try:
                    tree = ast.parse(ap.read_text(encoding="utf-8"), filename=aux)
                except SyntaxError as e:
                    errors.append(f"{aux} Python 語法錯誤：{e}")
                    continue
                if aux == "import.txt":
                    for node in ast.walk(tree):
                        mods = (
                            [a.name.split(".")[0] for a in node.names] if isinstance(node, ast.Import)
                            else ([node.module.split(".")[0]] if isinstance(node, ast.ImportFrom) and node.module and node.level == 0 else [])
                        )
                        for mod in mods:
                            if importlib.util.find_spec(mod) is None:
                                errors.append(
                                    f"import.txt 引用了隔離測試環境載不到的模組 '{mod}'（請只放標準庫 import 與常數；上游單元依賴由結構圖自動注入，勿手寫進 import.txt）"
                                )
        non_json_type_re = re.compile(r"\b(?:datetime\.date|datetime\.datetime|date|datetime|Path|re\.Pattern)\b")
        for name, (fn, cdata) in case_map.items():
            if non_json_type_re.search(fn["params"]):
                errors.append(
                    f"函式 {name} 參數宣告了非 JSON 型別（`{fn['params']}`）：Python 假例子參數由 JSON 直接傳入，請改用純 JSON 型別（如 `today_iso: str`、`users_dir: str`）"
                )
            sig = _canonical_def_sig(fn, "python")
            has_vararg = "*" in fn["params"]
            param_cnt = 0 if not fn["params"] else len([x for x in fn["params"].split(",") if x.strip()])
            try:
                ast.parse(f"{sig}:\n    pass\n")
            except SyntaxError as e:
                errors.append(f"函式 {name} 簽章 {sig!r} 語法不合法：{e}")
            for idx, item in enumerate(cdata["題"], 1):
                if not isinstance(item, dict) or "名字" not in item or "參數" not in item or "預期" not in item:
                    errors.append(f"cases_{name}.json 第 {idx} 題缺少 名字／參數／預期")
                    continue
                if not isinstance(item["參數"], list):
                    errors.append(f"cases_{name}.json 第 {idx} 題「參數」必須是 JSON list")
                elif not has_vararg and len(item["參數"]) != param_cnt:
                    errors.append(f"cases_{name}.json 第 {idx} 題給了 {len(item['參數'])} 個參數，但 {name} 需要 {param_cnt} 個")
            errors.extend(case_contract_check.check_exception_format(name, cdata["題"]))
            errors.extend(case_contract_check.check_spec_key_coverage(name, fn.get("raw_section") or "", cdata["題"]))
        if errors:
            raise ValueError("Python 空殼預檢失敗：\n- " + "\n- ".join(errors))
        total_q = sum(len(c["題"]) for _, c in case_map.values())
        return f"PASS precheck（Python，{len(case_map)} 個函式，共 {total_q} 題）"

    if lang == "c":
        header_path = folder / "型別.h"
        header_txt = header_path.read_text(encoding="utf-8") if header_path.is_file() else ""
        stubs = [exam.C_PRELUDE, header_txt]
        for fn in parsed["functions"]:
            sig = _canonical_def_sig(fn, "c")
            ret = fn["ret"] or "void"
            body = "return;" if ret == "void" else f"{ret} __z = {{0}}; return __z;"
            stubs.append(f"{sig} {{ {body} }}")
        checks = ["void __precheck_all_cases(void) {"]
        for name, (fn, cdata) in case_map.items():
            ret = fn["ret"] or "void"
            for idx, item in enumerate(cdata["題"], 1):
                prep = item.get("準備", "")
                args = ", ".join(str(a) for a in item.get("參數", []))
                checks.append(f"  {{ {prep}")
                if ret == "void":
                    checks.append(f"    {name}({args});")
                else:
                    checks.append(f"    {ret} __got = {name}({args}); (void)__got;")
                if "看" in item:
                    watches = item["看"] if isinstance(item["看"], list) else [item["看"]]
                    for w in watches:
                        checks.append(f"    (void)({w});")
                checks.append("  }")
        checks.append("}")
        c_src = "\n\n".join(stubs + ["\n".join(checks)]) + "\n"
        with tempfile.NamedTemporaryFile("w", suffix=".c", delete=False, encoding="utf-8") as tf:
            tf.write(c_src)
            tmp_c = Path(tf.name)
        try:
            done = subprocess.run(["gcc", "-fsyntax-only", "-O1", "-mavx2", "-mfma", str(tmp_c)], capture_output=True, text=True)
        finally:
            tmp_c.unlink(missing_ok=True)
        if done.returncode != 0:
            raise ValueError(f"C 空殼預檢失敗（gcc -fsyntax-only）：\n{done.stderr.strip()}")
        total_q = sum(len(c["題"]) for _, c in case_map.values())
        return f"PASS precheck（C，{len(case_map)} 個函式，共 {total_q} 題）"

    if lang == "typescript":
        for name, (fn, cdata) in case_map.items():
            raw_p = fn["params"].strip()
            has_rest = "..." in raw_p
            param_cnt = 0 if not raw_p else len([x for x in raw_p.split(",") if x.strip()])
            for idx, item in enumerate(cdata["題"], 1):
                if not isinstance(item, dict) or "名字" not in item or "參數" not in item or "預期" not in item:
                    errors.append(f"cases_{name}.json 第 {idx} 題缺少 名字／參數／預期")
                    continue
                if not isinstance(item["參數"], list):
                    errors.append(f"cases_{name}.json 第 {idx} 題「參數」必須是 JSON list")
                elif not has_rest and len(item["參數"]) > param_cnt:
                    errors.append(f"cases_{name}.json 第 {idx} 題給了 {len(item['參數'])} 個參數，但 {name} 最多接受 {param_cnt} 個")
            errors.extend(case_contract_check.check_exception_format(name, cdata["題"]))
            errors.extend(case_contract_check.check_spec_key_coverage(name, fn.get("raw_section") or "", cdata["題"]))
        types_ts = folder / "types.ts"
        if types_ts.is_file():
            import shutil
            node_bin = shutil.which("node")
            if node_bin:
                with tempfile.NamedTemporaryFile("w", suffix=".ts", delete=False, encoding="utf-8") as tf:
                    tf.write(types_ts.read_text(encoding="utf-8"))
                    tmp_ts = Path(tf.name)
                try:
                    done = subprocess.run([node_bin, str(tmp_ts)], capture_output=True, text=True, timeout=10)
                    if done.returncode != 0:
                        errors.append(f"types.ts 語法或執行錯誤：\n{(done.stderr or done.stdout).strip()}")
                finally:
                    tmp_ts.unlink(missing_ok=True)
        if errors:
            raise ValueError("TypeScript 空殼預檢失敗：\n- " + "\n- ".join(errors))
        total_q = sum(len(c["題"]) for _, c in case_map.values())
        return f"PASS precheck（TypeScript，{len(case_map)} 個函式，共 {total_q} 題）"

    if lang == "go":
        for name, (fn, cdata) in case_map.items():
            for idx, item in enumerate(cdata["題"], 1):
                if not isinstance(item, dict) or "名字" not in item or "參數" not in item or "預期" not in item:
                    errors.append(f"cases_{name}.json 第 {idx} 題缺少 名字／參數／預期")
                    continue
                if not isinstance(item["參數"], list):
                    errors.append(f"cases_{name}.json 第 {idx} 題「參數」必須是 JSON list")
        if errors:
            raise ValueError("Go 空殼預檢失敗：\n- " + "\n- ".join(errors))
        total_q = sum(len(c["題"]) for _, c in case_map.values())
        return f"PASS precheck（Go，{len(case_map)} 個函式，共 {total_q} 題）"

    raise ValueError(f"不支援的預檢語言：{lang}")


def _extract_case_req_ids(item):
    """Extract normalized numeric requirement IDs from a test case's `reqs` or `需求` field."""
    if not isinstance(item, dict):
        return []
    raw = item.get("reqs")
    if raw is None:
        raw = item.get("需求")
    if raw is None:
        return []
    if not isinstance(raw, list):
        raw = [raw]
    out = []
    for tok in raw:
        if isinstance(tok, bool):
            continue
        if isinstance(tok, int):
            if tok > 0:
                out.append(str(tok))
            continue
        m = re.fullmatch(r"\s*(?:REQ-?|R)?(\d+)\s*", str(tok), re.IGNORECASE)
        if m:
            out.append(str(int(m.group(1))))
    return out


def _check_requirement_traceability(folder, winfo, parsed, fn_names, upstream_names):
    """Enforce KP2a requirement traceability across design.md and cases_<fn>.json."""
    reqs = winfo.get("requirements") or []
    if not reqs:
        return []

    errors = []
    covered = parsed.get("covered")
    valid_fn_set = set(fn_names) | set(upstream_names)
    req_to_fns = {}

    if covered is None:
        errors.append(
            "設計.md / design.md 缺少需求對照段落（`## 要求對到哪個函式` 或 `## Requirement Coverage`），"
            f"必須逐條將 spec.md 的 {len(reqs)} 條編號需求對到具體函式"
        )
        return errors

    for req_id, req_text in reqs:
        mapped = covered.get(req_id, [])
        valid_mapped = [f for f in mapped if f in valid_fn_set]
        if not valid_mapped:
            snippet = req_text[:80] + ("..." if len(req_text) > 80 else "")
            if mapped:
                errors.append(
                    f"需求 REQ-{req_id}（{snippet}）對到的函式 {mapped} 不在本單元或上游函式清單中"
                )
            else:
                errors.append(
                    f"設計.md / design.md 漏掉需求 REQ-{req_id}（{snippet}），請在需求對照表對應到具體函式並寫入 `- 要做的事：`"
                )
        else:
            req_to_fns[req_id] = set(valid_mapped)

    # Check that every requirement mapped to a local function is covered by at least one case
    fn_set = set(fn_names)
    case_reqs_by_fn = {}
    for name in fn_names:
        cpath = folder / f"cases_{name}.json"
        if not cpath.is_file():
            continue
        try:
            cdata = json.loads(cpath.read_text(encoding="utf-8"))
        except Exception:
            continue
        ids = set()
        for item in cdata.get("題") or []:
            ids.update(_extract_case_req_ids(item))
        case_reqs_by_fn[name] = ids

    for req_id, req_text in reqs:
        mapped_local = [f for f in req_to_fns.get(req_id, set()) if f in fn_set]
        if not mapped_local:
            continue
        covered_in_mapped = any(req_id in case_reqs_by_fn.get(f, set()) for f in mapped_local)
        if not covered_in_mapped:
            snippet = req_text[:80] + ("..." if len(req_text) > 80 else "")
            errors.append(
                f"cases 缺少需求 REQ-{req_id} 覆蓋（{snippet}）：請在 {mapped_local} 的 `cases_<fn>.json` 中至少加 1 題並標註 `\"reqs\": [{int(req_id)}]`"
            )

    return errors


def check_design(folder):
    """第 2 站檢查點（Architect → Code Builder）：連帶先驗第 1 站 check-prep，再驗單一解析、法、需求覆蓋、compare 門檻、標準 Prompt、三語言 precheck。"""
    folder = Path(folder).expanduser().resolve()
    if not _is_legacy_pre_kp_unit(folder):
        check_prep(folder)
    design_path = zunft_paths.find_design(folder)
    if not design_path.is_file():
        raise ValueError(f"缺少 {design_path}")

    errors = []
    try:
        if auto_sort_design_functions(folder):
            scaffold_prompts(folder, overwrite=True)
    except ValueError as e:
        errors.append(str(e))
    parsed = parse_design_md(design_path.read_text(encoding="utf-8"), strict=True)
    errors.extend(parsed["errors"])
    fn_names = [f["name"] for f in parsed["functions"]]

    # 1. 法（若已經鎖過函式清單，不能增減或改名）
    rec = function_list.record_of(folder)
    if rec is not None and rec["函式"] != fn_names:
        errors.append(
            f"違反那條法：已鎖定的函式清單為 {rec['函式']}，但目前 設計.md 為 {fn_names}\n{function_list.law()}"
        )

    # 2. 公開入口與需求可追溯性檢查（spec.md 編號需求 → design.md 函式對照 → cases_<fn>.json 覆蓋）
    words_path = zunft_paths.find_spec(folder)
    winfo = {"requirements": [], "required_entrypoints": []}
    upstream_names = {
        o_name
        for other_u in passed_functions.earlier_parts(folder)
        for o_name, _, _ in passed_functions.part_functions(other_u)
    }
    if not words_path.is_file():
        errors.append(f"缺少 {words_path}")
    else:
        winfo = parse_words_md(words_path.read_text(encoding="utf-8"))
        missing_ep = [ep for ep in winfo.get("required_entrypoints", []) if ep not in fn_names and ep not in upstream_names]
        if missing_ep:
            errors.append(
                f"原話.md 指定本支必須提供公開入口函式 {missing_ep}，但 設計.md 未將其納入函式清單"
            )
        errors.extend(_check_requirement_traceability(folder, winfo, parsed, fn_names, upstream_names))

    # 3. 標準 Prompt（System Helper 自動從 設計.md 補齊缺失的標準格式）與 compare 門檻
    mode = parse_mode(folder)
    lang = mode["language"]
    limit = _comfort_for_lang(lang)
    comp_path = folder / COMPARE_FILE
    comp_records = json.loads(comp_path.read_text(encoding="utf-8")) if comp_path.is_file() else {}

    missing_prompts = [f["name"] for f in parsed["functions"] if not (folder / f"prompt_{f['name']}.txt").is_file()]
    if missing_prompts and not errors:
        scaffold_prompts(folder, overwrite=False, only_fns=missing_prompts)

    for fn in parsed["functions"]:
        name = fn["name"]
        pfile = folder / f"prompt_{name}.txt"
        pns = {}
        if not pfile.is_file():
            errors.append(f"缺少標準 Prompt：{pfile.name}")
        else:
            pns, perrs = _parse_prompt_sections(pfile.read_text(encoding="utf-8"))
            for pe in perrs:
                errors.append(f"{pfile.name}：{pe}")
            task_def = str((pns.get("task") or {}).get("def", "")).strip()
            if task_def and not re.search(rf"\b{re.escape(name)}\b", task_def):
                errors.append(f"{pfile.name} 的 task['def']（{task_def!r}）未包含函式名 {name}")

        # compare 紀錄（選用工具）：若有紀錄則驗不超線；不強迫每次小修都寫雙草稿跑 compare-save
        if name in comp_records:
            crec = comp_records[name]
            beyond = [f"{k} {crec[k]} > {v}" for k, v in limit.items() if crec.get(k, 0) > v]
            if beyond:
                errors.append(f"函式 {name} 的 compare 紀錄超線（{'、'.join(beyond)}），擋在 Code Builder 前")

    # 4. 三語言秒級靜態空殼 precheck（零沙盒乾跑）
    precheck_msg = ""
    if not errors:
        try:
            precheck_msg = precheck_all(folder)
        except ValueError as e:
            errors.append(str(e))

    if errors:
        raise ValueError("check-design 未通過（擋在 Code Builder 開跑前）：\n- " + "\n- ".join(errors))

    return (
        f"PASS check-design（{folder.name}：{len(fn_names)} 個函式全過標準格式、法、compare 門檻與預檢）\n"
        f"  {precheck_msg.splitlines()[0] if precheck_msg else ''}"
    ).rstrip()


AUDIT_PASS_FILE = ".audit_pass.json"


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def compute_audit_fingerprint(folder):
    """Compute SHA-256 hashes of spec, design (ignoring `- compare:` metadata), and all cases_*.json."""
    folder = Path(folder).expanduser().resolve()
    hashes = {}
    spec_p = zunft_paths.find_spec(folder)
    if spec_p.is_file():
        hashes[spec_p.name] = _sha256_text(spec_p.read_text(encoding="utf-8"))
    design_p = zunft_paths.find_design(folder)
    if design_p.is_file():
        norm_lines = [
            line for line in design_p.read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith(("- compare：", "- compare:"))
        ]
        hashes[design_p.name] = _sha256_text("\n".join(norm_lines))
    for cp in sorted(folder.glob("cases_*.json")):
        hashes[cp.name] = _sha256_text(cp.read_text(encoding="utf-8"))
    return hashes


def record_audit_pass(folder, model: str = ""):
    """Persist cryptographic KP2b PASS fingerprint so KP3 build-unit can verify audit passed."""
    folder = Path(folder).expanduser().resolve()
    payload = {
        "verdict": "PASS",
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "model": str(model or ""),
        "hashes": compute_audit_fingerprint(folder),
    }
    (folder / AUDIT_PASS_FILE).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def clear_audit_pass(folder):
    """Remove any stale KP2b PASS fingerprint when audit returns FLAG."""
    folder = Path(folder).expanduser().resolve()
    p = folder / AUDIT_PASS_FILE
    if p.is_file():
        p.unlink()


def check_audit_pass(folder):
    """Mechanical KP2b -> KP3 gate: block build-unit unless audit passed on the exact current spec/design/cases."""
    folder = Path(folder).expanduser().resolve()
    if _is_legacy_pre_kp_unit(folder):
        return "PASS check-audit (legacy pre-KP unit)"
    pass_file = folder / AUDIT_PASS_FILE
    if not pass_file.is_file():
        raise ValueError(
            f"KP2b 未通過（擋在 KP3 build-unit 前）：{folder.name} 缺少 {AUDIT_PASS_FILE}（尚未通過 `zunft audit` 或上次審查為 FLAG）。"
            f"請先執行 `zunft audit {folder}` 取得 VERDICT: PASS。"
        )
    try:
        data = json.loads(pass_file.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"KP2b 審查紀錄損毀（{AUDIT_PASS_FILE}）：{exc}；請重新執行 `zunft audit {folder}`。") from exc
    if not isinstance(data, dict) or data.get("verdict") != "PASS" or not isinstance(data.get("hashes"), dict):
        raise ValueError(f"KP2b 審查紀錄無效（verdict={data.get('verdict') if isinstance(data, dict) else None!r}）；請重新執行 `zunft audit {folder}`。")
    saved = data["hashes"]
    current = compute_audit_fingerprint(folder)
    changed = sorted(k for k in set(saved) | set(current) if saved.get(k) != current.get(k))
    if changed:
        raise ValueError(
            f"KP2b 審查指紋已失效（擋在 KP3 build-unit 前）：{folder.name} 在上次 audit PASS 後有檔案變動 {changed}。"
            f"請重新執行 `zunft audit {folder}` 確認 VERDICT: PASS 後再 build-unit。"
        )
    return f"PASS check-audit（{folder.name}：KP2b 審查指紋吻合，{len(current)} 份規格／設計／測資檔無漂移）"


__all__ = [
    'AUDIT_PASS_FILE', 'CHEAT_LINE_RE', 'COMPARE_FILE', 'CORE_DIR', 'THIS_DIR', 'VALID_LANGS', 'VALID_WRITERS',
    '_parse_prompt_sections', 'check_audit_pass', 'check_design', 'clear_audit_pass', 'compute_audit_fingerprint',
    'precheck_all', 'record_audit_pass',
]
