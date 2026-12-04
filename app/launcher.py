"""Starts one Camoufox window per profile, each in its own thread."""
from __future__ import annotations

import json
import queue
import threading
import traceback
from concurrent.futures import Future
from dataclasses import asdict
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import fpconfig, totp
from .proxy import ProxyInfo, Socks5Bridge, check_proxy, exit_ip as lookup_exit_ip, parse_proxy
from .storage import SECRET_FIELDS, Profile

StatusCallback = Callable[[str, str], None]        # (profile_id, status text)
ExitCallback = Callable[[str, List[str]], None]     # (profile_id, open tab urls)
IpCallback = Callable[[str, str, str], None]        # (profile_id, exit ip, country)
ReplaceProxyCallback = Callable[[str, str], str]    # (profile_id, dead proxy url) -> new url or ""

ECONOMY_PREFS = {
    "dom.ipc.processCount": 2,
    "dom.ipc.processCount.webIsolated": 1,
    "browser.sessionhistory.max_entries": 15,
    "browser.sessionhistory.max_total_viewers": 0,
    "browser.cache.memory.capacity": 32768,
    "media.memory_cache_max_size": 16384,
    "browser.tabs.unloadOnLowMemory": True,
}
_IGNORED_URLS = ("about:", "chrome:", "chrome-extension:", "moz-extension:", "edge:", "devtools:", "data:")


def _real_url(url: str) -> bool:
    """A site the user opened (not a blank, settings or extension page)."""
    return bool(url) and not url.startswith(_IGNORED_URLS)


def build_options(profile: Profile, proxy: Optional[ProxyInfo], bridge_port: int = 0,
                  addons: Optional[List[str]] = None, headless: bool = False,
                  exit_ip: str = "") -> Dict:
    opts: Dict = dict(
        persistent_context=True,
        user_data_dir=str(profile.browser_dir),
        headless=headless,
        os=profile.os,
        fingerprint=profile.load_fingerprint(),   # same fingerprint on every launch
        i_know_what_im_doing=True,
        block_webrtc=profile.block_webrtc,
        block_images=profile.block_images,
        enable_cache=not profile.economy,
        # the exit IP is already known from the pre-launch check: saves Camoufox a second lookup
        geoip=(exit_ip or True) if profile.geoip else False,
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
    fpconfig.apply(opts, profile.fp, exit_ip, profile.geoip)
    return opts


def startup_urls(profile: Profile, default: str = "") -> List[str]:
    """Saved tabs, else the profile's start page, else the app-wide start page ("" = a blank tab)."""
    if profile.restore_tabs and profile.saved_tabs:
        return list(profile.saved_tabs)
    if profile.start_url.strip():
        return [profile.start_url.strip()]
    default = default.strip()
    return [default] if _real_url(default) else []


class BrowserSession(threading.Thread):
    def __init__(self, profile: Profile, on_status: StatusCallback, on_exit: ExitCallback,
                 addons: Optional[List[str]] = None, *, check_proxy_first: bool = True,
                 on_ip: Optional[IpCallback] = None, headless: bool = False,
                 script: str = "", extra_urls: Optional[List[str]] = None,
                 warmup: Optional[Dict[str, Any]] = None,
                 replace_proxy: Optional[ReplaceProxyCallback] = None,
                 scenario: Optional[Dict[str, Any]] = None,
                 set_status: Optional[Callable[[str, str], None]] = None):
        super().__init__(daemon=True, name=f"profile-{profile.id}")
        self.profile = profile
        self.on_status = on_status
        self.on_exit = on_exit
        self.on_ip = on_ip
        self.addons = addons or []
        self.check_proxy_first = check_proxy_first
        self.headless = headless
        self.script = script
        self.extra_urls = list(extra_urls or [])
        self.warmup = warmup
        self.replace_proxy = replace_proxy
        self.scenario = scenario
        self.set_status = set_status
        self._halt = threading.Event()
        self._commands: "queue.Queue[Tuple[str, Dict[str, Any], Future]]" = queue.Queue()
        self.ready = threading.Event()        # set once the browser window is up
        self.error: Optional[str] = None
        self.tabs: List[str] = []
        self.traffic = 0                      # bytes received this session (by Content-Length, approximate)
        self.sync_leader = None               # sync.Leader while this profile leads a synchronization
        self.sync_follower = None             # sync.Follower while it repeats the leader's actions
        self.thumbnails = True                # save a small screenshot of the window now and then
        self.chromium_path = ""               # Chrome/Edge to use for Chromium profiles ("" = auto)
        self.default_url = ""                 # start page when the profile has none ("" = blank tab)
        self.driver_pid = 0                   # Playwright driver process: the browser window belongs to its tree
        self.pre_launch = None                # callable(pid) -> error text or "": e.g. "open on another PC"

    def stop(self) -> None:
        self._halt.set()

    # ---- commands from other threads (UI, local API): run in this thread, Playwright is not thread-safe
    def command(self, cmd: str, /, timeout: Optional[float] = 60, **kwargs: Any) -> Any:
        if not self.is_alive():
            raise RuntimeError("Профиль не запущен")
        fut: Future = Future()
        self._commands.put((cmd, kwargs, fut))
        return fut.result(timeout=timeout)

    def post(self, cmd: str, /, **kwargs: Any) -> None:
        """Fire-and-forget command (synchronizer events): never blocks the caller."""
        if self.is_alive():
            self._commands.put((cmd, kwargs, Future()))

    def _do(self, ctx, name: str, kw: Dict[str, Any]) -> Any:
        if name == "apply_cookies":   # cookies queued for this profile: put them into the open window now
            self._apply_cookies(ctx)
            return None
        if name == "sync_apply":
            if self.sync_follower is not None:
                self.sync_follower.apply(ctx, kw["ev"])
            return None
        if name == "open":
            for url in kw.get("urls") or []:
                page = ctx.new_page()
                try:
                    page.goto(url, timeout=45000, wait_until="commit")
                except Exception:  # noqa: BLE001
                    pass
            return {"tabs": len(ctx.pages)}
        if name == "tabs":
            return [{"url": p.url, "title": _title(p)} for p in ctx.pages]
        if name == "cookies":
            return ctx.cookies()
        if name == "script":
            return self._run_script(ctx, kw["name"])
        if name == "warmup":
            return self._run_warmup(ctx, kw)
        if name == "scenario":
            return self._run_scenario(ctx, kw["scenario"])
        if name == "shot":
            pages = [p for p in ctx.pages if not p.is_closed()]
            if not pages:
                raise RuntimeError("Нет открытых вкладок")
            page = pages[-1]
            return page.screenshot(type="jpeg", quality=70, timeout=20000), page.url
        if name == "fpcheck":
            from .netinfo import FP_JS

            page = ctx.new_page()
            try:
                try:
                    page.goto("https://example.com/", timeout=30000, wait_until="domcontentloaded")
                except Exception:  # noqa: BLE001  (offline: still read the local values)
                    pass
                return page.evaluate(FP_JS)
            finally:
                try:
                    page.close()
                except Exception:  # noqa: BLE001
                    pass
        raise ValueError(f"Неизвестная команда: {name}")

    def _count(self, response) -> None:
        try:
            self.traffic += int(response.headers.get("content-length") or 0) + 300  # + headers
        except (ValueError, TypeError):
            pass

    def _drain(self, ctx) -> None:
        while True:
            try:
                name, kw, fut = self._commands.get_nowait()
            except queue.Empty:
                return
            if not fut.set_running_or_notify_cancel():
                continue
            try:
                fut.set_result(self._do(ctx, name, kw))
            except Exception as exc:  # noqa: BLE001
                fut.set_exception(exc)

    def _run_script(self, ctx, name: str) -> Any:
        from . import scripts

        pid = self.profile.id
        self.on_status(pid, f"работает · скрипт {name}…")
        info = {k: v for k, v in asdict(self.profile).items() if k not in SECRET_FIELDS}
        info["password"] = self.profile.password            # account data is for the script's own use
        secret = self.profile.totp
        info["totp"] = (lambda: totp.code(secret)[0]) if secret else None   # current 2FA code
        page = ctx.pages[-1] if ctx.pages else ctx.new_page()

        def log(text: Any) -> None:
            print(f"[{self.profile.name}] {name}: {text}")
            self.on_status(pid, f"работает · {name}: {text}"[:200])

        try:
            result = scripts.run_script(name, page, ctx, info, log)
            self.on_status(pid, f"работает · скрипт {name} выполнен")
            return result
        except Exception as exc:
            traceback.print_exc()
            self.on_status(pid, f"работает · ошибка скрипта {name}: {exc}"[:200])
            raise

    def _run_scenario(self, ctx, scn: Dict[str, Any]) -> int:
        from .scenarios import Runner

        pid, name = self.profile.id, scn.get("name", "сценарий")
        self.on_status(pid, f"работает · сценарий {name}…")
        info = {"name": self.profile.name, "login": self.profile.login, "password": self.profile.password,
                "totp_secret": self.profile.totp,
                "fields": {(scn.get("field_names") or {}).get(k, k): v for k, v in self.profile.fields.items()}}

        def log(text: Any) -> None:
            print(f"[{self.profile.name}] {name}: {text}")
            self.on_status(pid, f"работает · {name}: {text}"[:200])

        runner = Runner(ctx, info, log, self._halt,
                        set_status=(lambda st: self.set_status(pid, st)) if self.set_status else None,
                        on_error=scn.get("on_error", "stop"), human_mode=bool(scn.get("human")))
        try:
            n = runner.run(scn.get("steps") or [])
        except Exception as exc:
            self.on_status(pid, f"работает · ошибка сценария {name}: {exc}"[:200])
            raise
        self.on_status(pid, f"работает · сценарий {name} выполнен: шагов {n}")
        if runner.closed:
            self._halt.set()
        return n

    def _run_warmup(self, ctx, opts: Dict[str, Any]) -> int:
        from .warmup import run_warmup

        pid = self.profile.id
        n = run_warmup(ctx, opts.get("sites") or [], lambda t: self.on_status(pid, f"работает · {t}"[:200]),
                       self._halt, float(opts.get("per_site") or 25), int(opts.get("count") or 8))
        self.on_status(pid, f"работает · прогрев завершён: {n} сайтов")
        return n

    def _thumb(self, ctx) -> None:
        """A small JPEG of the last tab for the list and the overview (failures are ignored)."""
        try:
            pages = [p for p in ctx.pages if _real_url(p.url)] or ctx.pages
            if not pages:
                return
            data = pages[-1].screenshot(type="jpeg", quality=45, scale="css", timeout=4000, animations="disabled")
            tmp = self.profile.thumb_path.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(self.profile.thumb_path)
        except Exception:  # noqa: BLE001
            pass

    def _fail_pending(self) -> None:
        while True:
            try:
                _, _, fut = self._commands.get_nowait()
            except queue.Empty:
                return
            if fut.set_running_or_notify_cancel():
                fut.set_exception(RuntimeError("Профиль остановлен"))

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

    def _check_proxy(self, proxy: Optional[ProxyInfo]) -> Tuple[str, Optional[ProxyInfo]]:
        """Fail fast on a dead proxy instead of opening a browser that loads nothing.
        With auto-replace on, a dead proxy is swapped for a working one from the saved list."""
        if not proxy or not self.check_proxy_first:
            return "", proxy
        self.on_status(self.profile.id, "проверка прокси…")
        tried = 0
        while True:
            try:
                ip, cc, _tz = check_proxy(proxy, timeout=10)
                break
            except Exception as exc:  # noqa: BLE001
                err = f"прокси не отвечает ({str(exc).splitlines()[0][:150]})"
                new_url = self.replace_proxy(self.profile.id, proxy.url()) if self.replace_proxy and tried < 5 else ""
                if not new_url or self._halt.is_set():
                    raise ConnectionError(err) from None
                tried += 1
                proxy = parse_proxy(new_url)
                self.profile.proxy = new_url
                self.on_status(self.profile.id, f"прокси мёртв, пробую замену {proxy.host}:{proxy.port}…")
        if self.on_ip:
            self.on_ip(self.profile.id, ip, cc)
        self.on_status(self.profile.id, "запуск…")
        return ip, proxy

    def run(self) -> None:
        from .setup import import_camoufox

        chromium = self.profile.engine == "chromium"
        if chromium:
            from . import chromium as chromium_engine
        else:
            import_camoufox()
            from camoufox.sync_api import Camoufox
        from playwright.sync_api import TimeoutError as PWTimeout

        bridge = None
        try:
            self.on_status(self.profile.id, "запуск…")
            if self.pre_launch:
                self.on_status(self.profile.id, "проверяю, не открыт ли профиль на другом ПК…")
                busy = self.pre_launch(self.profile.id)
                if busy:
                    raise ConnectionError(busy)
            proxy = parse_proxy(self.profile.proxy)
            ip, proxy = self._check_proxy(proxy)
            if not ip and self.profile.geoip and (chromium or fpconfig.needs_own_geo(fpconfig.normalize(self.profile.fp))):
                self.on_status(self.profile.id, "определяю IP…")
                try:
                    ip = lookup_exit_ip(proxy, timeout=10, attempts=2)
                except ConnectionError:
                    if not chromium:
                        raise
                    ip = ""  # Chromium: start anyway, timezone and language stay as on this PC
            if self._halt.is_set():
                return
            port = 0
            if proxy and proxy.scheme == "socks5" and proxy.has_auth:
                bridge = Socks5Bridge(proxy)
                port = bridge.start()
            if chromium:
                cm = chromium_engine.launch(self.profile, proxy, port, self.headless, ip, self.chromium_path)
            else:
                cm = Camoufox(**build_options(self.profile, proxy, port, self.addons, self.headless, ip))
            with cm as ctx:
                self.driver_pid = getattr(ctx, "_anty_driver_pid", 0) or driver_pid(getattr(cm, "_playwright", None))
                closed = threading.Event()
                ctx.on("close", lambda *_: closed.set())
                ctx.on("response", self._count)
                self._apply_cookies(ctx)
                # links passed with the launch and hidden runs replace the default start page
                default = "" if self.extra_urls or self.headless else self.default_url
                urls = startup_urls(self.profile, default) + self.extra_urls
                first = ctx.pages[0] if ctx.pages else ctx.new_page()
                for i, url in enumerate(urls):
                    page = first if i == 0 else ctx.new_page()
                    try:
                        page.goto(url, timeout=45000, wait_until="commit")
                    except Exception:  # noqa: BLE001  (keep the window open)
                        pass
                self.on_status(self.profile.id, "работает")
                self.ready.set()
                if self.warmup is not None:
                    try:
                        self._run_warmup(ctx, self.warmup)
                    except Exception as exc:  # noqa: BLE001
                        self.on_status(self.profile.id, f"работает · ошибка прогрева: {exc}"[:200])
                if self.script:
                    try:
                        self._run_script(ctx, self.script)
                    except Exception:  # noqa: BLE001  already reported in the status
                        pass
                if self.scenario:
                    try:
                        self._run_scenario(ctx, self.scenario)
                    except Exception:  # noqa: BLE001  already reported in the status
                        pass
                tick = 0
                while not closed.is_set() and not self._halt.is_set():
                    self._drain(ctx)
                    leader = self.sync_leader
                    if leader is not None:
                        try:
                            leader.poll(ctx)
                        except Exception:  # noqa: BLE001
                            traceback.print_exc()
                    syncing = leader is not None or self.sync_follower is not None
                    try:
                        ctx.wait_for_event("close", timeout=100 if syncing else 400)
                        break
                    except PWTimeout:
                        pass
                    tick += 1
                    if syncing and tick % 4:
                        continue
                    if tick % 2 == 0:
                        urls_now = [p.url for p in ctx.pages if _real_url(p.url)]
                        if urls_now:
                            self.tabs = urls_now
                    if tick % 5 == 0:
                        self._apply_cookies(ctx)
                    if self.thumbnails and (tick == 12 or tick % 75 == 0):  # ~5 s after start, then every 30 s
                        self._thumb(ctx)
                if self._halt.is_set() and self.thumbnails:
                    self._thumb(ctx)  # stopped from the app: the window is still there
        except Exception as exc:  # noqa: BLE001
            self.error = f"{type(exc).__name__}: {exc}".splitlines()[0][:300]
            if isinstance(exc, ConnectionError):
                self.error = str(exc)[:300]
            traceback.print_exc()
        finally:
            self.ready.set()
            self._fail_pending()
            if bridge:
                bridge.stop()
            try:
                self.on_exit(self.profile.id, self.tabs)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            self.on_status(self.profile.id, f"ошибка: {self.error}" if self.error else "остановлен")


def driver_pid(pw: Any) -> int:
    """Process id of the Playwright driver behind a sync Playwright object (0 if unknown). The browser of a
    profile is a child of it, which lets windows.py find the windows of one profile."""
    try:
        return int(pw._impl_obj._connection._transport._proc.pid)
    except Exception:  # noqa: BLE001  internal attribute: may change between Playwright versions
        return 0


def _title(page) -> str:
    try:
        return page.title()
    except Exception:  # noqa: BLE001
        return ""


class Launcher:
    def __init__(self, on_status: StatusCallback, on_exit: ExitCallback, on_ip: Optional[IpCallback] = None,
                 replace_proxy: Optional[ReplaceProxyCallback] = None):
        self.on_status = on_status
        self.on_exit = on_exit
        self.on_ip = on_ip
        self.replace_proxy = replace_proxy
        self.set_profile_status: Optional[Callable[[str, str], None]] = None
        self.sessions: Dict[str, BrowserSession] = {}
        self._lock = threading.Lock()

    def is_running(self, pid: str) -> bool:
        s = self.sessions.get(pid)
        return bool(s and s.is_alive())

    def session(self, pid: str) -> Optional[BrowserSession]:
        s = self.sessions.get(pid)
        return s if s and s.is_alive() else None

    def launch(self, profile: Profile, addons: Optional[List[str]] = None, **kw: Any) -> bool:
        with self._lock:
            if self.is_running(profile.id):
                return False
            kw.setdefault("replace_proxy", self.replace_proxy)
            kw.setdefault("set_status", self.set_profile_status)
            thumbs = kw.pop("thumbnails", True)
            cpath = kw.pop("chromium_path", "")
            default_url = kw.pop("default_url", "")
            pre = kw.pop("pre_launch", None)
            s = BrowserSession(profile, self.on_status, self.on_exit, addons, on_ip=self.on_ip, **kw)
            s.thumbnails = thumbs
            s.chromium_path = cpath
            s.default_url = default_url
            s.pre_launch = pre
            self.sessions[profile.id] = s
            s.start()
            return True

    def stop(self, pid: str) -> None:
        if s := self.sessions.get(pid):
            s.stop()

    def stop_all(self) -> None:
        for s in list(self.sessions.values()):
            s.stop()

    def running_ids(self) -> List[str]:
        return [pid for pid in list(self.sessions) if self.is_running(pid)]
