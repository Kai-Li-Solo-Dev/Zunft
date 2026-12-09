"""薄 I/O 外殼：KP2→KP3 跨文件冷血只讀審查（本機 Gemma 4 12B CPT，隨叫隨開、閒置歸還 3060）。"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "core"))

import gemma12b_zone  # noqa: E402
import kp_audit_pack  # noqa: E402
import zunft_config  # noqa: E402
import zunft_paths  # noqa: E402
import 關鍵點 as KP  # noqa: E402


def run_audit(folder_str: str) -> tuple[bool, str]:
    folder = Path(folder_str).expanduser().resolve()
    words_p = zunft_paths.find_spec(folder)
    design_p = zunft_paths.find_design(folder)
    if not words_p.is_file() or not design_p.is_file():
        if zunft_config.get_lang() == "zh-TW":
            raise ValueError(f"缺少 spec.md/原話.md 或 design.md/設計.md：{folder}")
        raise ValueError(f"Missing spec.md or design.md in {folder}")
    mode = KP.parse_mode(folder)
    smap_rel = mode.get("structure_map") or ""
    smap_p = (folder / smap_rel).resolve() if smap_rel else zunft_paths.find_structure_map(folder.parent.parent)
    smap_txt = smap_p.read_text(encoding="utf-8") if smap_p.is_file() else ""
    sys_p, usr_p = kp_audit_pack.build_audit_messages(
        folder.name,
        smap_txt,
        words_p.read_text(encoding="utf-8"),
        design_p.read_text(encoding="utf-8"),
    )
    slot = zunft_config.get_slot("auditor", folder)
    auditor_mode = str(slot.get("mode") or "").strip().lower()
    use_cloud = auditor_mode == "cloud" or (not auditor_mode and zunft_config.get_runtime_mode(folder) == "cloud" and bool(slot.get("url")))
    if use_cloud:
        chat_url = zunft_config.validate_http_url(str(slot.get("url") or ""), "models.auditor.url")
        model_name = str(slot.get("model") or "deepseek-chat").strip()
        api_key = zunft_config.resolve_api_key(slot, "auditor")
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
    else:
        idle_s = int(slot.get("idle_seconds", 300))
        chat_url = zunft_config.validate_http_url(gemma12b_zone.ensure_server(idle_s=idle_s), "auditor local url")
        model_name = str(slot.get("model") or "gemma12b").strip()
        headers = {"Content-Type": "application/json"}
    t0 = time.time()
    payload = {
        "model": model_name,
        "messages": [{"role": "system", "content": sys_p}, {"role": "user", "content": usr_p}],
        "temperature": 0.2,
        "max_tokens": 4096,
    }
    req = urllib.request.Request(
        chat_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
    )
    with urllib.request.urlopen(req, timeout=180) as resp:  # nosec B310
        data = json.loads(resp.read().decode("utf-8"))
    if not use_cloud:
        gemma12b_zone.touch()
    raw = (data["choices"][0]["message"].get("content") or "").strip()
    verdict = kp_audit_pack.parse_audit_verdict(raw)
    summary = kp_audit_pack.format_audit_summary(folder.name, verdict, time.time() - t0)
    report_name = "audit_report.md" if words_p.name == "spec.md" else "審查報告.md"
    (folder / report_name).write_text(summary + "\n", encoding="utf-8")
    return verdict["ok"], summary


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("用法：python3 audit_kp.py <單元資料夾>")
    try:
        ok, summary = run_audit(sys.argv[1])
    except Exception as e:
        sys.exit(str(e))
    print(summary)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
