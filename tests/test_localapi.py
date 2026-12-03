import json
import threading
import urllib.error
import urllib.request

import pytest

from app import localapi


class FakeBackend:
    def __init__(self):
        self._trusted = threading.local()
        self.calls = []

    def _api_status(self): return {"version": "t"}
    def list_scripts(self): return [{"name": "a.py"}]
    def _api_profiles(self): return [{"id": "p1", "folder": "F", "tags": ["x"]}, {"id": "p2", "folder": "", "tags": []}]
    def _api_profile(self, pid): return next((p for p in self._api_profiles() if p["id"] == pid), None)

    def __getattr__(self, name):
        def rec(*a, **k):
            self.calls.append((name, a, k))
            return {"ok": True}
        return rec


def test_route():
    b = FakeBackend()
    assert localapi.route(b, "GET", ["profiles"], {"folder": ["F"]}, {})[1]["profiles"][0]["id"] == "p1"
    assert len(localapi.route(b, "GET", ["profiles"], {"tag": ["x"]}, {})[1]["profiles"]) == 1
    localapi.route(b, "POST", ["profiles", "p1", "warmup"], {}, {})
    localapi.route(b, "POST", ["profiles", "p1", "start"], {}, {"headless": True, "urls": ["https://a"]})
    assert b.calls[0] == ("warmup_profiles", (["p1"],), {})
    assert b.calls[1][0] == "_api_start" and b.calls[1][2]["headless"] is True
    with pytest.raises(localapi.ApiError) as e:
        localapi.route(b, "GET", ["profiles", "nope"], {}, {})
    assert e.value.status == 404


def _get(port, path, headers=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/v1/{path}", headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def test_server_auth():
    srv = localapi.LocalApiServer(FakeBackend(), 0, "tok")
    srv.start()
    port = srv._httpd.server_address[1]
    try:
        assert _get(port, "status")[0] == 401
        assert _get(port, "status", {"Authorization": "Bearer bad"})[0] == 401
        code, data = _get(port, "status", {"Authorization": "Bearer tok"})
        assert code == 200 and data["version"] == "t"
        assert _get(port, "status?token=tok")[0] == 200
        assert _get(port, "status", {"Authorization": "Bearer tok", "Host": "evil.com"})[0] == 403
    finally:
        srv.stop()


def test_sync_routes():
    b = FakeBackend()
    localapi.route(b, "POST", ["sync"], {}, {"leader": "p1", "followers": ["p2"]})
    localapi.route(b, "POST", ["sync", "stop"], {}, {})
    assert b.calls[0] == ("sync_start", ("p1", ["p2"]), {}) and b.calls[1][0] == "sync_stop"
