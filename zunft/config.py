"""zunft/config.py（原 tools/judge1/zunft_config.py）：統一設定載入器（zunft.toml + ZUNFT_* 環境變數 + 向下相容預設值）。

設計原則：
1. 全雲端（0 GPU）與本地混合模式皆透過 4 個標準 OpenAI 相容模型槽設定：
   architect / auditor / builder (+ builder_fallback) / scout。
2. Fail-Closed：若明確指定 ZUNFT_CONFIG 但檔案不存在、TOML 語法損毀、或端點非 http(s)://，立即丟出 ValueError。
3. 零破壞向下相容：若未建立 zunft.toml，維持既有的本機預設行為。
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import tomllib
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]   # zunft/config.py -> repo root (or site-packages when installed)
DEFAULT_USER_CONFIG = Path.home() / ".config" / "zunft" / "zunft.toml"

VALID_SLOTS = ("architect", "auditor", "builder", "builder_fallback", "scout", "gate")
SUPPORTED_LANGS = {
    "en": "English",
    "zh-TW": "繁體中文",
}


def normalize_lang(raw: str) -> str:
    """正規化語言代碼（en / zh-TW）；無效代碼 Fail-Closed 丟 ValueError。"""
    s = str(raw or "").strip().lower().replace("_", "-")
    if s in ("en", "en-us", "en-gb", "english"):
        return "en"
    if s in ("zh", "zh-tw", "zh-hant", "tc", "繁中", "繁體中文"):
        return "zh-TW"
    opts = ", ".join(f"{k} ({v})" for k, v in SUPPORTED_LANGS.items())
    raise ValueError(f"[ENV] Unsupported language: {raw!r}. Available: {opts}")


def get_lang(start_dir: Path | str | None = None) -> str:
    """決定目前語言：ZUNFT_LANG -> zunft.toml [zunft].lang -> 系統 LANG -> 'en'。"""
    env_lang = os.environ.get("ZUNFT_LANG", "").strip()
    if env_lang:
        return normalize_lang(env_lang)
    try:
        cfg, _ = load_config(start_dir)
        z = cfg.get("zunft") if isinstance(cfg.get("zunft"), dict) else {}
        cfg_lang = str(z.get("lang") or "").strip()
        if cfg_lang:
            return normalize_lang(cfg_lang)
    except ValueError:
        pass
    sys_locale = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").lower()
    if sys_locale.startswith("zh"):
        return "zh-TW"
    return "en"



def msg(en: str, zh: str) -> str:
    """User-facing text in the current language (get_lang): zh-TW gets `zh`, everything else `en`.
    Both are written out in full at the call site, so each language reads naturally on its own."""
    return zh if get_lang() == "zh-TW" else en

def model_call_failed(slot: str, url: str, exc: BaseException) -> str:
    """Why a model call failed, for a person: which slot, which address, and what to set.
    Used when the HTTP call itself fails (no server, refused, timeout, 401/403/404, ...)."""
    import urllib.error
    code = getattr(exc, "code", None)
    if isinstance(exc, urllib.error.HTTPError) and code in (401, 403):
        return msg(
            f"[ENV] The {slot} model at {url} refused the request (HTTP {code}): the API key is missing or wrong. "
            f"Set the key named by api_key_env in [models.{slot}] (for example DEEPSEEK_API_KEY), then check with: zunft doctor",
            f"[ENV] {slot} 模型 {url} 拒絕了請求（HTTP {code}）：API Key 沒設或不對。"
            f"請設定 [models.{slot}] 的 api_key_env 指定的變數（例如 DEEPSEEK_API_KEY），再用 zunft doctor 檢查",
        )
    reason = f"HTTP {code}" if code else str(getattr(exc, "reason", "") or exc)
    return msg(
        f"[ENV] Cannot reach the {slot} model at {url} ({reason}). "
        f"Set [models.{slot}] with `zunft models use <preset> --slot {slot}` (list: `zunft models`), "
        f"then check with: zunft doctor",
        f"[ENV] 連不到 {slot} 模型 {url}（{reason}）。"
        f"請用 `zunft models use <預設> --slot {slot}` 設定 [models.{slot}]（清單：`zunft models`），再用 zunft doctor 檢查",
    )


def no_model_set(slot: str) -> str:
    """The [models.<slot>] table is missing: say so and name the command that sets it.
    Zunft used to fall back to the author's local proxy here, which only exists on the author's machine."""
    return msg(
        f"[ENV] No {slot} model is set: [models.{slot}] is missing in zunft.toml. "
        f"Pick one with `zunft models use <preset> --slot {slot}` (list: `zunft models`), then check with: zunft doctor",
        f"[ENV] 尚未設定 {slot} 模型：zunft.toml 裡沒有 [models.{slot}]。"
        f"請用 `zunft models use <預設> --slot {slot}` 選一個（清單：`zunft models`），再用 zunft doctor 檢查",
    )


def set_lang(lang: str, target_path: Path | None = None) -> tuple[str, Path]:
    """驗證並持久化 [zunft].lang 至 zunft.toml（保留其餘設定不覆寫）。"""
    canonical = normalize_lang(lang)
    cfg_path = target_path or find_config_path() or DEFAULT_USER_CONFIG
    cfg_path = Path(cfg_path).expanduser()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if cfg_path.is_file():
        text = cfg_path.read_text(encoding="utf-8")
        if re.search(r"(?m)^\[zunft\]\s*$", text):
            if re.search(r"(?m)^\s*lang\s*=", text):
                text = re.sub(r'(?m)^(\s*lang\s*=\s*).*$', f'\\1"{canonical}"', text, count=1)
            else:
                text = re.sub(r"(?m)^(\[zunft\]\s*)$", f'\\1\nlang = "{canonical}"', text, count=1)
        else:
            text = f'[zunft]\nlang = "{canonical}"\n\n' + text
    else:
        text = f'[zunft]\nlang = "{canonical}"\n'
    cfg_path.write_text(text, encoding="utf-8")
    return canonical, cfg_path


def _env_lang_only() -> str:
    env_lang = os.environ.get("ZUNFT_LANG", "").strip()
    if env_lang:
        try:
            return normalize_lang(env_lang)
        except ValueError:
            pass
    sys_locale = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").lower()
    return "zh-TW" if sys_locale.startswith("zh") else "en"


def _msg(en: str, zh: str, read_config: bool = True) -> str:
    lang = get_lang() if read_config else _env_lang_only()
    return zh if lang == "zh-TW" else en


def validate_http_url(url: str, label: str = "endpoint") -> str:
    """只允許 http:// 或 https:// 端點（Fail-Closed，避免 file:// 等非預期協定）。"""
    cleaned = str(url or "").strip()
    if not cleaned.startswith(("http://", "https://")):
        raise ValueError(_msg(
            f"[ENV] {label} must start with http:// or https://: {cleaned!r}",
            f"[ENV] {label} 必須是 http:// 或 https:// 網址：{cleaned!r}",
        ))
    return cleaned


def find_config_path(start_dir: Path | str | None = None) -> Path | None:
    """依序尋找 zunft.toml：ZUNFT_CONFIG -> start_dir 往上 -> ~/.config/zunft/zunft.toml -> repo 根目錄。"""
    env_path = os.environ.get("ZUNFT_CONFIG", "").strip()
    if env_path:
        p = Path(env_path).expanduser()
        if not p.is_file():
            raise ValueError(_msg(
                f"[ENV] ZUNFT_CONFIG points to a non-existent file: {p}",
                f"[ENV] ZUNFT_CONFIG 指向的檔案不存在：{p}",
                read_config=False,
            ))
        return p.resolve()

    if start_dir is not None:
        cur = Path(start_dir).expanduser().resolve()
        if cur.is_file():
            cur = cur.parent
        for parent in (cur, *cur.parents):
            cand = parent / "zunft.toml"
            if cand.is_file():
                return cand

    for cand in (Path.cwd() / "zunft.toml", DEFAULT_USER_CONFIG, REPO_ROOT / "zunft.toml"):
        if cand.is_file():
            return cand.resolve()
    return None


def load_config(start_dir: Path | str | None = None) -> tuple[dict[str, Any], Path | None]:
    """讀取 zunft.toml；找不到時回傳 ({}, None)。語法錯或非 dict 立刻報錯。"""
    cfg_path = find_config_path(start_dir)
    if cfg_path is None:
        return {}, None
    try:
        raw = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(_msg(
            f"[ENV] Failed to parse config {cfg_path}: {exc}",
            f"[ENV] 無法解析設定檔 {cfg_path}：{exc}",
            read_config=False,
        )) from exc
    if not isinstance(raw, dict):
        raise ValueError(_msg(
            f"[ENV] Config root must be a TOML table: {cfg_path}",
            f"[ENV] 設定檔根層必須是 TOML table：{cfg_path}",
            read_config=False,
        ))
    return raw, cfg_path


def resolve_api_key(slot_cfg: dict[str, Any], slot: str = "") -> str:
    """解析模型槽 API Key：ZUNFT_<SLOT>_API_KEY -> api_key_env -> api_key_file；slot 沒指定 key 時才退回常見雲端 key。"""
    if slot:
        direct = os.environ.get(f"ZUNFT_{slot.upper()}_API_KEY", "").strip()
        if direct:
            return direct
    key_env = str(slot_cfg.get("api_key_env") or "").strip()
    if key_env:
        val = os.environ.get(key_env, "").strip()
        if val:
            return val
    key_file = str(slot_cfg.get("api_key_file") or "").strip()
    if key_file:
        p = Path(key_file).expanduser()
        if p.is_file():
            return p.read_text(encoding="utf-8").strip()
    # The slot names its own key: never send another provider's key to this endpoint.
    return "" if (key_env or key_file) else _shared_cloud_key()


def _shared_cloud_key() -> str:
    """For a slot that names no key: the first common cloud key that is set (older setups rely on this)."""
    for fallback_env in ("DEEPSEEK_API_KEY", "OPENROUTER_API_KEY", "OPENAI_API_KEY"):
        val = os.environ.get(fallback_env, "").strip()
        if val:
            return val
    legacy_key = Path.home() / ".config" / "openrouter" / "key"
    if legacy_key.is_file():
        return legacy_key.read_text(encoding="utf-8").strip()
    return ""


def get_slot(slot: str, start_dir: Path | str | None = None) -> dict[str, Any]:
    """取得指定模型槽的設定 dict（合併 ZUNFT_<SLOT>_URL / _MODEL 環境變數覆寫）。"""
    if slot not in VALID_SLOTS:
        raise ValueError(_msg(
            f"[ENV] Unsupported model slot: {slot} (choices: {', '.join(VALID_SLOTS)})",
            f"[ENV] 不支援的模型槽：{slot}（可選：{', '.join(VALID_SLOTS)}）",
        ))
    cfg, _ = load_config(start_dir)
    models = cfg.get("models") if isinstance(cfg.get("models"), dict) else {}
    raw = models.get(slot) if isinstance(models.get(slot), dict) else {}
    merged = dict(raw)
    prefix = f"ZUNFT_{slot.upper()}_"
    for field in ("url", "model", "mode", "reasoning_effort"):
        val = os.environ.get(prefix + field.upper(), "").strip()
        if val:
            merged[field] = val
    return merged


def get_runtime_mode(start_dir: Path | str | None = None) -> str:
    """回傳 'cloud' 或 'hybrid'（預設依設定檔，未設定時視是否設定 local_zone 而定）。"""
    env_mode = os.environ.get("ZUNFT_MODE", "").strip().lower()
    if env_mode in ("cloud", "hybrid"):
        return env_mode
    cfg, _ = load_config(start_dir)
    z = cfg.get("zunft") if isinstance(cfg.get("zunft"), dict) else {}
    mode = str(z.get("mode") or "").strip().lower()
    if mode in ("cloud", "hybrid"):
        return mode
    return "hybrid"


def get_data_dir(start_dir: Path | str | None = None) -> Path | None:
    """回傳 ZUNFT_DATA_DIR 或 zunft.toml [zunft].data_dir（若未設定則回傳 None）。"""
    env_dir = os.environ.get("ZUNFT_DATA_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser()
    cfg, _ = load_config(start_dir)
    z = cfg.get("zunft") if isinstance(cfg.get("zunft"), dict) else {}
    raw = str(z.get("data_dir") or "").strip()
    return Path(raw).expanduser() if raw else None


def get_products_dir(start_dir: Path | str | None = None) -> Path:
    """回傳產品根目錄（ZUNFT_PRODUCTS_DIR -> zunft.toml [zunft].products_dir -> ~/products）。"""
    env_dir = os.environ.get("ZUNFT_PRODUCTS_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser()
    cfg, _ = load_config(start_dir)
    z = cfg.get("zunft") if isinstance(cfg.get("zunft"), dict) else {}
    raw = str(z.get("products_dir") or "").strip()
    return Path(raw).expanduser() if raw else (Path.home() / "products")


def find_ruff(start_dir: Path | str | None = None) -> str:
    """尋找 ruff 執行檔：ZUNFT_RUFF -> zunft.toml [tools].ruff -> PATH -> venv -> legacy。"""
    env_ruff = os.environ.get("ZUNFT_RUFF", "").strip()
    if env_ruff:
        return env_ruff
    cfg, _ = load_config(start_dir)
    tools = cfg.get("tools") if isinstance(cfg.get("tools"), dict) else {}
    cfg_ruff = str(tools.get("ruff") or "").strip()
    if cfg_ruff:
        return str(Path(cfg_ruff).expanduser())
    exe_dir = Path(sys.executable).parent
    for cand in (
        shutil.which("ruff"),
        str(exe_dir / "ruff"),
        str(exe_dir / "ruff.exe"),
        str(Path(sys.executable).resolve().parent / "ruff"),
        str(REPO_ROOT / ".venv" / "bin" / "ruff"),
    ):
        if cand and Path(cand).is_file():
            return cand
    return "ruff"


def cli_command() -> list[str]:
    """The zunft CLI as a command list, run with the current interpreter (works whether or not the venv is activated)."""
    return [sys.executable, "-m", "zunft"]


def get_tool_path(key: str, default: str = "", start_dir: Path | str | None = None) -> str:
    """讀取 ZUNFT_<KEY> 或 zunft.toml [tools].<key>，否則回傳 default。"""
    env_val = os.environ.get(f"ZUNFT_{key.upper()}", "").strip()
    if env_val:
        return str(Path(env_val).expanduser())
    cfg, _ = load_config(start_dir)
    tools = cfg.get("tools") if isinstance(cfg.get("tools"), dict) else {}
    raw = str(tools.get(key) or "").strip()
    if raw:
        return str(Path(raw).expanduser())
    return default
