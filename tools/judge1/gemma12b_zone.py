"""薄 I/O 外殼：在 harness-zone 隨叫隨開 Gemma 4 12B CPT Layer 1+2（RTX 3060），閒置自動歸還顯存。"""
from __future__ import annotations

import shlex
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from zunft import config as zunft_config  # noqa: E402

_AUDITOR_SLOT = zunft_config.get_slot("auditor")
PORT = int(_AUDITOR_SLOT.get("port", 8071))
HEALTH_URL = f"http://127.0.0.1:{PORT}/health"
CHAT_URL = f"http://127.0.0.1:{PORT}/v1/chat/completions"
LLAMA_BIN = zunft_config.get_tool_path("llama_server", str(Path.home() / "llama-build" / "inkling-2card" / "build" / "bin" / "llama-server"))
MODEL_PATH = str(Path(_AUDITOR_SLOT.get("model_path") or (Path.home() / "models-scout" / "gemma-4-12B-it-qat-UD-Q4_K_XL.gguf")).expanduser())
LORA_PATH = str(Path(_AUDITOR_SLOT.get("lora_path") or (Path.home() / "history" / "harness" / "歷史CPT" / "pod_loras" / "gemma12b_layer12_lr15e6_ep2.gguf")).expanduser())
HARNESS_ZONE = zunft_config.get_tool_path("harness_zone", str(Path.home() / ".local" / "bin" / "harness-zone"))
ZONE_NAME = "gemma12b-arch"
TOUCH_FILE = Path("/tmp/gemma12b_arch_last_used")
MIN_FREE_MIB = int(_AUDITOR_SLOT.get("min_free_mib", 8500))


def touch() -> None:
    TOUCH_FILE.write_text(str(int(time.time())), encoding="utf-8")


def _health_ok() -> bool:
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def _gpu0_free_mib() -> int | None:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--id=0", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
            text=True,
            timeout=5,
        ).strip()
        return int(out.splitlines()[0].strip())
    except Exception:
        return None


def ensure_server(idle_s: int = 300) -> str:
    touch()
    if _health_ok():
        return CHAT_URL
    free_mib = _gpu0_free_mib()
    if free_mib is not None and free_mib < MIN_FREE_MIB:
        raise RuntimeError(f"GPU_BUSY: RTX 3060 僅剩 {free_mib} MiB（需 >= {MIN_FREE_MIB} MiB），暫不啟動 12B CPT")
    inner = (
        f"CUDA_VISIBLE_DEVICES=0 {shlex.quote(LLAMA_BIN)} "
        f"-m {shlex.quote(MODEL_PATH)} --lora {shlex.quote(LORA_PATH)} "
        f"--host 127.0.0.1 --port {PORT} -c 32768 -ngl 99 -fa on -np 1 --jinja --reasoning-budget 2048 & "
        f"LPID=$!; while kill -0 $LPID 2>/dev/null; do sleep 10; "
        f"LAST=$(cat {shlex.quote(str(TOUCH_FILE))} 2>/dev/null || echo 0); NOW=$(date +%s); "
        f"if [ $((NOW - LAST)) -ge {int(idle_s)} ]; then kill $LPID 2>/dev/null; break; fi; done; "
        f"wait $LPID 2>/dev/null || true"
    )
    subprocess.run(["bash", HARNESS_ZONE, "run", ZONE_NAME, inner], check=True)
    for _ in range(30):
        time.sleep(1)
        if _health_ok():
            touch()
            return CHAT_URL
    raise RuntimeError("無法在 30 秒內啟動本機 Gemma 4 12B CPT（gemma12b-arch）")
