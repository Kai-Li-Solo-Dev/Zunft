"""薄 HTTP 外殼：本機跨平台 Harness Board 伺服器（預設 127.0.0.1，加 --lan 開放區網／Tailscale 手機連線）。"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD_HTML = HERE / "board.html"
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import status_io  # noqa: E402


def _read_ref(repo_id: str, ref: str, repos: list[str] | None) -> str:
    rel_file = ref.split("#", 1)[0].strip()
    if not rel_file or ".." in Path(rel_file).parts:
        return "（無效的檔案參考）"
    for r in status_io.discover_repos(repos):
        if r.name == repo_id:
            target = (r / rel_file).resolve()
            if not str(target).startswith(str(r.resolve())) or not target.is_file():
                return f"（找不到檔案：{rel_file}）"
            txt = target.read_text(encoding="utf-8", errors="ignore")
            return txt[:8000] + ("\n...(truncated)" if len(txt) > 8000 else "")
    return f"（找不到產品：{repo_id}）"


def _local_ips() -> list[tuple[str, str]]:
    out = []
    try:
        raw = subprocess.check_output(["ip", "-4", "-o", "addr", "show"], text=True, timeout=3)
        for line in raw.splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[1] != "lo":
                out.append((parts[1], parts[3].split("/")[0]))
    except Exception:
        pass
    return out


def serve(host: str = "127.0.0.1", port: int = 8765, repos: list[str] | None = None) -> None:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def _send(self, code: int, ctype: str, body: bytes):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if u.path in ("/", "/index.html"):
                self._send(200, "text/html; charset=utf-8", BOARD_HTML.read_bytes())
            elif u.path == "/api/status":
                data = status_io.collect_status(repos)
                self._send(200, "application/json; charset=utf-8", json.dumps(data, ensure_ascii=False).encode("utf-8"))
            elif u.path == "/api/file":
                q = urllib.parse.parse_qs(u.query)
                txt = _read_ref((q.get("repo") or [""])[0], (q.get("ref") or [""])[0], repos)
                self._send(200, "text/plain; charset=utf-8", txt.encode("utf-8"))
            else:
                self._send(404, "text/plain; charset=utf-8", b"Not Found")

    httpd = ThreadingHTTPServer((host, port), Handler)
    print(f"Harness Board running on http://{host}:{port}", flush=True)
    if host == "0.0.0.0":
        for iface, ip in _local_ips():
            print(f"  [{iface}] http://{ip}:{port}", flush=True)
    httpd.serve_forever()


def main():
    p = argparse.ArgumentParser(description="Harness Board local web server")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--lan", action="store_true", help="Bind 0.0.0.0 for LAN / Tailscale phone access")
    p.add_argument("repos", nargs="*", help="Optional product repo paths")
    args = p.parse_args()
    serve("0.0.0.0" if args.lan else "127.0.0.1", args.port, args.repos or None)


if __name__ == "__main__":
    main()
