import json
import threading
from datetime import datetime
from pathlib import Path

import pytest

from app import scheduler, windows


def test_scheduler_normalize_and_due():
    t = scheduler.normalize({"time": "9:05", "days": [0, 2, "x", 9], "action": "warmup"})
    assert t["time"] == "09:05" and t["days"] == [0, 2] and t["name"] == "Прогрев" and t["enabled"]
    monday = datetime(2026, 11, 30, 9, 5)
    assert monday.weekday() == 0 and scheduler.is_due(t, monday)
    assert not scheduler.is_due(t, monday.replace(minute=6))
    assert not scheduler.is_due(t, datetime(2026, 12, 1, 9, 5))  # Tuesday
    t["last_run"] = "2026-11-30T09:05:12"
    assert not scheduler.is_due(t, monday)  # already ran this minute
    t["last_run"], t["enabled"] = "", False
    assert not scheduler.is_due(t, monday)


@pytest.mark.parametrize("task", [
    {"time": "25:00"}, {"time": "nope"}, {"time": "10:00", "days": []},
    {"time": "10:00", "action": "script"}, {"time": "10:00", "target": "folder"},
    {"time": "10:00", "target": "profiles"},
])
def test_scheduler_rejects(task):
    with pytest.raises(ValueError):
        scheduler.normalize(task)


def test_window_layouts():
    rects = windows.grid(4, 1920, 1040)
    assert len(rects) == 4 and len({r[:2] for r in rects}) == 4
    assert all(x + w <= 1920 and y + h <= 1040 for x, y, w, h in rects)
    assert windows.grid(0, 100, 100) == []
    assert len(windows.grid(7, 1920, 1080)) == 7
    c = windows.cascade(30, 1920, 1080)
    assert all(x + w <= 1920 and y + h <= 1080 for x, y, w, h in c)


def test_warmup_visits_and_survives_errors():
    from app import warmup

    class Page:
        def __init__(self, ctx):
            self.ctx, self.mouse = ctx, self

        def goto(self, url, **kw):
            if "bad" in url:
                raise TimeoutError("slow site")
            self.ctx.visited.append(url)

        def move(self, *a, **k): pass
        def wheel(self, *a, **k): pass
        def wait_for_timeout(self, ms): pass
        def close(self): self.ctx.pages.remove(self)

    class Ctx:
        def __init__(self):
            self.visited, self.pages = [], []

        def new_page(self):
            p = Page(self)
            self.pages.append(p)
            return p

    ctx, logs = Ctx(), []
    n = warmup.run_warmup(ctx, ["https://a.com", "https://bad.com", "ftp://skip"], logs.append,
                          threading.Event(), per_site=0, count=5)
    assert n == 1 and ctx.visited == ["https://a.com"] and any("пропущен" in x for x in logs)


def test_search_engine_patch(tmp_path, monkeypatch):
    pkgman = pytest.importorskip("camoufox.pkgman")
    from app import setup

    dist = tmp_path / "camoufox" / "distribution"
    dist.mkdir(parents=True)
    pol = {"policies": {"SearchEngines": {"Add": [{"Name": "None", "URLTemplate": "http://127.0.0.1/?q={searchTerms}"}],
                                          "Default": "None", "Remove": ["Google", "Bing"]}}}
    (dist / "policies.json").write_text(json.dumps(pol), encoding="utf-8")
    monkeypatch.setattr(pkgman, "camoufox_path", lambda download_if_missing=False: tmp_path)
    assert setup.apply_search_engine("Google") is True
    se = json.loads((dist / "policies.json").read_text(encoding="utf-8"))["policies"]["SearchEngines"]
    assert se["Default"] == "Google" and "127.0.0.1" not in json.dumps(se) and se["Remove"] == []
    assert setup.apply_search_engine("Google") is False  # idempotent


def test_build_options(store):
    from app import launcher
    from app.proxy import parse_proxy
    from app.storage import Profile

    p = store.create(Profile(name="L", os="linux", economy=True, locale="de-DE, en-US",
                             fp={"webgl": "off"}))
    opts = launcher.build_options(p, parse_proxy("http://u:p@h:3128"), exit_ip="1.2.3.4")
    assert opts["geoip"] == "1.2.3.4" and opts["os"] == "linux" and opts["block_webgl"]
    assert opts["proxy"]["server"] == "http://h:3128" and opts["locale"] == ["de-DE", "en-US"]
    assert opts["firefox_user_prefs"]["dom.ipc.processCount"] == 2
    bridged = launcher.build_options(p, parse_proxy("socks5://u:p@h:1080"), bridge_port=5555)
    assert bridged["proxy"] == {"server": "http://127.0.0.1:5555"} and bridged["geoip"] is True


def test_api_exposes_only_methods():
    """pywebview walks every public attribute of js_api; a non-callable one froze the app at start."""
    from app.api import Api

    public = [n for n in dir(Api) if not n.startswith("_")]
    assert public and all(callable(getattr(Api, n)) for n in public)
    for n in ("get_state", "bulk_create", "save_task", "warmup_profiles", "arrange_windows", "sync_start", "sync_stop"):
        assert n in public


def test_dead_proxy_is_replaced(store, monkeypatch):
    from app import launcher
    from app.proxy import parse_proxy
    from app.storage import Profile

    def fake_check(proxy, timeout=12):
        if proxy.host == "dead":
            raise ConnectionError("timeout")
        return "9.9.9.9", "DE", "Europe/Berlin"

    monkeypatch.setattr(launcher, "check_proxy", fake_check)
    p = store.create(Profile(name="R", proxy="http://dead:1"))
    offers = iter(["http://dead:2", "http://good:3"])
    statuses, ips = [], []
    s = launcher.BrowserSession(p, lambda pid, t: statuses.append(t), lambda *a: None,
                                on_ip=lambda pid, ip, cc: ips.append((ip, cc)),
                                replace_proxy=lambda pid, url: next(offers, ""))
    ip, proxy = s._check_proxy(parse_proxy(p.proxy))
    assert ip == "9.9.9.9" and proxy.host == "good" and p.proxy == "http://good:3" and ips == [("9.9.9.9", "DE")]
    s2 = launcher.BrowserSession(p, lambda *a: None, lambda *a: None, replace_proxy=lambda pid, url: "")
    with pytest.raises(ConnectionError):
        s2._check_proxy(parse_proxy("http://dead:1"))
