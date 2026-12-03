"""Local REST API for automation: http://127.0.0.1:<port>/api/v1/...

Only listens on 127.0.0.1 and needs the token from Settings (header `Authorization: Bearer <token>`
or `?token=`). Every endpoint returns JSON: {"ok": true, ...} or {"ok": false, "error": "..."}.

    GET  /api/v1/status                         app version, browser readiness, running profiles
    GET  /api/v1/profiles[?folder=&tag=]        list profiles
    POST /api/v1/profiles                       create: {"name", "proxy", "os", "folder", "tags", ...}
    GET  /api/v1/profiles/<id>                  one profile
    POST /api/v1/profiles/<id>/start            {"headless": false, "script": "x.py", "urls": [...], "wait": true}
    POST /api/v1/profiles/<id>/stop
    POST /api/v1/profiles/<id>/open             {"urls": [...]}   open tabs in a running profile
    GET  /api/v1/profiles/<id>/tabs             open tabs (url, title)
    GET  /api/v1/profiles/<id>/cookies          cookies of a running profile (or from disk if stopped)
    POST /api/v1/profiles/<id>/cookies          import cookies: JSON array or Netscape text
    POST /api/v1/profiles/<id>/script           {"name": "x.py", "wait": true}  run a script from the scripts folder
    POST /api/v1/profiles/<id>/warmup           cookie warm-up (launches the profile if needed)
    GET  /api/v1/scripts                        list scripts
    GET  /api/v1/scenarios                      list scenarios
    POST /api/v1/profiles/<id>/scenario         {"id": scenario_id, "wait": true}  run a scenario
    POST /api/v1/profiles/<id>/fpcheck          start the fingerprint self-check
    GET  /api/v1/profiles/<id>/fpcheck          its report: {busy, score, rows: [{name, value, level, note}]}
    GET  /api/v1/sync                           synchronizer state
    POST /api/v1/sync                           {"leader": id, "followers": [ids]}  start (profiles must be running)
    POST /api/v1/sync/align                     open the leader's tabs in the followers
    POST /api/v1/sync/stop
"""
from __future__ import annotations

import hmac
import json
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlsplit

PREFIX = "/api/v1"


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class LocalApiServer:
    def __init__(self, backend: Any, port: int, token: str):
        self.backend, self.port, self.token = backend, port, token
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self.error = ""

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def start(self) -> None:
        server = self

        class Handler(_Handler):
            srv = server

        try:
            self._httpd = ThreadingHTTPServer(("127.0.0.1", self.port), Handler)
        except OSError as exc:
            self.error = f"Порт {self.port} занят или недоступен: {exc}"
            raise RuntimeError(self.error) from None
        self._httpd.daemon_threads = True
        self.error = ""
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True, name="local-api")
        self._thread.start()

    def stop(self) -> None:
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None


class _Handler(BaseHTTPRequestHandler):
    srv: LocalApiServer
    server_version = "AntyDetectBrowser"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:  # keep app.log clean
        pass

    # ---------------------------------------------------------------- plumbing
    def _send(self, status: int, data: Dict[str, Any]) -> None:
        body = json.dumps(data, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _auth(self, query: Dict[str, Any]) -> None:
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        if host not in ("127.0.0.1", "localhost", "::1"):  # blocks DNS-rebinding from web pages
            raise ApiError(403, "Недопустимый Host")
        token = self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        token = token or (query.get("token") or [""])[0]
        if not token or not hmac.compare_digest(token, self.srv.token):
            raise ApiError(401, "Нужен токен API (настройки приложения)")

    def _body(self) -> Any:
        n = int(self.headers.get("Content-Length") or 0)
        if n > 20 * 1024 * 1024:
            raise ApiError(413, "Слишком большой запрос")
        raw = self.rfile.read(n) if n else b""
        if not raw:
            return {}
        text = raw.decode("utf-8")
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text  # e.g. Netscape cookies.txt

    def _handle(self, method: str) -> None:
        try:
            u = urlsplit(self.path)
            query = parse_qs(u.query)
            self._auth(query)
            self.srv.backend._trusted.ok = True
            if not u.path.startswith(PREFIX):
                raise ApiError(404, "Не найдено")
            parts = [p for p in u.path[len(PREFIX):].split("/") if p]
            body = self._body() if method == "POST" else {}
            status, data = route(self.srv.backend, method, parts, query, body)
            self._send(status, data)
        except ApiError as exc:
            self._send(exc.status, {"ok": False, "error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self._send(500, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    def do_GET(self) -> None:  # noqa: N802
        self._handle("GET")

    def do_POST(self) -> None:  # noqa: N802
        self._handle("POST")


def _result(res: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    return (200 if res.get("ok", True) else 400), res


def route(b: Any, method: str, parts: list, query: Dict[str, Any], body: Any) -> Tuple[int, Dict[str, Any]]:
    """`b` is app.api.Api; only its internal helpers are used."""
    q = {k: v[0] for k, v in query.items()}
    body = body if isinstance(body, (dict, str, list)) else {}
    opts = body if isinstance(body, dict) else {}
    if parts == ["status"] and method == "GET":
        return 200, {"ok": True, **b._api_status()}
    if parts == ["scripts"] and method == "GET":
        return 200, {"ok": True, "scripts": b.list_scripts()}
    if parts == ["scenarios"] and method == "GET":
        return 200, {"ok": True, "scenarios": [{"id": s["id"], "name": s["name"], "steps": len(s["steps"])}
                                                for s in b.list_scenarios()]}
    if parts[:1] == ["sync"]:
        if parts == ["sync"] and method == "GET":
            return 200, {"ok": True, **b._sync_state()}
        if parts == ["sync"] and method == "POST":
            return _result(b.sync_start(str(opts.get("leader") or ""), list(opts.get("followers") or [])))
        if parts == ["sync", "align"] and method == "POST":
            return _result(b.sync_align())
        if parts == ["sync", "stop"] and method == "POST":
            return _result(b.sync_stop())
    if parts == ["profiles"]:
        if method == "GET":
            items = b._api_profiles()
            if q.get("folder") is not None:
                items = [p for p in items if p["folder"] == q["folder"]]
            if q.get("tag"):
                items = [p for p in items if q["tag"] in p["tags"]]
            return 200, {"ok": True, "profiles": items}
        if method == "POST":
            res = b.create_profile(opts)
            if res.get("ok"):
                res["profile"] = b._api_profile(res["profile"]["id"])
            return _result(res)
    if len(parts) >= 2 and parts[0] == "profiles":
        pid, action = parts[1], (parts[2] if len(parts) > 2 else "")
        if b._api_profile(pid) is None:
            raise ApiError(404, "Профиль не найден")
        if not action and method == "GET":
            return 200, {"ok": True, "profile": b._api_profile(pid)}
        if action == "start" and method == "POST":
            return _result(b._api_start(pid, headless=bool(opts.get("headless")), script=opts.get("script") or "",
                                        urls=opts.get("urls") or [], wait=opts.get("wait", True)))
        if action == "stop" and method == "POST":
            return _result(b.stop([pid]))
        if action == "open" and method == "POST":
            return _result(b._api_command(pid, "open", urls=opts.get("urls") or []))
        if action == "tabs" and method == "GET":
            return _result(b._api_command(pid, "tabs"))
        if action == "cookies" and method == "GET":
            return _result(b._api_cookies(pid))
        if action == "cookies" and method == "POST":
            text = body if isinstance(body, str) else json.dumps(body)
            return _result(b.import_cookies([pid], text))
        if action == "scenario" and method == "POST":
            from . import scenarios as _sc

            scn = _sc.get(str(opts.get("id") or ""))
            if not scn:
                raise ApiError(404, "Сценарий не найден")
            if opts.get("wait", True) and b._launcher.is_running(pid):
                return _result(b._api_command(pid, "scenario", timeout=None, scenario=scn))
            return _result(b.run_scenario([pid], scn["id"]))
        if action == "warmup" and method == "POST":
            return _result(b.warmup_profiles([pid]))
        if action == "fpcheck" and method == "POST":
            return _result(b.fp_check(pid))
        if action == "fpcheck" and method == "GET":
            return 200, {"ok": True, "report": b.fp_report(pid)}
        if action == "script" and method == "POST":
            if opts.get("wait", True):
                return _result(b._api_command(pid, "script", timeout=None, name=opts.get("name", "")))
            return _result(b.run_script([pid], opts.get("name", "")))
    raise ApiError(404, "Неизвестный метод API")
