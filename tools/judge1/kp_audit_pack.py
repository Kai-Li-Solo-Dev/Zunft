import re


def build_audit_messages(unit_name, structure_md, words_md, design_md):
    system_prompt = "你是一名只讀冷血審查員。你不寫程式碼、不改任何檔案、不發明新需求。\n你只根據給定文件做跨文件比對，找出不一致與風險。\n請針對以下 4 個維度逐一比對：\n1. 欄位／命名／規格漂移\n2. 冗餘或過度設計\n3. 商業邏輯／互斥漏洞\n4. 現場關鍵反例缺口\n最後必須獨立一行輸出 VERDICT: PASS 或 VERDICT: FLAG。"
    user_prompt = "單元：" + unit_name + "\n\n## 結構圖.md\n" + structure_md.strip() + "\n\n## 原話.md\n" + words_md.strip() + "\n\n## 設計.md\n" + design_md.strip()
    return (system_prompt, user_prompt)


def parse_audit_verdict(raw_text):
    report = raw_text.strip()
    matches = re.findall(r"(?im)^\s*VERDICT\s*:\s*(PASS|FLAG)\s*$", raw_text)
    if matches:
        verdict = matches[-1].upper()
    else:
        verdict = "FLAG"
    return {"verdict": verdict, "ok": verdict == "PASS", "report": report}


def format_audit_summary(unit_name, verdict_obj, elapsed_s):
    first = f"[{verdict_obj['verdict']}] kp-audit {unit_name} ({elapsed_s:.1f}s)"
    report = verdict_obj.get("report")
    if report:
        return first + "\n\n" + report
    return first
