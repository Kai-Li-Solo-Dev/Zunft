import json
import threading
import urllib.error
import urllib.request
from datetime import date

import pytest

from subtracker.server import App, dispatch, make_server
from subtracker.store import JsonStore

NEW = {"name": "Netflix", "amount": "15.49", "cycle": "monthly", "next_due": "2026-01-31"}


@pytest.fixture
def app(tmp_path):
    return App(JsonStore(tmp_path / "d.json"), today=lambda: date(2026, 3, 1))


def call(app, method, path, body=None):
    raw = json.dumps(body).encode() if body is not None else b""
    return dispatch(app, method, path, raw)


def test_crud_flow(app):
    status, created = call(app, "POST", "/api/subscriptions", NEW)
    assert status == 201 and created["monthly_cost"] == "15.49"
    sid = created["id"]
    assert call(app, "GET", f"/api/subscriptions/{sid}")[1]["name"] == "Netflix"
    status, upd = call(app, "PATCH", f"/api/subscriptions/{sid}", {"amount": 20})
    assert status == 200 and upd["amount"] == "20.00"
    assert call(app, "GET", "/api/subscriptions")[1][0]["id"] == sid
    assert call(app, "DELETE", f"/api/subscriptions/{sid}") == (204, None)
    assert call(app, "GET", f"/api/subscriptions/{sid}")[0] == 404


def test_validation_errors(app):
    status, body = call(app, "POST", "/api/subscriptions", {**NEW, "amount": "x"})
    assert status == 400 and "amount" in body["errors"]
    assert call(app, "POST", "/api/subscriptions", [1])[0] == 400
    assert dispatch(app, "POST", "/api/subscriptions", b"{bad")[0] == 400


def test_roll_uses_today_or_given_date(app):
    sid = call(app, "POST", "/api/subscriptions", NEW)[1]["id"]
    assert call(app, "POST", f"/api/subscriptions/{sid}/roll")[1]["next_due"] == "2026-03-31"
    assert call(app, "POST", f"/api/subscriptions/{sid}/roll", {"date": "2026-04-01"})[1]["next_due"] == "2026-04-30"
    assert call(app, "POST", f"/api/subscriptions/{sid}/roll", {"date": "nope"})[0] == 400
    assert call(app, "POST", "/api/subscriptions/missing/roll")[0] == 404


def test_upcoming_and_summary(app):
    call(app, "POST", "/api/subscriptions", {**NEW, "next_due": "2026-03-05"})
    call(app, "POST", "/api/subscriptions", {**NEW, "name": "Gym", "next_due": "2026-05-01", "category": "health"})
    status, up = call(app, "GET", "/api/upcoming?days=10")
    assert status == 200 and [u["name"] for u in up] == ["Netflix"] and up[0]["days_until"] == 4
    assert call(app, "GET", "/api/upcoming?days=-1")[0] == 400
    assert call(app, "GET", "/api/upcoming?days=abc")[0] == 400
    status, s = call(app, "GET", "/api/summary")
    assert s == {
        "active_count": 2,
        "monthly_total": "30.98",
        "yearly_total": "371.76",
        "monthly_by_category": {"general": "15.49", "health": "15.49"},
    }


def test_routing_errors(app):
    assert call(app, "GET", "/nope")[0] == 404
    assert call(app, "PUT", "/api/subscriptions")[0] == 405


def test_refuses_non_loopback(tmp_path):
    with pytest.raises(ValueError):
        make_server(JsonStore(tmp_path / "d.json"), 0, host="0.0.0.0")


def test_real_http_roundtrip(tmp_path):
    server = make_server(JsonStore(tmp_path / "d.json"), port=0)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        html = urllib.request.urlopen(base + "/").read().decode()
        assert "<title>Subscriptions</title>" in html
        req = urllib.request.Request(
            base + "/api/subscriptions", data=json.dumps(NEW).encode(),
            headers={"Content-Type": "application/json"}, method="POST",
        )
        assert json.load(urllib.request.urlopen(req))["name"] == "Netflix"
        bad = urllib.request.Request(base + "/api/subscriptions", data=b'{"name": ""}', method="POST")
        with pytest.raises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(bad)
        assert exc.value.code == 400
    finally:
        server.shutdown()
        server.server_close()
