# 以前做成功的一支 py：condition_label

誰讀：設計 py 的 agent，做第 2 步時看。這是一支從 kai 的原話做到本機 AI 寫完的 py，整支擺出來。

## kai 的原話
- 條件標籤是一個動作做完時的狀態，一筆很短的事實
- Bolt、程式、Claude 的動作都留，動作做完就自動留，不靠人填
- 一筆標籤寫誰、動作、哪一份、有名字的事實
- 標籤拿來做基本檢查：組成 state，讓 System One 回答是／否題

## 流過這支 py 的東西
一筆標籤：
{"who": "Bolt", "action": "寫", "run": "cq5-a", "facts": {"假例子": "10/10", "結束": "stop"}}
state（幾筆標籤讀回來）：
{"cq5-a.寫": {"假例子": "10/10", "結束": "stop"}}

## 函式（3 個）
make_label
- 拿到：who, action, run（字）；facts（一包有名字的短事實）
- 交出：一筆標籤
- 例子：("Bolt", "寫", "cq5-a", {"結束": "stop"}) -> {"who": "Bolt", "action": "寫", "run": "cq5-a", "facts": {"結束": "stop"}}

save_label
- 拿到：一筆標籤；標籤的資料夾
- 交出：沒有（資料夾裡多一個檔 run.action.json；同一份同一個動作再留一次，蓋掉舊的）
- 例子：(label, "labels") -> "labels/cq5-a.寫.json"

read_state
- 拿到：標籤的資料夾；幾份的名字
- 交出：state
- 例子：("labels", ["cq5-a"]) -> {"cq5-a.寫": {"結束": "stop"}}

## 本機 AI 寫的程式（整支）
```python
import glob
import json


def make_label(who, action, run, facts):
    return {"who": who, "action": action, "run": run, "facts": facts}


def save_label(label, folder):
    open(f"{folder}/{label['run']}.{label['action']}.json", "w").write(json.dumps(label, ensure_ascii=False))


def read_state(folder, runs):
    labels = [json.load(open(path)) for run in runs for path in glob.glob(f"{folder}/{run}.*.json")]
    return {f"{l['run']}.{l['action']}": l["facts"] for l in labels}
```
