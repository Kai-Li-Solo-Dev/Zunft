"""寫_deepseek：把一份 prompt 交給 DeepSeek（在 dsh 裡）寫一個函式，寫完用 考.py 拿假例子考，結果存成一場。（kai 11/24：DeepSeek for the code）

做什麼：
  1. 開一個只放那份 prompt 的暫存資料夾，在裡面跑 dsh headless（DeepSeek 1017，走 or_gate 的 ZDR 入口），叫它讀 prompt、把函式寫進 <函式>.py。
  2. 拿 考.py 考它寫的程式（已有的函式放在前面；py 資料夾裡有 假的.py 就交進去）。
  3. 存成一場（外面的 stages/<標籤>-1/ 和 stages/<標籤>/寫_chain.json），格子照 harness report、harness py 讀的樣子：
     寫_prompt.txt、寫_code.py、寫_check.txt、寫_設定.json、dsh 的事件。
原意：11/23 晚試過，DeepSeek 照一份 prompt 寫函式 7～12 秒、約一厘、程式乾淨；不用顯卡、不用登記使用表。那次是手動跑的，這支把它接進 送.sh。
不做什麼：只寫一次，不把考的結果回給它重寫（沒過由設計 prompt 的 agent 照那一頁第 5 步處理）；不改 prompt；不讀它的推理。
誰用：送.sh（JUDGE1_MODEL=deepseek 或 py 資料夾的 本機AI.txt 寫 deepseek）。
用法：python3 寫_deepseek.py <標籤> <prompt 檔> <假例子檔> [已有的函式的檔]      結束碼 0：跑完了（過沒過看總表）；不是 0：dsh 沒跑起來
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "core"))
import zunft_config   # noqa: E402
import 外面   # noqa: E402
import 考   # noqa: E402

DSH = os.environ.get("ZUNFT_DSH_BIN") or str(Path.home() / "Projects" / "dsh-app" / "node_modules" / ".bin" / "dsh")
PATCH = os.environ.get("JUDGE1_DSH_PATCH", str(Path(__file__).resolve().parent / "dsh_deepseek.patch.yml"))
COST = Path(os.environ.get("ZUNFT_DSH_COST_LOG") or (Path.home() / "Projects" / "dsh-app" / "or_gate_cost.jsonl"))
LABEL = "DeepSeek 1017"
SECONDS = int(os.environ.get("JUDGE1_DSH_SECONDS", "400"))   # 一場最多等這麼久
SAY = ("Read {prompt}{shared_note} in this folder. It is the task for one {language} function. Write the function into {file} in this folder. "
       "Write only that file, and do not read anything outside this folder. Then stop.")
SPEAK = {"python": ("Python", "py"), "rust": ("Rust", "rs"), "c": ("C", "c")}   # 這支 py 的語言（模式.txt 的「語言」）：跟它說的名字、它寫的檔的副檔名


def spent():
    """or_gate 到現在記的花費加起來（美元）。"""
    if not COST.exists():
        return 0.0
    return sum(json.loads(line)["cost"] for line in COST.read_text(encoding="utf-8").splitlines() if line.strip())


def write_with_dsh(folder, name, prompt_name, language="python", shared_name=""):
    """在 folder 裡跑一次 dsh。回 (結束碼, 秒, 花費, 它叫了幾次工具)；事件存在 folder/events.jsonl。"""
    key_path = Path.home() / ".config" / "openrouter" / "key"
    or_key = key_path.read_text(encoding="utf-8").strip() if key_path.exists() else ""
    env = dict(os.environ, OPENROUTER_API_KEY=or_key,
               BOLT_API_KEY="none", DSH_TELEMETRY_DISABLED="1", DSH_TELEMETRY_MODE="DISABLED")
    before, start = spent(), time.time()
    shared_note = f" (and {shared_name} for shared types/imports)" if shared_name else ""
    with open(folder / "events.jsonl", "w", encoding="utf-8") as out:
        try:
            done = subprocess.run([DSH, "--profile", "headless", "--patch", PATCH, "--permission-mode", "workspace-write", "--approval-policy", "never",
                                   "--json", SAY.format(prompt=prompt_name, shared_note=shared_note, language=SPEAK[language][0], file=name + "." + SPEAK[language][1])],
                                  cwd=str(folder), env=env, stdout=out, stderr=subprocess.DEVNULL, timeout=SECONDS)
            code = done.returncode
        except subprocess.TimeoutExpired:
            code = 124
    calls = sum(1 for line in (folder / "events.jsonl").read_text(encoding="utf-8").splitlines() if '"type":"tool_call"' in line.replace(" ", ""))
    return code, round(time.time() - start), round(spent() - before, 4), calls


def _stage_shared_file(cases_dir: Path, work: Path, language: str) -> str:
    """把該語言的共用型別／import 檔放進 dsh 工作資料夾，避免模型看不到欄位名而假卡住。"""
    if language == "rust":
        txt = 考.types_text(cases_dir).strip()
        if txt:
            (work / "型別.rs").write_text(txt + "\n", encoding="utf-8")
            return "型別.rs"
    elif language == "c":
        for p in (cases_dir / "型別.h", cases_dir.parent / "型別.h"):
            if p.exists() and p.read_text(encoding="utf-8").strip():
                shutil.copy(p, work / "型別.h")
                return "型別.h"
    elif language == "python":
        p = cases_dir / "import.txt"
        if p.exists() and p.read_text(encoding="utf-8").strip():
            shutil.copy(p, work / "import.txt")
            return "import.txt"
    return ""


def main():
    if len(sys.argv) not in (4, 5):
        sys.exit("用法：python3 寫_deepseek.py <標籤> <prompt 檔> <假例子檔> [已有的函式的檔]")
    tag, prompt_path, cases_path = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    front = Path(sys.argv[4]).read_text(encoding="utf-8") if len(sys.argv) == 5 and sys.argv[4] else ""
    name = json.loads(cases_path.read_text(encoding="utf-8"))["函式"]
    fakes_path = cases_path.resolve().parent / "假的.py"
    fakes = fakes_path.read_text(encoding="utf-8") if fakes_path.exists() else ""

    work = Path("/tmp/judge1_dsh") / tag
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    prompt_name = "prompt_{}.txt".format(name)
    shutil.copy(prompt_path, work / prompt_name)
    print("{}｜{}｜在 {} 寫".format(os.environ.get("JUDGE1_WRITER", LABEL), tag, work))
    language = 考.language_of(cases_path.resolve().parent)
    if language not in SPEAK:
        sys.exit("模式.txt 的語言不認得：{}（python、rust、c）".format(language))
    shared_name = _stage_shared_file(cases_path.resolve().parent, work, language)
    written = work / "{}.{}".format(name, SPEAK[language][1])
    given = os.environ.get("JUDGE1_CODE", "")
    if given:   # 12/2：別人寫好的（Haiku 在卡上寫的，送.sh 的 haiku），不開 dsh，照樣考、存成一場
        shutil.copy(given, written)
        (work / "events.jsonl").write_text("", encoding="utf-8")
        code, seconds, cost, calls = 0, 0, 0.0, 0
    else:
        code, seconds, cost, calls = write_with_dsh(work, name, prompt_name, language, shared_name=shared_name)
    program = written.read_text(encoding="utf-8") if written.exists() else ""
    if program.strip():
        result = 考.check(program, cases_path, front, fakes)
    else:
        result = {"過了": 0, "題數": len(json.loads(cases_path.read_text(encoding="utf-8"))["題"]), "題": [], "載入": "它沒有寫出 {}".format(written.name)}

    stage = 外面.where() / "stages" / (tag + "-1")
    stage.mkdir(parents=True, exist_ok=True)
    check_str = 考.check_text(cases_path, result)
    (stage / "寫_prompt.txt").write_text(prompt_path.read_text(encoding="utf-8"), encoding="utf-8")
    (stage / "寫_code.py").write_text(program, encoding="utf-8")   # 格子的名字照舊（報告、接成一個檔都讀這個名字）；Rust 的場裡面是 Rust，語言記在 寫_設定.json
    (stage / "寫_check.txt").write_text(check_str, encoding="utf-8")
    (stage / "寫_設定.json").write_text(json.dumps({"模型": os.environ.get("JUDGE1_WRITER", LABEL), "語言": language, "怎麼跑": "別人寫好交進來（JUDGE1_CODE）" if given else "dsh headless，只寫一次", "dsh 結束碼": code, "花費美元": cost}, ensure_ascii=False), encoding="utf-8")
    shutil.copy(work / "events.jsonl", stage / "dsh_events.jsonl")
    passed = result["過了"] == result["題數"] and result["題數"] > 0
    structured = {
        "passed": passed,
        "exit_code": code,
        "elapsed_secs": seconds,
        "code": program,
        "error": "" if passed else check_str.strip(),
    }
    (stage / "寫_result.json").write_text(json.dumps(structured, ensure_ascii=False, indent=1), encoding="utf-8")
    res_json_env = os.environ.get("JUDGE1_RESULT_JSON", "").strip()
    if res_json_env:
        Path(res_json_env).write_text(json.dumps(structured, ensure_ascii=False), encoding="utf-8")
    row = {"第幾": 1, "def": name, "標籤": tag + "-1", "狀態": "全過" if passed else "沒過",
           "假例子": "{}/{}".format(result["過了"], result["題數"]) if program.strip() else "沒交出",
           "最好": "{}/{}".format(result["過了"], result["題數"]), "輪": calls, "秒": seconds, "花費美元": cost,
           "停": "" if code == 0 else "dsh 結束碼 {}".format(code)}
    board = 外面.where() / "stages" / tag
    board.mkdir(parents=True, exist_ok=True)
    (board / "寫_chain.json").write_text(json.dumps({"說明": "judge1.0：DeepSeek 在 dsh 裡寫一個函式，或別人寫好交進來（tools/judge1/寫_deepseek.py）", "模型": os.environ.get("JUDGE1_WRITER", LABEL), "上下文": None, "def": [row]},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print("第 1｜def {}｜{}｜假例子 {}｜輪 {}｜秒 {}｜{} 美元".format(name, row["狀態"], row["假例子"], calls, seconds, cost))
    done = subprocess.run([zunft_config.find_cli_bin(), "report", tag + "-1"], capture_output=True, text=True)
    print((done.stdout or done.stderr).rstrip("\n"))
    sys.exit(0 if code == 0 else 3)


if __name__ == "__main__":
    main()
