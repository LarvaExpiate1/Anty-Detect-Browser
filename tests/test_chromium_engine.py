import os
import shutil
import threading
import time

import pytest

from app import chromium
from app.launcher import Launcher
from app.proxy import parse_proxy
from app.storage import Profile

LOCAL = os.environ.get("ANTY_CHROMIUM") or ("/opt/pw-browsers/chromium" if os.path.exists("/opt/pw-browsers/chromium")
                                            else shutil.which("google-chrome") or "")
needs_browser = pytest.mark.skipif(not LOCAL, reason="no Chromium-based browser on this machine")


def test_user_agent_and_hints():
    ua, meta = chromium.user_agent("macos", "msedge", "131.0.2903.70")
    assert "Macintosh" in ua and "Chrome/131.0.0.0" in ua and ua.endswith("Edg/131.0.0.0")
    assert meta["platform"] == "macOS" and {"brand": "Microsoft Edge", "version": "131"} in meta["brands"]
    ua, meta = chromium.user_agent("windows", "chrome", "")
    assert "Windows NT 10.0" in ua and meta["platform"] == "Windows"


def test_fingerprint_is_stable_and_follows_os(tmp_path, monkeypatch):
    p = Profile(name="x", os="windows")
    monkeypatch.setattr(Profile, "dir", property(lambda self: tmp_path / self.id))
    a = chromium.fingerprint(p)
    assert chromium.fingerprint(p) == a and tuple(a["gpu"]) in chromium.GPUS["windows"]
    p.os = "macos"
    assert tuple(chromium.fingerprint(p)["gpu"]) in chromium.GPUS["macos"]


def test_build_options(tmp_path, monkeypatch):
    monkeypatch.setattr(Profile, "dir", property(lambda self: tmp_path / self.id))
    p = Profile(name="x", os="windows", engine="chromium", locale="de-DE", geoip=False, block_webrtc=False,
                fp={"timezone": "manual", "timezone_value": "Europe/Berlin", "screen": "manual", "screen_value": "1366x768",
                    "cpu": "manual", "cpu_value": 6, "canvas": "real"})
    browser = {"kind": "chrome", "path": "/x/chrome", "version": "131.0.1.2"}
    kw, cfg, ov = chromium.build(p, browser, parse_proxy("socks5://u:p@1.2.3.4:1080"), 5555, False, "")
    assert kw["proxy"] == {"server": "http://127.0.0.1:5555"} and kw["timezone_id"] == "Europe/Berlin"
    assert kw["locale"] == "de-DE" and "--enable-automation" in kw["ignore_default_args"]
    assert any(a.startswith("--force-webrtc-ip-handling-policy") for a in kw["args"])
    assert cfg["screen"] == [1366, 768] and cfg["cores"] == 6 and cfg["noise"] is False
    assert cfg["languages"] == ["de-DE", "de", "en-US", "en"] and ov["acceptLanguage"] == "de-DE,de,en-US,en"
    kw, cfg, _ = chromium.build(Profile(name="y", block_webrtc=True, geoip=False), browser, None, 0, True, "")
    assert cfg["noRtc"] and "proxy" not in kw and kw["viewport"]


def test_api_engine_validation(api):
    r = api.create_profile({"name": "C", "engine": "chromium"})
    assert r["ok"] and r["profile"]["engine"] == "chromium"
    assert not api.update_profile(r["profile"]["id"], {"engine": "webkit"})["ok"]
    assert api.chromium_browsers()["ok"]


@needs_browser
def test_live_session(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTY_CHROMIUM", LOCAL)
    monkeypatch.setattr(Profile, "dir", property(lambda self: tmp_path / self.id))
    p = Profile(name="live", os="windows", engine="chromium", geoip=False, locale="fr-FR",
                start_url="data:text/html,<title>ok</title>")
    status, done = {}, threading.Event()
    lau = Launcher(lambda pid, s: status.__setitem__("s", s), lambda pid, tabs: done.set())
    assert lau.launch(p, [], headless=True, thumbnails=False)
    s = lau.session(p.id)
    s.ready.wait(60)
    assert status["s"] == "работает", status
    tabs = s.command("tabs")
    assert tabs and tabs[0]["title"] == "ok"
    lau.stop(p.id)
    assert done.wait(30)
    assert status["s"] == "остановлен", status
