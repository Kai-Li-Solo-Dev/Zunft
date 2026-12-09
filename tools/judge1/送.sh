#!/usr/bin/env bash
# 送.sh：把一個函式的 prompt 送給預設本機 AI（gemma4 / Gemma 4 E4B IT 壬 LoRA 跑 2060 Direct；2060 忙線自動退回 DeepSeek 1017 Direct），拿假例子跑，印出報告。judge1.0 那一頁的第 4 步。
# 換 AI：JUDGE1_MODEL=gemma4（預設，2060）、gemma4-base、deepseek、inkling、inkling-unc、flint、flint-terse；或在這支 py 的資料夾的 模式.txt 寫「誰寫：那個名字」（不給預設就是 gemma4；顯卡被佔用或負載過高時 gemma4/inkling 自動退回 deepseek）。開法跟 judge/實驗/模型卡.json 一樣；場.jsonl 每一行記「模型」。
# 誰用：設計 prompt 的 agent，寫好 prompt 和假例子以後自己打。
# 用法：送.sh <prompt 檔> <假例子檔>
#   prompt 檔和假例子檔放在這支 py 的資料夾（在外面的 py工作/ 底下，例 ~/history/harness/py工作/<py 名字>/），旁邊要有 設計.md 和 import.txt（沒有要 import 的就放空檔）。
# 做什麼（都不用想的事，照順序）：
#   0. 對函式清單（函式清單.py）：設計.md 的函式跟記下的不一樣，或要送的不在清單裡，不送、印法。
#   0b. 這支 py 其他已經寫好、過了的函式（已有的函式.py）：考的時候放在前面，送出去的 prompt 接上「not in your file」那一段。
#   1. 別的模型在用顯卡就不送，說是誰。
#   2. Flint 沒開：在機器使用表登記、照模型卡開起來。本來就開著的不動它。
#   3. 叫舊環境的 連做.sh 送和跑；它跑完會印報告（harness report）。
#   4. 是這支開的 Flint，跑完關掉、在使用表註明歸還。
#   5. 最後一行說這一場全過了沒；沒全過結束碼不是 0。
# 不做什麼：不看 prompt 寫得好不好、不改任何 prompt 或假例子、不重送。
# 一次只跑一場：同時打兩次，第二次會等第一次跑完。
# 整支包在 main 裡：bash 是邊讀邊跑的，11/24 00:00 這支跑到一半被另一個對話存檔，收尾那一段讀到換過的字就壞了
# （沒記 場.jsonl、Flint 沒關、使用表沒歸還）。包成函式，bash 會先把整支讀完才開始跑，中途檔被改也照開跑時的那一份做完。
main() {
set -uo pipefail

JUDGE="${ZUNFT_JUDGE_DIR:-$HOME/harness/judge}"
SCHEDULE="${ZUNFT_SCHEDULE_FILE:-$HOME/Projects/SCHEDULE-li-dev.md}"
LLAMA_INKLING_BIN="${ZUNFT_LLAMA_BIN:-$HOME/llama-build/inkling-2card/build/bin/llama-server}"
LLAMA_UP_BIN="${ZUNFT_LLAMA_UP_BIN:-$HOME/llama-build/up-master/build-7586/bin/llama-server}"
INKLING_ENGINE_BIN="${ZUNFT_INKLING_ENGINE_BIN:-$HOME/history/harness/py工作/inkling_engine2/inkling_engine2}"
HARNESS_ZONE_BIN="${ZUNFT_HARNESS_ZONE_BIN:-$HOME/.local/bin/harness-zone}"
MODEL=${JUDGE1_MODEL:-}   # 沒給環境變數：下面讀到 prompt 以後看這支單元的 mode.txt / 模式.txt，都沒有則依 zunft.toml 模式決定

if [ "$#" -ne 2 ]; then
    sed -n '2,5p' "$0"
    exit 2
fi
prompt=$(realpath "$1")
cases=$(realpath "$2")
beside=import.txt   # 這支 py 的函式共用的東西：Python 是 import.txt；模式.txt 寫「語言：rust」的是 型別.rs（use 和共用的型別）
unit_dir="$(dirname "$cases")"
mode_file="$unit_dir/模式.txt"
[ -f "$mode_file" ] || mode_file="$unit_dir/mode.txt"
[ -f "$mode_file" ] || mode_file="$unit_dir/../模式.txt"   # 引擎裡的一支沒有自己的 模式.txt 就照引擎的（跟 考.py 的 language_of 一樣，11/29）
[ -f "$mode_file" ] || mode_file="$unit_dir/../mode.txt"
if grep -qiE '^(語言|language|lang)[：:][[:space:]]*rust' "$mode_file" 2>/dev/null; then
    beside=型別.rs
    if [ ! -f "$unit_dir/型別.rs" ] && [ -f "$unit_dir/../型別.rs" ]; then
        beside=../型別.rs   # 引擎裡的一支：型別在上一層（整個引擎共用的一份）
    fi
fi
if grep -qiE '^(語言|language|lang)[：:][[:space:]]*c[[:space:]]*$' "$mode_file" 2>/dev/null; then
    beside=型別.h   # C 的一支（11/29）：這一支的 型別.h（#include 和共用的型別），考的時候放最前面
fi
for f in "$prompt" "$cases" "$unit_dir/$beside"; do
    if [ ! -f "$f" ]; then
        echo "沒有這個檔：$f"
        exit 2
    fi
done

_read_builder() {
    [ -f "$1" ] || return 0
    sed -nE 's/^(誰寫|builder)[：:][[:space:]]*//Ip' "$1" | head -1 | tr -d ' \r\n'
}
if [ -z "$MODEL" ] && [ ! -f "$unit_dir/模式.txt" ] && [ ! -f "$unit_dir/mode.txt" ] && [ -f "$unit_dir/../型別.rs" ]; then
    MODEL=$(_read_builder "$unit_dir/../模式.txt")
    [ -n "$MODEL" ] || MODEL=$(_read_builder "$unit_dir/../mode.txt")
fi
if [ -z "$MODEL" ]; then
    MODEL=$(_read_builder "$unit_dir/模式.txt")
    [ -n "$MODEL" ] || MODEL=$(_read_builder "$unit_dir/mode.txt")
fi
if [ -z "$MODEL" ] && [ -f "$unit_dir/本機AI.txt" ]; then
    MODEL=$(tr -d ' \r\n' < "$unit_dir/本機AI.txt")
fi
if [ -z "$MODEL" ]; then
    rt_mode=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import zunft_config; print(zunft_config.get_runtime_mode())' "$(dirname "$0")" 2>/dev/null || echo hybrid)
    if [ "$rt_mode" = "cloud" ]; then
        MODEL=deepseek
    else
        MODEL=gemma4
    fi
fi
# 每個模型的開法：跟 judge/實驗/模型卡.json 那張卡的開法一樣，改了模型卡這裡也要改。
case "$MODEL" in
    flint)
        PORT=8071; LABEL="Flint 40B"; CARDS="0,1"; BORROW="3060＋2060（Flint -ts 4,1、32K）"; RUNNER=flint
        SERVER=(nice -n 10 taskset -c 0-5 "$LLAMA_UP_BIN"
               -m "$HOME/models-backup/flint-UD-Q4_K_XL.gguf" --host 127.0.0.1 --port "$PORT"
               -t 4 -ngl 99 -ts 4,1 --n-cpu-moe 20 -c 32768 -np 1 -fa on --jinja
               --reasoning-format deepseek --top-k 20 --min-p 0) ;;
    flint-terse)   # Flint 掛 gyohng 的 flint-terse LoRA（推理比較短）：作者只支援官方 int4 這個底；跑的設定照 flint（11/24 kai「Try Flint. Less thinking one」）
        PORT=8071; LABEL="Flint 40B terse"; CARDS="0,1"; BORROW="3060＋2060（Flint terse -ts 4,1、32K）"; RUNNER=flint
        SERVER=(nice -n 10 taskset -c 0-5 "$LLAMA_UP_BIN"
               -m "$HOME/models-backup/flint-int4/flint-int4-q4_1.gguf" --lora "$HOME/models-backup/flint-terse-lora/flint-terse.gguf"
               --host 127.0.0.1 --port "$PORT"
               -t 4 -ngl 99 -ts 4,1 --n-cpu-moe 20 -c 32768 -np 1 -fa on --jinja
               --reasoning-format deepseek --top-k 20 --min-p 0) ;;
    inkling)   # 12/5：自家雙卡引擎 inkling_engine2 serve normal 動態掛載 k08 F16 LoRA（0 精度損失、對齊訓練溫度 1.0）
        PORT=8081; LABEL="Inkling 2 Mini k08-lora (inkling_engine2)"; CARDS="0,1"; BORROW="3060＋2060（inkling_engine2 normal、k08 F16 LoRA）"; RUNNER=inkling
        DSH_PATCH="$(dirname "$0")/dsh_inkling.patch.yml"
        SERVER=(env INKLING_DEFAULT_TEMP=1.0 nice -n 10 taskset -c 0-5 "$INKLING_ENGINE_BIN"
               serve normal "$HOME/models-inkling/Inkling-2-Mini-IQ4_NL.gguf" "127.0.0.1:$PORT"
               --lora "$HOME/models-inkling/k08-lora/k08-lora-F16.gguf") ;;
    inkling-base)   # 原版未微調 Inkling 2 Mini（留著對照／退回用）
        PORT=8081; LABEL="Inkling 2 Mini"; CARDS="0,1"; BORROW="3060＋2060（inkling_engine2 shared、原版）"; RUNNER=inkling
        DSH_PATCH="$(dirname "$0")/dsh_inkling.patch.yml"
        SERVER=(nice -n 10 taskset -c 0-5 "$INKLING_ENGINE_BIN"
               serve shared "$HOME/models-inkling/Inkling-2-Mini-IQ4_NL.gguf" "127.0.0.1:$PORT") ;;
    inkling-selftune|inkling-k08)   # 12/5：自家引擎 inkling_engine2 動態掛載 k08 F16 LoRA（考試模式不靜默退回 DeepSeek）
        PORT=8081; LABEL="Inkling self-fine-tuning（inkling_engine2＋F16 外掛）"; CARDS="0,1"; BORROW="3060＋2060（inkling_engine2 normal、k08 F16 LoRA）"; RUNNER=inkling; ALLOW_FALLBACK=0
        DSH_PATCH="$(dirname "$0")/dsh_inkling.patch.yml"
        SERVER=(env INKLING_DEFAULT_TEMP=1.0 nice -n 10 taskset -c 0-5 "$INKLING_ENGINE_BIN"
               serve normal "$HOME/models-inkling/Inkling-2-Mini-IQ4_NL.gguf" "127.0.0.1:$PORT"
               --lora "$HOME/models-inkling/k08-lora/k08-lora-F16.gguf") ;;
    inkling-llama)   # 對照組：llama.cpp（inkling-2card）跑原本的 IQ4_NL
        PORT=8081; LABEL="Inkling 2 Mini（llama.cpp）"; CARDS="0,1"; BORROW="3060＋2060（llama.cpp inkling-2card、原本）"; RUNNER=inkling; ALLOW_FALLBACK=0
        DSH_PATCH="$(dirname "$0")/dsh_inkling.patch.yml"
        SERVER=(env LLAMA_INKLING_OUTER_DEV=1 nice -n 10 taskset -c 0-5 "$LLAMA_INKLING_BIN"
               -m "$HOME/models-inkling/Inkling-2-Mini-IQ4_NL.gguf" --host 127.0.0.1 --port "$PORT" -t 4 -c 32768 -np 1
               -fa on --jinja --reasoning-format deepseek -ngl 99 -ub 256 -ts 1,0 -ot 'blk\.(5|1[89]|2[0-3])\.ffn_.*_exps\.weight=CPU') ;;
    inkling-unc)   # 12/2 kai 定為預設引擎：自家雙卡引擎 inkling_engine2 跑 AtomicChat uncensored AD-Q4_K
        PORT=8081; LABEL="Inkling 2 Mini uncensored"; CARDS="0,1"; BORROW="3060＋2060（inkling_engine2 uncensored 雙卡、32K、KV 16-bit）"; RUNNER=inkling
        DSH_PATCH="$(dirname "$0")/dsh_inkling_unc.patch.yml"
        SERVER=(nice -n 10 taskset -c 0-5 "$INKLING_ENGINE_BIN"
               serve unc "$HOME/models-inkling/atomicchat-uncensored/Inkling-2-Mini-Uncensored-AD-Q4_K.gguf" "127.0.0.1:$PORT") ;;
    gemma4|gemma4-e4b)   # 12/9：預設本機 Code Builder：Gemma 4 E4B IT + 壬 LoRA（單卡 RTX 2060，:8019，2060 忙線自動退回 DeepSeek）
        PORT=8019; LABEL="Gemma 4 E4B IT (壬 LoRA)"; CARDS="1"; BORROW="2060（Gemma 4 E4B IT＋壬 LoRA，:8019）"; RUNNER=gemma4; ALLOW_FALLBACK=1
        DSH_PATCH="$(dirname "$0")/dsh_gemma4.patch.yml"
        SERVER=(nice -n 10 taskset -c 0-5 "$LLAMA_INKLING_BIN"
               -m "${ZUNFT_GEMMA4_MODEL:-$HOME/models-gemma4e4b/gguf/gemma-4-E4B_q4_0-it.gguf}"
               --lora "${ZUNFT_GEMMA4_LORA:-$HOME/products/cpt/考/gemma4e4b探針_1207/練/壬_IT三層_2e-5_2輪_僅attention_asstLoss/adapter.gguf}"
               --host 127.0.0.1 --port "$PORT" -c 12288 -ngl 99 -fa on -np 1 --jinja) ;;
    gemma4-base)   # 本機 Gemma 4 E4B IT 原版（單卡 RTX 2060，:8019，對照用，不靜默退回 DeepSeek）
        PORT=8019; LABEL="Gemma 4 E4B IT (base)"; CARDS="1"; BORROW="2060（Gemma 4 E4B IT base，:8019）"; RUNNER=gemma4; ALLOW_FALLBACK=0
        DSH_PATCH="$(dirname "$0")/dsh_gemma4.patch.yml"
        SERVER=(nice -n 10 taskset -c 0-5 "$LLAMA_INKLING_BIN"
               -m "${ZUNFT_GEMMA4_MODEL:-$HOME/models-gemma4e4b/gguf/gemma-4-E4B_q4_0-it.gguf}"
               --host 127.0.0.1 --port "$PORT" -c 12288 -ngl 99 -fa on -np 1 --jinja) ;;
    deepseek)   # 不是本機模型：DeepSeek 1017 在 dsh 裡寫（寫_deepseek.py），不用顯卡、不登記使用表（kai 11/24「DeepSeek for the code」）
        PORT=0; LABEL="DeepSeek 1017"; CARDS=""; BORROW=""; RUNNER=deepseek; SERVER=() ;;
    haiku)   # 12/2 kai「Y」：叫卡的函式由 Haiku 在碰得到卡的地方寫（自己編、經過 借卡.sh 在真的卡上試）。它寫好的程式檔用 JUDGE1_CODE 給；
             # 系統不叫任何模型，照樣拿假例子考、存成一場、記進 場.jsonl（寫_deepseek.py 看到 JUDGE1_CODE 就不開 dsh）。
        if [ -z "${JUDGE1_CODE:-}" ] || [ ! -f "${JUDGE1_CODE}" ]; then echo "haiku 要用 JUDGE1_CODE=<它寫好的程式檔> 給程式"; exit 2; fi
        export JUDGE1_WRITER="Haiku（在卡上寫）"
        PORT=0; LABEL="Haiku（在卡上寫）"; CARDS=""; BORROW=""; RUNNER=deepseek; SERVER=() ;;
    *) echo "不認得的本機 AI：$MODEL（flint、flint-terse、inkling、inkling-unc、gemma4、gemma4-e4b、gemma4-base、deepseek、haiku）"; exit 2 ;;
esac

# 12/2：這支 py 的 模式.txt 可以寫一行「Haiku 寫：<函式> <函式>…」——那幾個函式叫卡，由 Haiku 在碰得到卡的地方寫。
# 沒用 JUDGE1_MODEL=haiku 和 JUDGE1_CODE 送那幾個，就不送，說清楚交給誰。
fn_name=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["函式"])' "$cases")
haiku_list=$(sed -n 's/^Haiku 寫[：:][[:space:]]*//p' "$(dirname "$prompt")/模式.txt" 2>/dev/null | head -1)
if [ -n "$haiku_list" ] && echo " $haiku_list " | grep -q " $fn_name " && [ "$MODEL" != haiku ]; then
    echo "$fn_name 由 Haiku 在卡上寫（這支 py 的 模式.txt「Haiku 寫」那一行），不送本機 AI。prompt 和假例子用 harness try 試好就停，交回維護的人。"
    exit 4
fi

exec 9>/tmp/judge1_送.lock
flock 9   # 一次只跑一場

name=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["函式"])' "$cases")
tag="j1-$name-$(date +%m%d-%H%M%S)"

# 關鍵檢查點門檻：直接打 送.sh 或 harness send 也必須通過第 1、2 站關鍵檢查點，禁止繞過 compare-save 或偷塞行數限制。
if ! python3 "$(dirname "$0")/關鍵點.py" check-send "$prompt" "$cases"; then
    exit 1
fi

# 那條法：這支 py 的函式清單第一次送的時候記下來；之後 設計.md 的函式多了、少了、改名了，或要送的函式不在清單裡，都不送。
if ! python3 "$(dirname "$0")/函式清單.py" "$(dirname "$prompt")" "$name"; then
    exit 1
fi
list=$(mktemp /tmp/judge1_空清單_XXXX.json)
echo '[]' > "$list"

model_up() { curl -sf -m 3 "http://127.0.0.1:$PORT/health" >/dev/null; }

note() {   # 在使用表「登記」那一串的最後加一行，或在自己那一行後面接一句（若無使用表則略過）
    [ -n "${SCHEDULE:-}" ] && [ -f "$SCHEDULE" ] || return 0
    python3 - "$SCHEDULE" "$tag" "$1" "$2" <<'EOF'
import re, sys
from pathlib import Path
path, tag, kind, words = sys.argv[1:]
p = Path(path)
lines = p.read_text().split("\n")
if kind == "登記":
    last = max(i for i, l in enumerate(lines) if re.match(r"  - \*\*\d{4}-\d\d-\d\d \d\d:\d\d 登記", l))
    lines.insert(last + 1, words)
else:
    mine = next(i for i, l in enumerate(lines) if f"送.sh {tag}" in l)
    lines[mine] += words
p.write_text("\n".join(lines))
EOF
}

# 這支 py 其他已經寫好、過了的函式：考的時候放在前面，prompt 接上「not in your file」那一段（已有的函式.py）。一個都沒有就照 agent 寫的送。
send_prompt="$prompt"
mapfile -t ready < <(python3 "$(dirname "$0")/已有的函式.py" "$(dirname "$prompt")" "$name" "$prompt")
if [ "${#ready[@]}" = 2 ]; then
    export CHAIN_FRONT="${ready[0]}"
    send_prompt="${ready[1]}"
    echo "已有的函式放在前面：$CHAIN_FRONT；送出去的 prompt：$send_prompt"
fi

ALLOW_FALLBACK=${ALLOW_FALLBACK:-1}
[ "${JUDGE1_NO_FALLBACK:-0}" = 1 ] && ALLOW_FALLBACK=0
can_fallback() { { [ "$RUNNER" = inkling ] || [ "$RUNNER" = gemma4 ]; } && [ "$ALLOW_FALLBACK" = 1 ]; }

fallback_dsh() {
    echo "顯卡忙線／過載（$1），自動改用 DeepSeek 1017。"
    RUNNER=deepseek
    DSH_PATCH=""
    LABEL="DeepSeek 1017（顯卡忙線備援）"
}

started=0
server_pid=0
if [ "$RUNNER" != deepseek ]; then   # 下面到 fi 是本機模型才有的：對埠上的模型、登記使用表、開模型
# 埠上已經有伺服器：開的模型檔要跟這次要的一樣（flint 和 flint-terse 都用 8071、inkling 和 inkling-unc 都用 8081，11/24），不一樣就不送（inkling 則改退回 dsh）
if model_up; then
    want=$(basename "$(printf '%s\n' "${SERVER[@]}" | grep -m1 '\.gguf$')")
    have=$(curl -sf -m 5 "http://127.0.0.1:$PORT/props" | python3 -c 'import json,sys,os; print(os.path.basename(json.load(sys.stdin).get("model_path","")))' 2>/dev/null)
    if [ "$have" != "$want" ]; then
        if can_fallback; then
            fallback_dsh "$PORT 上開的是 ${have:-認不出}，非 $want"
        else
            echo "不送：$PORT 上開的是 ${have:-（認不出）}，這次要的是 $want（$LABEL）。等它關了再送。"
            exit 1
        fi
    fi
fi
if [ "$RUNNER" != deepseek ] && ! model_up; then
    # 若本機推論執行檔或模型檔不存在，立即退回雲端 builder（避免空等 5 分鐘）
    want_gguf=$(printf '%s\n' "${SERVER[@]}" | grep -m1 '\.gguf$' || true)
    if [ -n "$want_gguf" ] && [ ! -f "$want_gguf" ]; then
        if can_fallback; then
            fallback_dsh "找不到本機模型檔（$want_gguf）"
        else
            echo "不送：找不到本機模型檔（$want_gguf），請設定 zunft.toml 或改用 builder: deepseek"
            exit 1
        fi
    fi
fi
if [ "$RUNNER" != deepseek ] && ! model_up; then
    # 只有會用到 3060（GPU 0）的模型才讓 Scout 副手讓位；gemma4 跑 2060（GPU 1）不干擾 3060
    if [ "$RUNNER" != gemma4 ] && [ -f "$HARNESS_ZONE_BIN" ] && bash "$HARNESS_ZONE_BIN" list 2>/dev/null | grep -q 'scout-gemma4'; then
        bash "$HARNESS_ZONE_BIN" stop scout-gemma4 >/dev/null 2>&1 || true
        sleep 1
    fi
    busy_reason=""
    if [ "$RUNNER" = gemma4 ]; then
        # gemma4 只用 RTX 2060（GPU 1），只需確認 2060 空閒 VRAM >= 3600 MiB 且負載 < 30%
        if command -v nvidia-smi >/dev/null 2>&1; then
            free_2060=$(nvidia-smi -i 1 --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1 | tr -d ' ')
            util_2060=$(nvidia-smi -i 1 --query-gpu=utilization.gpu --format=csv,noheader,nounits 2>/dev/null | head -1 | tr -d ' ')
            if [ "${free_2060:-0}" -lt 3600 ] || [ "${util_2060:-0}" -ge 30 ]; then
                busy_reason="RTX 2060 使用中（剩餘 VRAM ${free_2060:-0} MiB，負載 ${util_2060:-0}%）"
            fi
        fi
    else
        other=$(pgrep -a -x -r R,S,D,I,T 'llama-server|inkling_engine2' || true)   # 只看還活著的：關掉以後沒被收走的殭屍（Z）不算在用顯卡
        if [ -n "$other" ]; then
            busy_reason="別的模型在跑：$(echo "$other" | head -1 | cut -c1-100)"
        fi
        if [ -z "$busy_reason" ] && [ "$RUNNER" = inkling ] && command -v nvidia-smi >/dev/null 2>&1; then
            # 桌面常駐會佔 GPU1（2060）約 760 MiB，且瀏覽器會有 ~4 MiB compute process；避開桌面基線，改看實際 compute VRAM >= 500 MiB 或總 VRAM >= 2000 MiB
            compute_vram=$(nvidia-smi --query-compute-apps=used_memory --format=csv,noheader,nounits 2>/dev/null | awk '{s+=$1} END {print s+0}')
            vram_used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null | awk '{s+=$1} END {print s+0}')
            gpu_util=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits 2>/dev/null | awk 'BEGIN{m=0} {if($1+0>m) m=$1+0} END {print m}')
            if [ "${compute_vram:-0}" -ge 500 ] || [ "${vram_used:-0}" -ge 2000 ] || [ "${gpu_util:-0}" -ge 30 ]; then
                busy_reason="顯卡使用中（compute VRAM ${compute_vram} MiB，總 VRAM ${vram_used} MiB，負載 ${gpu_util}%）"
            fi
        fi
        if [ -z "$busy_reason" ] && [ "$RUNNER" = inkling ] && [ -f "$SCHEDULE" ]; then
            last_sched=$(tail -1 "$SCHEDULE")
            if echo "$last_sched" | grep -q '登記' && ! echo "$last_sched" | grep -qE '\*\*[^*]*(做完|歸還|已還|停了|已關|已空)[^*]*\*\*'; then
                busy_reason="SCHEDULE-li-dev.md 有未歸還登記"
            fi
        fi
    fi
    if [ -n "$busy_reason" ]; then
        if can_fallback; then
            fallback_dsh "$busy_reason"
        else
            echo "不送：$busy_reason"
            exit 1
        fi
    fi
fi
if [ "$RUNNER" != deepseek ] && ! model_up; then
    note 登記 "  - **$(date '+%Y-%m-%d %H:%M') 登記（harness/judge1.0 送.sh $tag：$name 一個函式送 $LABEL（:$PORT））**：登記時沒有模型佔卡。**借 $BORROW**，一場最多 12 分；跑完這支自己關、在這行後面註明。"
    CUDA_VISIBLE_DEVICES=$CARDS setsid nohup "${SERVER[@]}" > "/tmp/judge1_${MODEL}_$tag.log" 2>&1 &
    server_pid=$!
    started=1
    for _ in $(seq 1 60); do
        sleep 5
        model_up && break
    done
    if ! model_up; then
        kill "$server_pid" 2>/dev/null || true
        started=0
        note 歸還 " **沒開起來，已關**。"
        if can_fallback; then
            fallback_dsh "$LABEL 開不起來（詳見 /tmp/judge1_${MODEL}_$tag.log）"
        else
            echo "$LABEL 開不起來（等了 5 分鐘）：看 /tmp/judge1_${MODEL}_$tag.log"
            exit 1
        fi
    fi
fi

fi

status=0
EFFECTIVE_RUNNER="${JUDGE1_RUNNER:-direct}"
if [ "$EFFECTIVE_RUNNER" = direct ] && [ "$MODEL" != haiku ]; then
    direct_backend="$MODEL"
    [ "$RUNNER" = deepseek ] && direct_backend="deepseek"
    JUDGE1_DIRECT_BACKEND="$direct_backend" JUDGE1_WRITER="$LABEL" \
        python3 "$(dirname "$0")/寫_code_direct.py" "$tag" "$send_prompt" "$cases" "${CHAIN_FRONT:-}" || status=$?
elif [ "$RUNNER" = deepseek ]; then
    python3 "$(dirname "$0")/寫_deepseek.py" "$tag" "$send_prompt" "$cases" "${CHAIN_FRONT:-}" || status=$?
elif [ -n "${DSH_PATCH:-}" ] && [ "$EFFECTIVE_RUNNER" != stage_run ]; then
    writer_tag="$LABEL"
    [ "$RUNNER" = inkling ] && writer_tag="$LABEL (inkling_engine2)"
    JUDGE1_DSH_PATCH="$DSH_PATCH" JUDGE1_WRITER="$writer_tag" \
        python3 "$(dirname "$0")/寫_deepseek.py" "$tag" "$send_prompt" "$cases" "${CHAIN_FRONT:-}" || status=$?
else
    if [ ! -x "$JUDGE/實驗/連做.sh" ]; then
        echo "error: legacy runner '$JUDGE/實驗/連做.sh' not found; use default JUDGE1_RUNNER=direct" >&2
        status=1
    else
        "$JUDGE/實驗/連做.sh" "$RUNNER" "$tag" "$send_prompt" "$cases" "$list" || status=$?
    fi
fi

if [ "$started" = 1 ]; then
    kill "$server_pid" 2>/dev/null || true
    for _ in $(seq 1 20); do   # 等它真的關掉、顯卡放出來，下一場才不會看到「別的模型在用」
        kill -0 "$server_pid" 2>/dev/null || break
        sleep 1
    done
    note 歸還 " **跑完，已歸還**（$(date '+%H:%M')，結束碼 $status）。"
fi
# 連做.sh 只要跑得完就回 0，沒過的場也是 0（11/23 example_line 沒過那一場記的就是 0）。這裡照總表：這一場不是「全過」，結束碼就不是 0。
passed=true
if ! python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import 已有的函式 as H; sys.exit(0 if H.passed(sys.argv[2]) else 1)' "$(dirname "$0")" "$tag-1"; then
    passed=false
    [ "$status" = 0 ] && status=1
fi
rm -f "$list"
# 記下這一場是哪個函式的，給整支 py 的報告用（harness py <資料夾>）：prompt 檔所在的資料夾就是這支 py 的資料夾。
python3 - "$(dirname "$prompt")/場.jsonl" "$name" "$tag-1" "$status" "$passed" "$LABEL" <<'EOF'
import json, sys, time
path, name, run, status, passed, model = sys.argv[1:]
row = {"函式": name, "場": run, "時間": time.strftime("%Y-%m-%d %H:%M"), "全過": passed == "true", "結束碼": int(status), "模型": model}
open(path, "a", encoding="utf-8").write(json.dumps(row, ensure_ascii=False) + "\n")
EOF
if [ "$passed" = true ]; then
    echo "這一場全過。名字：$tag-1（再看一次報告：harness report $tag-1）"
else
    echo "這一場沒有全過（結果在上面的報告）。名字：$tag-1（再看一次報告：harness report $tag-1）"
fi
exit "$status"
}

main "$@"
