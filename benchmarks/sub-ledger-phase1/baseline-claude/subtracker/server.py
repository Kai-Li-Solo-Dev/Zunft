"""Tiny local web UI + JSON API on top of http.server (stdlib only).

Routes (all JSON unless noted):
  GET    /                              HTML page
  GET    /api/subscriptions             list (each item includes monthly_cost)
  POST   /api/subscriptions             create
  GET    /api/subscriptions/<id>        fetch one
  PATCH  /api/subscriptions/<id>        partial update
  DELETE /api/subscriptions/<id>        delete
  POST   /api/subscriptions/<id>/roll   roll next_due forward; body {"date": "YYYY-MM-DD"} optional
  GET    /api/upcoming?days=N           renewals within N days (default 30)
  GET    /api/summary                   totals

To add a route: write a ``def handler(app, match, query, body)`` returning
``(status, payload)`` and append it to ``ROUTES``.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import date
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlsplit

from . import logic
from .models import Subscription, ValidationError, parse_date
from .store import JsonStore, NotFoundError

MAX_BODY = 64 * 1024
STATIC_DIR = Path(__file__).with_name("static")


class HttpError(Exception):
    def __init__(self, status: int, message: str, errors: dict | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.errors = errors


class App:
    """Holds dependencies so handlers stay pure and testable."""

    def __init__(self, store: JsonStore, today: Callable[[], date] = date.today):
        self.store = store
        self.today = today


def _sub_json(sub: Subscription) -> dict[str, Any]:
    data = sub.to_dict()
    data["monthly_cost"] = f"{logic.monthly_cost(sub):.2f}"
    return data


# ---- handlers --------------------------------------------------------------

def list_subs(app, match, query, body):
    return 200, [_sub_json(s) for s in app.store.list()]


def create_sub(app, match, query, body):
    return 201, _sub_json(app.store.add(_require_object(body)))


def get_sub(app, match, query, body):
    return 200, _sub_json(app.store.get(match["id"]))


def update_sub(app, match, query, body):
    return 200, _sub_json(app.store.update(match["id"], _require_object(body)))


def delete_sub(app, match, query, body):
    app.store.delete(match["id"])
    return 204, None


def roll_sub(app, match, query, body):
    body = body or {}
    target = app.today()
    if not isinstance(body, dict):
        raise HttpError(400, "expected a JSON object")
    if body.get("date") is not None:
        try:
            target = parse_date(body["date"])
        except ValueError as exc:
            raise HttpError(400, "invalid input", {"date": str(exc)})
    sub = app.store.get(match["id"])
    return 200, _sub_json(app.store.replace(logic.roll_due_date(sub, target)))


def upcoming(app, match, query, body):
    raw = query.get("days", ["30"])[0]
    if not re.fullmatch(r"\d{1,4}", raw):
        raise HttpError(400, "invalid input", {"days": "must be an integer 0-9999"})
    renewals = logic.upcoming_renewals(app.store.list(), int(raw), app.today())
    return 200, [
        {**_sub_json(r.subscription), "due": r.due.isoformat(), "days_until": r.days_until}
        for r in renewals
    ]


def get_summary(app, match, query, body):
    return 200, logic.summary(app.store.list()).to_dict()


def index(app, match, query, body):
    return 200, (STATIC_DIR / "index.html").read_bytes()


_ID = r"(?P<id>[A-Za-z0-9_\-]+)"
ROUTES: list[tuple[str, re.Pattern, Callable]] = [
    ("GET", re.compile(r"/"), index),
    ("GET", re.compile(r"/api/subscriptions"), list_subs),
    ("POST", re.compile(r"/api/subscriptions"), create_sub),
    ("GET", re.compile(rf"/api/subscriptions/{_ID}"), get_sub),
    ("PATCH", re.compile(rf"/api/subscriptions/{_ID}"), update_sub),
    ("DELETE", re.compile(rf"/api/subscriptions/{_ID}"), delete_sub),
    ("POST", re.compile(rf"/api/subscriptions/{_ID}/roll"), roll_sub),
    ("GET", re.compile(r"/api/upcoming"), upcoming),
    ("GET", re.compile(r"/api/summary"), get_summary),
]


def _require_object(body: Any) -> dict:
    if not isinstance(body, dict):
        raise HttpError(400, "expected a JSON object")
    return body


def dispatch(app: App, method: str, path: str, raw_body: bytes) -> tuple[int, Any]:
    """Route a request. Returns (status, payload); payload is bytes for HTML."""
    url = urlsplit(path)
    query = parse_qs(url.query)
    path_matched = False
    for route_method, pattern, handler in ROUTES:
        match = pattern.fullmatch(url.path)
        if not match:
            continue
        path_matched = True
        if route_method != method:
            continue
        try:
            body = json.loads(raw_body) if raw_body else None
        except ValueError:
            return 400, {"error": "body is not valid JSON"}
        try:
            return handler(app, match, query, body)
        except ValidationError as exc:
            return 400, {"error": "invalid input", "errors": exc.errors}
        except NotFoundError:
            return 404, {"error": "subscription not found"}
        except HttpError as exc:
            payload = {"error": exc.message}
            if exc.errors:
                payload["errors"] = exc.errors
            return exc.status, payload
    if path_matched:
        return 405, {"error": "method not allowed"}
    return 404, {"error": "not found"}


def make_handler(app: App) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "subtracker/1"

        def _handle(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                status, payload = 413, {"error": "request body too large"}
            else:
                raw = self.rfile.read(length) if length else b""
                status, payload = dispatch(app, self.command, self.path, raw)
            self._send(status, payload)

        def _send(self, status: int, payload: Any) -> None:
            if isinstance(payload, bytes):
                data, ctype = payload, "text/html; charset=utf-8"
            elif payload is None:
                data, ctype = b"", "application/json"
            else:
                data, ctype = json.dumps(payload).encode(), "application/json"
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            if data:
                self.wfile.write(data)

        do_GET = do_POST = do_PATCH = do_DELETE = _handle

        def log_message(self, fmt, *args):  # quieter default logging
            pass

    return Handler


def make_server(store: JsonStore, port: int = 8000, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("refusing to bind to a non-loopback address")
    return ThreadingHTTPServer((host, port), make_handler(App(store)))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Subscription tracker web UI")
    parser.add_argument("--data", default="subscriptions.json", help="JSON data file")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    server = make_server(JsonStore(args.data), args.port)
    print(f"Serving on http://127.0.0.1:{server.server_address[1]}/  (data: {args.data})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
