"""Starts one Camoufox window per profile, each in its own thread."""
from __future__ import annotations

import threading
import traceback
from typing import Callable, Dict, Optional

from .proxy import ProxyInfo, Socks5Bridge, parse_proxy
from .storage import Profile

StatusCallback = Callable[[str, str], None]   # (profile_id, status text)


def build_options(profile: Profile, proxy: Optional[ProxyInfo], bridge_port: int = 0) -> Dict:
    opts: Dict = dict(
        persistent_context=True,
        user_data_dir=str(profile.browser_dir),
        headless=False,
        os=profile.os,
        fingerprint=profile.load_fingerprint(),   # same fingerprint on every launch
        i_know_what_im_doing=True,
        block_webrtc=profile.block_webrtc,
        block_images=profile.block_images,
        enable_cache=True,
        geoip=profile.geoip,
    )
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


class BrowserSession(threading.Thread):
    def __init__(self, profile: Profile, on_status: StatusCallback):
        super().__init__(daemon=True, name=f"profile-{profile.id}")
        self.profile = profile
        self.on_status = on_status
        self._stop = threading.Event()
        self.error: Optional[str] = None

    def stop(self) -> None:
        self._stop.set()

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
            opts = build_options(self.profile, proxy, port)
            with Camoufox(**opts) as ctx:
                closed = threading.Event()
                ctx.on("close", lambda *_: closed.set())
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                if self.profile.start_url:
                    try:
                        page.goto(self.profile.start_url, timeout=60000)
                    except Exception:  # noqa: BLE001  (keep the window open)
                        pass
                self.on_status(self.profile.id, "работает")
                while not closed.is_set() and not self._stop.is_set():
                    try:
                        ctx.wait_for_event("close", timeout=500)
                        break
                    except PWTimeout:
                        continue
        except Exception as exc:  # noqa: BLE001
            self.error = f"{type(exc).__name__}: {exc}".splitlines()[0][:300]
            traceback.print_exc()
        finally:
            if bridge:
                bridge.stop()
            self.on_status(self.profile.id, f"ошибка: {self.error}" if self.error else "остановлен")


class Launcher:
    def __init__(self, on_status: StatusCallback):
        self.on_status = on_status
        self.sessions: Dict[str, BrowserSession] = {}

    def is_running(self, pid: str) -> bool:
        s = self.sessions.get(pid)
        return bool(s and s.is_alive())

    def launch(self, profile: Profile) -> bool:
        if self.is_running(profile.id):
            return False
        s = BrowserSession(profile, self.on_status)
        self.sessions[profile.id] = s
        s.start()
        return True

    def stop(self, pid: str) -> None:
        if s := self.sessions.get(pid):
            s.stop()

    def stop_all(self) -> None:
        for s in self.sessions.values():
            s.stop()
