"""Starts one Camoufox window per profile, each in its own thread."""
from __future__ import annotations

import json
import threading
import traceback
from typing import Callable, Dict, List, Optional

from .proxy import ProxyInfo, Socks5Bridge, parse_proxy
from .storage import Profile

StatusCallback = Callable[[str, str], None]        # (profile_id, status text)
ExitCallback = Callable[[str, List[str]], None]     # (profile_id, open tab urls)

ECONOMY_PREFS = {
    "dom.ipc.processCount": 2,
    "dom.ipc.processCount.webIsolated": 1,
    "browser.sessionhistory.max_entries": 15,
    "browser.sessionhistory.max_total_viewers": 0,
    "browser.cache.memory.capacity": 32768,
    "media.memory_cache_max_size": 16384,
    "browser.tabs.unloadOnLowMemory": True,
}
_IGNORED_URLS = ("about:", "chrome:", "moz-extension:", "")


def build_options(profile: Profile, proxy: Optional[ProxyInfo], bridge_port: int = 0,
                  addons: Optional[List[str]] = None) -> Dict:
    opts: Dict = dict(
        persistent_context=True,
        user_data_dir=str(profile.browser_dir),
        headless=False,
        os=profile.os,
        fingerprint=profile.load_fingerprint(),   # same fingerprint on every launch
        i_know_what_im_doing=True,
        block_webrtc=profile.block_webrtc,
        block_images=profile.block_images,
        enable_cache=not profile.economy,
        geoip=profile.geoip,
    )
    if profile.economy:
        opts["firefox_user_prefs"] = dict(ECONOMY_PREFS)
    if addons:
        opts["addons"] = addons
    if profile.locale.strip():
        opts["locale"] = [l.strip() for l in profile.locale.split(",") if l.strip()]
    if proxy:
        if bridge_port:
            opts["proxy"] = {"server": f"http://127.0.0.1:{bridge_port}"}
        else:
            p = {"server": f"{proxy.scheme}://{proxy.host}:{proxy.port}"}
            if proxy.username:
                p.update(username=proxy.username, password=proxy.password)
            opts["proxy"] = p
    return opts


def startup_urls(profile: Profile) -> List[str]:
    if profile.restore_tabs and profile.saved_tabs:
        return list(profile.saved_tabs)
    return [profile.start_url] if profile.start_url else []


class BrowserSession(threading.Thread):
    def __init__(self, profile: Profile, on_status: StatusCallback, on_exit: ExitCallback,
                 addons: Optional[List[str]] = None):
        super().__init__(daemon=True, name=f"profile-{profile.id}")
        self.profile = profile
        self.on_status = on_status
        self.on_exit = on_exit
        self.addons = addons or []
        self._stop = threading.Event()
        self.error: Optional[str] = None
        self.tabs: List[str] = []

    def stop(self) -> None:
        self._stop.set()

    def _apply_cookies(self, ctx) -> None:
        f = self.profile.cookies_import_path
        if not f.exists():
            return
        try:
            cookies = json.loads(f.read_text(encoding="utf-8"))
            f.unlink()
            for i in range(0, len(cookies), 200):
                try:
                    ctx.add_cookies(cookies[i:i + 200])
                except Exception:  # noqa: BLE001  one bad cookie must not drop the rest
                    for c in cookies[i:i + 200]:
                        try:
                            ctx.add_cookies([c])
                        except Exception:  # noqa: BLE001
                            pass
            self.on_status(self.profile.id, f"работает · cookies добавлены: {len(cookies)}")
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def run(self) -> None:
        from camoufox.sync_api import Camoufox
        from playwright.sync_api import TimeoutError as PWTimeout

        bridge = None
        try:
            self.on_status(self.profile.id, "запуск…")
            proxy = parse_proxy(self.profile.proxy)
            port = 0
            if proxy and proxy.scheme == "socks5" and proxy.has_auth:
                bridge = Socks5Bridge(proxy)
                port = bridge.start()
            opts = build_options(self.profile, proxy, port, self.addons)
            with Camoufox(**opts) as ctx:
                closed = threading.Event()
                ctx.on("close", lambda *_: closed.set())
                self._apply_cookies(ctx)
                urls = startup_urls(self.profile)
                first = ctx.pages[0] if ctx.pages else ctx.new_page()
                for i, url in enumerate(urls):
                    page = first if i == 0 else ctx.new_page()
                    try:
                        page.goto(url, timeout=45000, wait_until="commit")
                    except Exception:  # noqa: BLE001  (keep the window open)
                        pass
                self.on_status(self.profile.id, "работает")
                tick = 0
                while not closed.is_set() and not self._stop.is_set():
                    try:
                        ctx.wait_for_event("close", timeout=700)
                        break
                    except PWTimeout:
                        pass
                    tick += 1
                    urls_now = [p.url for p in ctx.pages if not p.url.startswith(_IGNORED_URLS)]
                    if urls_now:
                        self.tabs = urls_now
                    if tick % 3 == 0:
                        self._apply_cookies(ctx)
        except Exception as exc:  # noqa: BLE001
            self.error = f"{type(exc).__name__}: {exc}".splitlines()[0][:300]
            traceback.print_exc()
        finally:
            if bridge:
                bridge.stop()
            try:
                self.on_exit(self.profile.id, self.tabs)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            self.on_status(self.profile.id, f"ошибка: {self.error}" if self.error else "остановлен")


class Launcher:
    def __init__(self, on_status: StatusCallback, on_exit: ExitCallback):
        self.on_status = on_status
        self.on_exit = on_exit
        self.sessions: Dict[str, BrowserSession] = {}

    def is_running(self, pid: str) -> bool:
        s = self.sessions.get(pid)
        return bool(s and s.is_alive())

    def launch(self, profile: Profile, addons: Optional[List[str]] = None) -> bool:
        if self.is_running(profile.id):
            return False
        s = BrowserSession(profile, self.on_status, self.on_exit, addons)
        self.sessions[profile.id] = s
        s.start()
        return True

    def stop(self, pid: str) -> None:
        if s := self.sessions.get(pid):
            s.stop()

    def stop_all(self) -> None:
        for s in self.sessions.values():
            s.stop()

    def running_ids(self) -> List[str]:
        return [pid for pid in list(self.sessions) if self.is_running(pid)]
