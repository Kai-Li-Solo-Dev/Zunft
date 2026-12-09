import re


def build_audit_messages(unit_name, structure_md, words_md, design_md, reqs=None, cases_summary=""):
    req_rule = ""
    req_block = ""
    if reqs:
        req_ids_str = ", ".join(f"REQ-{rid}" for rid, _ in reqs)
        req_rule = (
            f"\n5. 逐條需求覆核（必做）：你必須先逐條列出 {req_ids_str} 的比對結果，每條獨立一行，格式為：\n"
            "   `REQ-<id>: PASS - <簡短證據>` 或 `REQ-<id>: FLAG - <指出 design.md 或 cases 漏掉/違反的具體條文、迴圈/條件/呼叫委派>`。\n"
            "   特別檢查「直到 / until」、「如果 / if」、「呼叫某函式 / reuse」、「四捨五入 / 邊界」是否真的寫進 design.md 的 `- 要做的事：` 且在 cases 中有題測到。\n"
            "   任何沒有引用具體 `REQ-<id>` 編號的空泛 FLAG 均視為無效審查。"
        )
        req_lines = [f"- REQ-{rid}: {rtxt}" for rid, rtxt in reqs]
        req_block = "\n\n## 編號需求清單（必逐條核對）\n" + "\n".join(req_lines)

    system_prompt = (
        "你是一名只讀冷血審查員。你不寫程式碼、不改任何檔案、不發明新需求。\n"
        "你只根據給定文件做跨文件比對，找出不一致與風險。\n"
        "請針對以下維度逐一比對：\n"
        "0. 規格自身矛盾與陷阱（必查）：先獨立檢視 原話.md/spec.md 本身是否有前後矛盾、浮點精度陷阱（例如同時要求精確整數又給 `ceil(pct / 100 * n)` 這類浮點公式）、或未定義清楚的邊界／平手規則；若發現，必須立刻指出並輸出 VERDICT: FLAG 退回 Maintainer／Human Owner 拍板，不可盲從照抄。\n"
        "1. 欄位／命名／規格漂移\n"
        "2. 冗餘或過度設計\n"
        "3. 商業邏輯／互斥漏洞（特別注意迴圈終止條件、跨函式重用一致性、四捨五入規則）\n"
        "4. 現場關鍵反例缺口（檢查每條驗證規則、每個邊界值與錯誤分支是否都有對應測資）"
        + req_rule
        + "\n最後必須獨立一行輸出 VERDICT: PASS 或 VERDICT: FLAG。"
    )
    cases_block = f"\n\n## cases 摘要\n{cases_summary.strip()}" if cases_summary and cases_summary.strip() else ""
    user_prompt = (
        "單元：" + unit_name
        + "\n\n## 結構圖.md\n" + structure_md.strip()
        + "\n\n## 原話.md\n" + words_md.strip()
        + req_block
        + "\n\n## 設計.md\n" + design_md.strip()
        + cases_block
    )
    return (system_prompt, user_prompt)


def parse_audit_verdict(raw_text, req_ids=None):
    report = raw_text.strip()
    matches = re.findall(r"(?im)^\s*(?:#+\s*)?(?:\*\*)?VERDICT\s*:\s*(PASS|FLAG)(?:\*\*)?\s*$", raw_text)
    if matches:
        verdict = matches[-1].upper()
    else:
        verdict = "FLAG"

    missing_reqs = []
    flagged_reqs = []
    invalid_flag = False

    if req_ids:
        norm_ids = [str(int(str(r))) for r in req_ids]
        cited_any = False
        for rid in norm_ids:
            pat = re.compile(
                rf"(?im)^\s*(?:[-*]\s*|\d+[.、]\s*)?(?:\*\*)?REQ-?0*{re.escape(rid)}\b(?:\*\*)?\s*[:：]\s*(?:\*\*)?(PASS|FLAG|FAIL|MISSING)\b"
            )
            m = pat.search(raw_text)
            if m:
                cited_any = True
                if m.group(1).upper() != "PASS":
                    flagged_reqs.append(rid)
            else:
                if re.search(rf"(?i)\bREQ-?0*{re.escape(rid)}\b", raw_text):
                    cited_any = True
                else:
                    missing_reqs.append(rid)

        if flagged_reqs:
            verdict = "FLAG"
        elif verdict == "PASS" and missing_reqs:
            verdict = "FLAG"
        if verdict == "FLAG" and not cited_any:
            invalid_flag = True

    return {
        "verdict": verdict,
        "ok": verdict == "PASS",
        "report": report,
        "missing_reqs": missing_reqs,
        "flagged_reqs": flagged_reqs,
        "invalid_flag": invalid_flag,
    }


def format_audit_summary(unit_name, verdict_obj, elapsed_s):
    first = f"[{verdict_obj['verdict']}] kp-audit {unit_name} ({elapsed_s:.1f}s)"
    notes = []
    if verdict_obj.get("invalid_flag"):
        notes.append("WARNING: Auditor emitted FLAG without citing any concrete REQ-<id>.")
    if verdict_obj.get("missing_reqs"):
        notes.append("WARNING: Auditor did not explicitly audit: " + ", ".join(f"REQ-{r}" for r in verdict_obj["missing_reqs"]))
    if verdict_obj.get("flagged_reqs"):
        notes.append("Flagged requirements: " + ", ".join(f"REQ-{r}" for r in verdict_obj["flagged_reqs"]))
    header = first + ("\n" + "\n".join(notes) if notes else "")
    report = verdict_obj.get("report")
    if report:
        return header + "\n\n" + report
    return header
