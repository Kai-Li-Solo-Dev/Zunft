"""重放：把 judge1.0 做完的函式當時那一場，在今天的環境再走一次（不開模型），看本機 AI 看到的字跟上一次重放比有沒有變。（kai 11/23：環境要穩）

做什麼：重放.json 列的每一支 py 的資料夾，每個函式最後一場全過的跑次：
  開一個假伺服器，照那一場存的回話（寫_response.json）一個一個回——本機 AI 當時叫的每個工具原樣再叫一次；
  另一邊照 連做.sh 帶的同一組參數叫 stage_run（外面指到 /tmp，不碰真的紀錄、不登記使用表、不用顯卡）。
  把這次送給模型的每一則（system、prompt、每個工具回的字）接成一份，存成這次的結果，跟上一次存的比：
    一樣：這次改動沒有改到本機 AI 在這些函式看到的字。
    不一樣：印出哪幾行變了（最多 MOST 行）。第一次跑只存、不比。
原意：judge1.0 送和跑用的是舊環境（stage_run、工具箱、入口樣板）。舊環境一改，原本只重放舊的八個 def（judge 實驗/接點/工具重放.py），
  新流程有沒有被改到看不出來。11/23 一天裡 examples.py 就改了兩次。
不做什麼：不聰明——只比字，不判斷變了好不好；不改任何檔（只寫自己的結果檔和 /tmp）。
誰用：~/harness/tools/hooks/tool_change_hint.py（舊環境的工具被改時）；維護 harness 的 Opus 也可以自己打。
用法：python3 重放.py
"""
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
JUDGE = Path(os.environ.get("ZUNFT_JUDGE_DIR") or (Path.home() / "harness" / "judge"))
sys.path.insert(0, str(JUDGE / "實驗"))
sys.path.insert(0, str(HERE))
import 外面   # noqa: E402
import 已有的函式   # noqa: E402

BOX = Path("/tmp/judge1_重放")
PORT = 8097
MOST = 40   # 不一樣時最多印幾行
SHELL = '''
import os, runpy, sys
os.environ["FAKE_RUN"] = "1"
from pathlib import Path
J = "{judge}/實驗"
sys.path.insert(0, J); sys.path.insert(0, J + "/工具箱")
import 外面
外面.where = lambda: Path("{out}")
import 問Opus
問Opus.CLAUDE = J + "/暫時/假Opus.sh"
sys.argv = ["實驗/stage_run.py"] + {args!r}
runpy.run_path(J + "/stage_run.py", run_name="__main__")
'''


def runs_to_replay():
    """重放.json 列的每支 py：每個函式最後一場全過的。回 [(py 的資料夾, 函式, 場名), …]"""
    found = []
    for text in json.loads((HERE / "重放.json").read_text(encoding="utf-8")):
        folder = Path(text).expanduser()
        last = {}
        for line in (folder / "場.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if 已有的函式.passed(row["場"]):
                    last[row["函式"]] = row["場"]
        for name, run in last.items():
            found.append((folder, name, run))
    return found


def norm(text):
    """每次都會不一樣、跟環境改動無關的字換掉：ls 印的大小和時間。"""
    text = re.sub(r"^(total) \d+$", r"\1 N", text, flags=re.M)
    text = re.sub(r"^([-d]\S+\s+\d+\s+\S+\s+\S+)\s+\d+\s+\S+\s+\d+\s+[\d:]+\s+", r"\1 <大小> <時間> ", text, flags=re.M)
    return text


def seen(request_path):
    """一場送給模型的每一則，接成一份字：system、prompt、它叫的工具、工具回的字。"""
    data = json.loads(request_path.read_text(encoding="utf-8"))
    data = data[-1] if isinstance(data, list) else data
    lines = []
    for m in data["messages"]:
        if m["role"] == "assistant":
            for call in m.get("tool_calls") or []:
                lines.append("[它叫] {} {}".format(call["function"]["name"], call["function"]["arguments"]))
        else:
            lines.append("[{}]".format(m["role"]))
            lines.append(norm(m.get("content") or ""))
    return "\n".join(lines)


def wait_for_server():
    """等假伺服器真的起來再開始（最多 10 秒）。原本只睡 1.5 秒，第一個函式有時候搶在它前面，那一場就「沒有跑出來」（11/23 晚抓到）。"""
    import urllib.request
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:{}/props".format(PORT), timeout=1).read()
            return
        except OSError:
            time.sleep(0.2)


def replay_one(folder, name, run):
    """重放一場，回這次模型看到的字。"""
    real = 外面.where() / "stages" / run
    tag = run.rsplit("-", 1)[0]
    work = BOX / "judge1.0" / name
    work.mkdir(parents=True, exist_ok=True)
    prompt = work / "prompt.txt"
    prompt.write_text((real / "寫_prompt.txt").read_text(encoding="utf-8"), encoding="utf-8")   # 當時真的送出去的那一份（含系統接上的那一段）
    cases = work / "cases_{}.json".format(name)
    shutil.copy(folder / "cases_{}.json".format(name), cases)
    shutil.copy(folder / "import.txt", work / "import.txt")
    empty = work / "空清單.json"
    empty.write_text("[]", encoding="utf-8")
    env = dict(os.environ, CHAIN_PRINT="1")
    front = folder / "送出的" / "前面_{}.py".format(name)
    if front.exists():
        env["CHAIN_FRONT"] = str(front)
    printed = subprocess.run([str(JUDGE / "實驗" / "連做.sh"), "flint", tag, str(prompt), str(cases), str(empty)], env=env, capture_output=True, text=True)
    args = [a if not a.startswith("--server=") else "--server={}".format(PORT) for a in printed.stdout.splitlines()]
    out = BOX / "外面"
    for sub in ("stages", "kai頁", "labels", "紀錄"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    shutil.rmtree(out / "stages" / tag, ignore_errors=True)
    shutil.rmtree(out / "stages" / run, ignore_errors=True)
    server = subprocess.Popen([sys.executable, str(JUDGE / "實驗" / "工具箱" / "走一遍.py"), "伺服器", "Flint 40B", str(PORT), str(real / "寫_response.json")],
                              cwd=str(JUDGE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_for_server()
        shell = work / "外殼.py"
        shell.write_text(SHELL.format(judge=JUDGE, out=out, args=args), encoding="utf-8")
        subprocess.run([sys.executable, str(shell)], cwd=str(JUDGE), capture_output=True, text=True, timeout=300)
    finally:
        server.terminate()
        server.wait()
    request = out / "stages" / run / "寫_request.json"
    if not request.exists():
        return "（這一場重放沒有跑出來：{} 不在）".format(request)
    return seen(request)


def main():
    parts = []
    for folder, name, run in runs_to_replay():
        parts.append("######## {}｜{}｜{}\n{}".format(folder.name, name, run, replay_one(folder, name, run)))
    now = "\n".join(parts)
    keep = 外面.where() / "紀錄" / "judge1重放"
    keep.mkdir(parents=True, exist_ok=True)
    last = keep / "最新.txt"
    stamp = time.strftime("%m/%d %H:%M")
    if not last.exists():
        last.write_text(now, encoding="utf-8")
        (keep / "時間.txt").write_text(stamp, encoding="utf-8")
        print("judge1.0 重放（{} 個函式）：第一次跑，存成基準（{}）。".format(len(parts), last))
        return
    before = last.read_text(encoding="utf-8")
    when = (keep / "時間.txt").read_text(encoding="utf-8").strip() if (keep / "時間.txt").exists() else "不知道"
    changed = [line for line in difflib.unified_diff(before.splitlines(), now.splitlines(), lineterm="", n=0)
               if not line.startswith(("---", "+++", "@@"))]
    (keep / "上一次.txt").write_text(before, encoding="utf-8")
    last.write_text(now, encoding="utf-8")
    (keep / "時間.txt").write_text(stamp, encoding="utf-8")
    if not changed:
        print("judge1.0 重放（{} 個函式）：跟上一次（{}）一樣，這次改動沒有改到本機 AI 在這些函式看到的字。".format(len(parts), when))
        return
    print("judge1.0 重放（{} 個函式）：跟上一次（{}）比，{} 行不一樣（- 是上一次、+ 是這一次）：".format(len(parts), when, len(changed)))
    for line in changed[:MOST]:
        print(line[:300])
    if len(changed) > MOST:
        print("……還有 {} 行，整份在 {} 和 {}".format(len(changed) - MOST, keep / "上一次.txt", last))


if __name__ == "__main__":
    main()
