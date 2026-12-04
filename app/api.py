"""Python side of the UI: every public method is callable from JS as
`await pywebview.api.<method>(...)` and returns plain JSON data."""
from __future__ import annotations

import base64
import copy
import functools
import inspect
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import (__version__, backup, cloudsync, cookies, extensions, fpconfig, importer, netinfo, paths, scenarios, scheduler, scripts,
               secure, sync, telegram, totp, warmup, windows)
from .launcher import Launcher
from .localapi import LocalApiServer
from .proxy import check_proxy, parse_proxy
from .setup import SEARCH_ENGINES, BrowserSetup, apply_search_engine
from . import storage as storage_mod
from .storage import COLORS, OS_CHOICES, Profile, ProfileStore, ProxyStore, Settings, profile_from_dict
from .updater import Updater

EDITABLE = {"name", "os", "proxy", "change_ip_url", "start_url", "notes", "tags", "color", "pinned",
            "locale", "geoip", "block_webrtc", "block_images", "restore_tabs", "use_extensions", "economy",
            "folder", "fp", "status", "login", "password", "totp", "fields",
            "rotation", "rotation_hours", "rotation_pool", "rotation_country", "engine"}
FIELD_NAMES = {"name": "название", "os": "ОС", "proxy": "прокси", "change_ip_url": "ссылка смены IP",
               "start_url": "стартовая страница", "notes": "заметка", "tags": "теги", "color": "цвет",
               "pinned": "закрепление", "locale": "язык", "geoip": "гео по IP", "block_webrtc": "WebRTC",
               "block_images": "картинки", "restore_tabs": "восстановление вкладок", "use_extensions": "расширения",
               "economy": "экономия памяти", "folder": "папка", "fp": "параметры отпечатка", "status": "статус",
               "login": "логин", "password": "пароль", "totp": "ключ 2FA", "fields": "свои поля",
               "rotation": "ротация прокси", "rotation_hours": "ротация прокси", "rotation_pool": "ротация прокси",
               "rotation_country": "ротация прокси", "engine": "движок"}
# what a profile template keeps (not the account, the proxy, custom field values or the history)
TEMPLATE_KEYS = ("os", "fp", "geoip", "block_webrtc", "block_images", "restore_tabs", "use_extensions", "economy",
                 "locale", "start_url", "tags", "color", "folder", "status", "notes",
                 "rotation", "rotation_hours", "rotation_pool", "rotation_country", "engine")
FIELD_TYPES = ("text", "number", "date", "url")
# settings the UI may change (password, token and bookkeeping have their own methods)
USER_SETTINGS = {"check_proxy_before_launch": bool, "api_enabled": bool, "api_port": int,
                 "backup_enabled": bool, "backup_keep": int, "backup_with_browser_data": bool,
                 "update_check": bool, "check_sites": list, "search_engine": str,
                 "proxy_autoreplace": bool, "warmup_sites": list, "warmup_count": int, "warmup_per_site": int,
                 "trash_days": int, "max_running": int, "theme": str, "sync_delay_max": int, "language": str,
                 "thumbnails": bool, "chromium_path": str, "default_start_url": str}
# callable while the app is locked with a password
JOURNAL_SCAN = 400  # journal entries per profile the overview reads
UNLOCKED_METHODS = {"app_info", "unlock", "setup_status", "get_state", "running_count", "shutdown"}
# fields a running profile may change
LIVE_EDIT = {"name", "notes", "tags", "color", "pinned", "fields", "status", "folder"}


def _ok(**data: Any) -> Dict[str, Any]:
    return {"ok": True, **data}


def uuid_hex() -> str:
    import uuid

    return uuid.uuid4().hex[:10]


def _err(msg: str) -> Dict[str, Any]:
    return {"ok": False, "error": msg}


def _proxy_info(url: str) -> Optional[Dict[str, Any]]:
    if not url:
        return None
    try:
        px = parse_proxy(url)
        return {"scheme": px.scheme, "host": px.host, "port": px.port, "auth": px.has_auth}
    except ValueError:
        return {"scheme": "?", "host": url, "port": 0, "auth": False}


# operator mode (team work): what an operator may still do. Everything else is refused, and
# passwords, 2FA keys and proxy logins are hidden from them.
OPERATOR_ALLOWED = {
    "app_info", "lock_now", "setup_status", "list_profiles", "get_state", "fp_defaults", "list_gpus", "fingerprint",
    "set_status", "toggle_pin", "totp_code", "journal", "launch", "rotation_pool_size", "chromium_browsers",
    "chromium_fingerprint", "profile_thumb", "dashboard", "queue_info", "stop", "stop_all", "list_scripts", "run_script",
    "warmup_profiles", "arrange_windows", "list_scenarios", "scenario_types", "run_scenario", "record_state",
    "sync_start", "sync_align", "sync_stop", "list_custom_fields", "list_templates", "list_tasks", "open_check_sites",
    "check_profiles", "change_ip", "list_proxies", "check_proxies", "list_proxy_sources", "fp_check", "fp_report",
    "profile_extra", "cloud_settings", "cloud_sync_now", "tg_status", "list_extensions", "get_settings", "read_log",
    "check_updates", "open_url", "update_profile", "bulk_update", "set_settings", "operator_state", "operator_exit",
    "team_state", "test_proxy",
}
OPERATOR_EDIT = {"status", "notes", "fields", "tags", "color", "pinned"}   # profile fields an operator may change
OPERATOR_SETTINGS = {"theme", "language"}


def _operator_refuses(name: str, args: tuple) -> str:
    if name not in OPERATOR_ALLOWED:
        return "Режим оператора: это действие доступно только администратору"
    keys: set = set()
    if name == "update_profile" and len(args) > 1 and isinstance(args[1], dict):
        keys = set(args[1]) - OPERATOR_EDIT
    elif name == "bulk_update" and len(args) > 1 and isinstance(args[1], dict):
        keys = set(args[1]) - OPERATOR_EDIT - {"tags_mode"}
    elif name == "set_settings" and args and isinstance(args[0], dict):
        keys = set(args[0]) - OPERATOR_SETTINGS
    return "Режим оператора: можно менять только статус, заметку, теги и свои поля" if keys else ""


def _hide_auth(url: str) -> str:
    """socks5://user:pass@host:port -> socks5://host:port (for operators)."""
    return re.sub(r"(^[a-z0-9]+://)?[^@/\s]*@", lambda m: m.group(1) or "", url or "")


def _guard(fn):
    """Refuse calls while the app is locked with a password, and admin-only calls in operator mode."""
    @functools.wraps(fn)
    def wrapper(self, *args, **kwargs):
        trusted = getattr(self._trusted, "ok", False)
        if not self._unlocked and not trusted:
            raise PermissionError("Приложение заблокировано: введите пароль")
        if not trusted and self._settings.get("operator_mode"):
            err = _operator_refuses(fn.__name__, args)
            if err:
                raise PermissionError(err)
        return fn(self, *args, **kwargs)

    wrapper.__signature__ = inspect.signature(fn)  # pywebview reads the parameter names
    return wrapper


class Api:
    """Every attribute that is not an API method MUST start with "_": pywebview walks all
    public attributes of this object, and walking the native window hangs the app."""

    _trusted = threading.local()  # set in local REST API threads: they have their own token

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._window = None                     # set by main.py (for native file dialogs)
        self._force_quit = False
        self._settings = Settings()
        self._unlocked = not self._settings.get("password_hash")
        self._profiles = ProfileStore()
        self._proxies = ProxyStore()
        self._status: Dict[str, str] = {}
        self._pool = ThreadPoolExecutor(max_workers=16, thread_name_prefix="check")
        self._launcher = Launcher(self._on_status, self._on_exit, self._on_ip, self._replace_proxy)
        self._bulk_state: Dict[str, Any] = {"busy": False, "done": 0, "total": 0, "message": ""}
        self._sync: Dict[str, Any] = {"leader": "", "followers": []}
        self._queue: List[Tuple[str, Dict[str, Any]]] = []   # launches waiting for a free slot
        self._rec: Dict[str, Any] = {}                          # macro recording: pid, events
        self._fpreports: Dict[str, Dict[str, Any]] = {}         # fingerprint self-check results by profile
        self._table: Optional[Dict[str, Any]] = None                # file loaded for the table import
        self._launcher.set_profile_status = lambda pid, st: self._apply_status([pid], st)
        try:
            ProfileStore.purge_trash(int(self._settings.get("trash_days") or 7))
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        threading.Thread(target=self._queue_loop, daemon=True, name="launch-queue").start()
        self._setup = BrowserSetup()
        self._setup.search_engine = self._settings.get("search_engine")
        self._setup.start()
        self._updater = Updater()
        if self._settings.get("update_check"):
            self._updater.check_async()
        self._backup = backup.AutoBackup(self._settings, self._profiles, self._launcher.running_ids)
        self._backup.start()
        self._backup_state = {"busy": False, "message": ""}
        self._scheduler = scheduler.Scheduler(lambda: self._settings.get("schedule") or [],
                                              self._run_task, self._save_task_result)
        self._scheduler.start()
        self._localapi: Optional[LocalApiServer] = None
        self._restart_localapi()
        self._bot = telegram.Bot(self._settings, self._tg_command)
        if not self._sealed():
            self._bot.restart()
        self._cloud: Dict[str, Any] = {"busy": False, "message": "", "error": "", "stats": None}
        self._cloud_lock = threading.Lock()
        threading.Thread(target=self._cloud_loop, daemon=True, name="cloud-sync").start()
        self._locks = cloudsync.Locks(self._settings)
        self._held: set = set()          # profiles this PC has marked as "in use" in the shared storage
        threading.Thread(target=self._team_loop, daemon=True, name="team-locks").start()
        storage_mod.ACTOR = self._actor()
        threading.Thread(target=self._sources_loop, daemon=True, name="proxy-sources").start()
        try:
            scripts.ensure_example()
        except OSError:
            pass

    # ------------------------------------------------------------ callbacks
    def _on_status(self, pid: str, st: str) -> None:
        self._status[pid] = st
        if st.startswith(("ошибка", "прокси мёртв")) and (p := self._profiles.get(pid)):
            p.log_event("error" if st.startswith("ошибка") else "proxy", st)
            self._bot.notify("error" if st.startswith("ошибка") else "proxy", f"⚠️ {p.name}: {st}")
        elif ("сценари" in st and ("выполнен" in st or "ошибка" in st)) and (p := self._profiles.get(pid)):
            self._bot.notify("scenario", ("✅ " if "выполнен" in st else "⚠️ ") + f"{p.name}: {st.split(' · ', 1)[-1]}")

    def _log(self, pid: str, kind: str, text: str) -> None:
        if p := self._profiles.get(pid):
            p.log_event(kind, text)

    def _replace_proxy(self, pid: str, dead_url: str) -> str:
        """Pre-launch check found the proxy dead: pick a working one from the saved list."""
        if not self._settings.get("proxy_autoreplace"):
            return ""
        with self._lock:
            items = self._proxies.all()
            for it in items:
                if it["url"] == dead_url:
                    self._proxies.update(it["id"], status="error", error="не ответил при запуске профиля",
                                         checked=datetime.now().strftime("%H:%M"))
            used = {p.proxy for p in self._profiles.all() if p.proxy and p.id != pid}
            free = [it for it in items if it["url"] != dead_url and it.get("status") != "error"]
            free.sort(key=lambda it: (it["url"] in used, it.get("status") != "ok"))
            if not free:
                return ""
            new = free[0]["url"]
            if p := self._profiles.get(pid):
                p.proxy = new
                self._profiles.save(p)
                p.log_event("proxy", f"Прокси не ответил, заменён на {_proxy_info(new)['host']}")
            return new

    def _on_ip(self, pid: str, ip: str, country: str) -> None:
        with self._lock:
            p = self._profiles.get(pid)
            if not p:
                return
            self._note_ip(p, ip, country)
            p.log_event("ip", f"IP {ip}" + (f" ({country})" if country else ""))
            others = [q.name for q in self._profiles.all() if q.id != pid and q.last_ip == ip]
            if others:
                p.log_event("ip", f"Этот IP недавно был у профилей: {', '.join(others[:5])}")

    def _note_ip(self, p: Profile, ip: str, country: str) -> None:
        """Remember the exit IP: last_ip and the IP history (newest first, 30 entries)."""
        changed = (p.last_ip, p.last_country) != (ip, country)
        p.last_ip, p.last_country = ip, country
        if not p.ip_history or p.ip_history[0].get("ip") != ip:
            p.ip_history = ([{"ip": ip, "cc": country, "at": datetime.now().isoformat(timespec="minutes")}]
                            + p.ip_history)[:30]
            changed = True
        if changed:
            self._profiles.save(p)

    def _on_exit(self, pid: str, tabs: List[str]) -> None:
        if pid in self._held:
            self._held.discard(pid)
            self._pool.submit(self._team_release, pid)
        s = self._launcher.sessions.get(pid)
        used = s.traffic if s else 0
        if p0 := self._profiles.get(pid):
            p0.log_event("stop", f"Закрыт, вкладок: {len(tabs)}" + (f", трафик ≈ {netinfo.fmt_bytes(used)}" if used else ""),
                         bytes=used)
        with self._lock:
            p = self._profiles.get(pid)
            if p and ((tabs and p.restore_tabs) or used):
                if tabs and p.restore_tabs:
                    p.saved_tabs = tabs[:30]
                if used:
                    p.traffic += used
                    p.traffic_last = used
                self._profiles.save(p)
        if self._settings.get("sync_kind") and self._settings.get("sync_on_close"):
            self._pool.submit(self._cloud_push_one, pid)

    # ------------------------------------------------------------ app
    def app_info(self) -> Dict[str, Any]:
        return {"version": __version__, "os_choices": OS_CHOICES, "colors": COLORS,
                "data_dir": str(paths.DATA_DIR), "native": self._window is not None,
                "locked": not self._unlocked, "theme": self._settings.get("theme"),
                "language": self._settings.get("language") or "ru",
                "statuses": self._settings.get("statuses") if self._unlocked else []}

    def _sealed(self) -> bool:
        """Secrets are encrypted with the master password and it has not been entered yet."""
        return bool(self._settings.get("master_encrypt")) and not secure.master_active()

    def _unseal(self, password: str) -> None:
        secure.set_master(secure.derive_key(password, self._settings.get("master_salt")))
        self._settings.reload_secrets()
        self._profiles.reload()
        self._proxies.reload()
        self._bot.restart()

    def _rekey(self, key: Optional[bytes]) -> None:
        """Encrypt every secret again with a new master key (None: back to DPAPI / plain)."""
        secure.set_master(key)
        self._profiles.resave_all()
        self._proxies.resave()
        self._settings.resave()

    def unlock(self, password: str) -> Dict[str, Any]:
        stored = self._settings.get("password_hash")
        if not stored or secure.check_password(password or "", stored):
            if self._sealed():
                try:
                    self._unseal(password or "")
                except Exception as exc:  # noqa: BLE001
                    traceback.print_exc()
                    return _err(f"Не удалось расшифровать данные: {exc}")
            self._unlocked = True
            return _ok()
        time.sleep(0.8)  # slow down guessing
        return _err("Неверный пароль")

    def lock_now(self) -> Dict[str, Any]:
        if not self._settings.get("password_hash"):
            return _err("Сначала задайте пароль в настройках")
        self._unlocked = False
        return _ok()

    def set_password(self, old: str, new: str) -> Dict[str, Any]:
        stored = self._settings.get("password_hash")
        if stored and not secure.check_password(old or "", stored):
            return _err("Текущий пароль неверный")
        if new and len(new) < 4:
            return _err("Пароль слишком короткий: минимум 4 символа")
        with self._lock:
            if self._settings.get("master_encrypt"):
                if new:
                    salt = secure.new_salt()
                    self._rekey(secure.derive_key(new, salt))
                    self._settings.update(master_salt=salt)
                else:  # no password: nothing to derive the key from
                    self._rekey(None)
                    self._settings.update(master_encrypt=False, master_salt="")
            self._settings.set("password_hash", secure.hash_password(new) if new else "")
        return _ok(enabled=bool(new))

    def set_master_encrypt(self, enabled: bool, password: str) -> Dict[str, Any]:
        """Encrypt logins, passwords, 2FA keys, proxies and tokens with the app password (any OS)."""
        stored = self._settings.get("password_hash")
        if not stored:
            return _err("Сначала задайте пароль на приложение")
        if not secure.check_password(password or "", stored):
            time.sleep(0.8)
            return _err("Пароль неверный")
        if enabled and not secure.master_supported():
            return _err("Не найден модуль cryptography")
        with self._lock:
            if enabled:
                salt = secure.new_salt()
                self._rekey(secure.derive_key(password, salt))
                self._settings.update(master_encrypt=True, master_salt=salt)
            else:
                self._rekey(None)
                self._settings.update(master_encrypt=False, master_salt="")
        return _ok(enabled=bool(enabled))

    def setup_status(self) -> Dict[str, Any]:
        return self._setup.status()

    def retry_setup(self) -> Dict[str, Any]:
        self._setup.start()
        return _ok()

    def open_data_dir(self) -> Dict[str, Any]:
        return self._open_path(paths.DATA_DIR)

    def _open_path(self, path: Path) -> Dict[str, Any]:
        try:
            if sys.platform == "win32":
                os.startfile(str(path))  # noqa: S606
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
            return _ok()
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def _dialog(self, kind: str, **kw: Any) -> Optional[str]:
        """Native open/save dialog; None if cancelled or not running inside the app window."""
        if self._window is None:
            raise RuntimeError("Доступно только в окне приложения")
        import webview

        fd = getattr(webview, "FileDialog", None)
        mode = (getattr(fd, kind.upper()) if fd else
                getattr(webview, f"{kind.upper()}_DIALOG"))
        res = self._window.create_file_dialog(mode, **kw)
        if not res:
            return None
        return res if isinstance(res, str) else res[0]

    def _dialog_many(self, **kw: Any) -> List[str]:
        if self._window is None:
            raise RuntimeError("Доступно только в окне приложения")
        import webview

        fd = getattr(webview, "FileDialog", None)
        mode = fd.OPEN if fd else webview.OPEN_DIALOG
        res = self._window.create_file_dialog(mode, allow_multiple=True, **kw)
        if not res:
            return []
        return [res] if isinstance(res, str) else list(res)

    # ------------------------------------------------------------ profiles: queries
    def _profile_json(self, p: Profile) -> Dict[str, Any]:
        d = asdict(p)
        running = self._launcher.is_running(p.id)
        st = self._status.get(p.id, "")
        queued = not running and any(q == p.id for q, _ in self._queue)
        s = self._launcher.sessions.get(p.id) if running else None
        d.update(proxy_info=_proxy_info(p.proxy), running=running, tabs=len(p.saved_tabs),
                 has_totp=bool(p.totp), traffic_now=s.traffic if s else 0,
                 state=self._state_of(running, st, queued), status_text=st)
        d.pop("saved_tabs")
        if self._settings.get("operator_mode") and not getattr(self._trusted, "ok", False):
            d.update(password="", totp="", proxy=_hide_auth(d["proxy"]), change_ip_url="•" if d["change_ip_url"] else "")
        return d

    @staticmethod
    def _state_of(running: bool, st: str, queued: bool) -> str:
        return ("queued" if queued else
                "running" if running and st.startswith("работает") else
                "starting" if running else
                "error" if st.startswith("ошибка") else
                "checking" if st.startswith(("проверка", "смена IP")) else "idle")

    def list_profiles(self) -> List[Dict[str, Any]]:
        return [self._profile_json(p) for p in self._profiles.all()]

    def get_state(self) -> Dict[str, Any]:
        """Cheap 1-second poll: everything comes from memory, no disk access."""
        if not self._unlocked:
            return {"locked": True, "profiles": {}, "setup": self._setup.status()}
        out = {}
        queued = {q for q, _ in self._queue}
        for p in self._profiles.all():
            running = self._launcher.is_running(p.id)
            st = self._status.get(p.id, "")
            out[p.id] = {"state": self._state_of(running, st, not running and p.id in queued), "status_text": st,
                         "running": running, "last_ip": p.last_ip, "last_country": p.last_country,
                         "launches": p.launches, "last_launch": p.last_launch}
        return {"profiles": out, "setup": self._setup.status(), "update": self._updater.status(),
                "backup": dict(self._backup_state), "bulk": dict(self._bulk_state),
                "sync": self._sync_state(), "record": self.record_state(),
                "cloud": {"busy": self._cloud["busy"], "message": self._cloud["message"], "error": self._cloud["error"]}}

    def fp_defaults(self) -> Dict[str, Any]:
        return dict(fpconfig.DEFAULTS)

    def list_gpus(self, os_name: str) -> List[Dict[str, str]]:
        try:
            return fpconfig.list_gpus(os_name)
        except Exception:  # noqa: BLE001  camoufox not ready yet
            return []

    def fingerprint(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        return p.fingerprint_info() if p else {"error": "профиль не найден"}

    # ------------------------------------------------------------ profiles: changes
    def _clean(self, data: Dict[str, Any]) -> Dict[str, Any]:
        d = {k: v for k, v in (data or {}).items() if k in EDITABLE}
        if "name" in d:
            d["name"] = str(d["name"]).strip()
        if "tags" in d:
            tags = d["tags"].split(",") if isinstance(d["tags"], str) else d["tags"]
            d["tags"] = list(dict.fromkeys(t.strip() for t in tags if str(t).strip()))
        if d.get("proxy"):
            d["proxy"] = parse_proxy(d["proxy"], data.get("proxy_type") or "http").url()
        if "fp" in d:
            d["fp"] = fpconfig.normalize(d["fp"] if isinstance(d["fp"], dict) else {})
        if d.get("os") and d["os"] not in OS_CHOICES:
            raise ValueError("Неизвестная ОС")
        for k in ("login", "password", "totp", "status"):
            if k in d:
                d[k] = str(d[k] or "").strip() if k != "password" else str(d[k] or "")
        if d.get("totp") and not totp.valid(d["totp"]):
            raise ValueError("Ключ 2FA: нужен base32 (буквы A-Z и цифры 2-7) или ссылка otpauth://")
        if "fields" in d:
            d["fields"] = self._clean_fields(d["fields"])
        if "engine" in d and d["engine"] not in ("camoufox", "chromium"):
            raise ValueError("Движок: camoufox или chromium")
        if "rotation" in d and d["rotation"] not in ("", "launch", "hours"):
            raise ValueError("Ротация прокси: неизвестный режим")
        if "rotation_hours" in d:
            try:
                d["rotation_hours"] = max(1, min(24 * 30, int(d["rotation_hours"])))
            except (TypeError, ValueError):
                raise ValueError("Ротация прокси: часы — это число") from None
        if "rotation_country" in d:
            d["rotation_country"] = str(d["rotation_country"] or "").strip().upper()[:2]
        if "rotation_pool" in d:
            d["rotation_pool"] = str(d["rotation_pool"] or "")
        if d.get("status") and d["status"] not in {s["name"] for s in self._settings.get("statuses")}:
            d["status"] = ""
        if "color" in d and d["color"] not in COLORS:
            d["color"] = ""
        for k in ("start_url", "change_ip_url"):
            v = str(d.get(k) or "").strip()
            if v and "://" not in v:
                v = "https://" + v
            if k in d:
                d[k] = v
        return d

    def create_profile(self, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            d = self._clean(data)
            if data.get("template"):
                tpl = self._find_template(str(data["template"]))
                if not tpl:
                    return _err(f"Шаблон «{data['template']}» не найден")
                d = {**self._clean(copy.deepcopy(tpl["data"])), **d}
            if not d.get("name"):
                return _err("Введите название профиля")
            fpconfig.check_gpu(fpconfig.normalize(d.get("fp")), d.get("os") or "windows")
            jar = self._parse_cookie_field(data)
            p = self._profiles.create(Profile(**d))
            if p.proxy:
                self._proxies.add(p.proxy)
            if jar:
                cookies.queue_import(p.cookies_import_path, jar)
                p.log_event("cookies", f"Импорт cookies при создании: {len(jar)}")
            return _ok(profile=self._profile_json(p), cookies=len(jar))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    @staticmethod
    def _parse_cookie_field(data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Cookies pasted in the profile editor or sent to the REST API (JSON, Netscape or header text)."""
        raw = data.get("cookies") if isinstance(data, dict) else None
        if not raw:
            return []
        text = raw if isinstance(raw, str) else json.dumps(raw)
        if not text.strip():
            return []
        try:
            jar = cookies.parse_cookies(text)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Не удалось разобрать cookies: {exc}") from None
        if not jar:
            raise ValueError("Cookies: в тексте не найдено ни одной cookie")
        return jar

    def update_profile(self, pid: str, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            jar = self._parse_cookie_field(data)
            data = {k: v for k, v in (data or {}).items() if k != "cookies"}
            with self._lock:
                p = self._profiles.get(pid)
                if not p:
                    return _err("Профиль не найден")
                d = self._clean(data)
                running = self._launcher.is_running(pid)
                if running and set(d) - LIVE_EDIT:
                    if any((fpconfig.normalize(p.fp) if k == "fp" else getattr(p, k)) != v for k, v in d.items()
                           if k not in LIVE_EDIT):
                        return _err("Профиль запущен: остановите его, чтобы менять прокси и отпечаток")
                if "name" in d and not d["name"]:
                    return _err("Введите название профиля")
                old_os, old_screen = p.os, fpconfig.normalize(p.fp)
                old_screen = (old_screen["screen"], old_screen["screen_value"])
                fpconfig.check_gpu(fpconfig.normalize(d.get("fp", p.fp)), d.get("os") or p.os)
                backup_fp = {k: getattr(p, k) for k in d}
                for k, v in d.items():
                    setattr(p, k, v)
                new_screen = fpconfig.normalize(p.fp)
                if p.os != old_os or (new_screen["screen"], new_screen["screen_value"]) != old_screen:
                    try:
                        p.regenerate_fingerprint()
                    except Exception:
                        for k, v in backup_fp.items():  # keep the old settings if no fingerprint fits
                            setattr(p, k, v)
                        raise
                self._profiles.save(p)
                if p.proxy:
                    self._proxies.add(p.proxy)
                changed = [FIELD_NAMES.get(k, k) for k, v in backup_fp.items() if k != "pinned" and
                           (fpconfig.normalize(v) if k == "fp" else v) != getattr(p, k)]
                if changed:
                    p.log_event("edit", "Изменено: " + ", ".join(changed))
                if jar:  # only once the profile was saved: a rejected edit must not leave cookies queued
                    cookies.queue_import(p.cookies_import_path, jar)
                    p.log_event("cookies", f"Импорт cookies: {len(jar)}")
            return _ok(profile=self._profile_json(p))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def toggle_pin(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        p.pinned = not p.pinned
        self._profiles.save(p)
        return _ok(pinned=p.pinned)

    def delete_profiles(self, ids: List[str]) -> Dict[str, Any]:
        n = 0
        for pid in ids:
            p = self._profiles.get(pid)
            if p and not self._launcher.is_running(pid):
                if p.sync_rev:  # delete it in the sync storage too
                    self._settings.set("sync_deleted", list(self._settings.get("sync_deleted") or []) + [pid])
                self._profiles.trash(p)
                self._status.pop(pid, None)
                n += 1
        return _ok(count=n)

    # ------------------------------------------------------------ trash
    def list_trash(self) -> List[Dict[str, Any]]:
        return ProfileStore.list_trash()

    def restore_trash(self, keys: List[str]) -> Dict[str, Any]:
        n, errors = 0, []
        for key in keys:
            try:
                p = self._profiles.restore_trash(key)
                if p.sync_rev:  # deleted in the storage: it comes back as a new synced profile
                    p.sync_rev, p.sync_at = 0, ""
                    self._profiles.save(p)
                    self._settings.set("sync_deleted", [x for x in self._settings.get("sync_deleted") or [] if x != p.id])
                n += 1
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
        return _ok(count=n) if not errors else _err("; ".join(errors[:3]))

    def purge_trash(self, keys: Optional[List[str]] = None) -> Dict[str, Any]:
        """Delete for good: the given trash entries, or everything."""
        return _ok(count=ProfileStore.purge_trash(0, keys=list(keys) if keys else None))

    # ------------------------------------------------------------ statuses, account data, journal
    def save_statuses(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        out, seen = [], set()
        for it in items or []:
            name = str(it.get("name") or "").strip()[:30]
            color = it.get("color") if it.get("color") in COLORS[1:] else COLORS[1]
            if name and name.lower() not in seen:
                seen.add(name.lower())
                out.append({"name": name, "color": color})
        renames = {str(it.get("old")): str(it.get("name")).strip() for it in items or []
                   if it.get("old") and it.get("name") and it.get("old") != it.get("name")}
        with self._lock:
            self._settings.set("statuses", out[:20])
            names = {s["name"] for s in out}
            for p in self._profiles.all():
                new = renames.get(p.status, p.status)
                if new not in names:
                    new = ""
                if new != p.status:
                    p.status = new
                    self._profiles.save(p)
        return _ok(statuses=out)

    def set_status(self, ids: List[str], name: str) -> Dict[str, Any]:
        return self._apply_status(ids, name)

    def _apply_status(self, ids: List[str], name: str) -> Dict[str, Any]:
        if name and name not in {s["name"] for s in self._settings.get("statuses")}:
            return _err("Нет такого статуса")
        with self._lock:
            for pid in ids:
                if (p := self._profiles.get(pid)) and p.status != name:
                    p.status = name
                    self._profiles.save(p)
                    p.log_event("status", f"Статус: {name or 'без статуса'}")
        return _ok(count=len(ids))

    def totp_code(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p or not p.totp:
            return _err("У профиля нет ключа 2FA")
        try:
            code, left = totp.code(p.totp)
            return _ok(code=code, left=left)
        except ValueError as exc:
            return _err(str(exc))

    def preview_totp(self, secret: str) -> Dict[str, Any]:
        try:
            code, left = totp.code(secret)
            return _ok(code=code, left=left)
        except ValueError as exc:
            return _err(str(exc))

    def journal(self, pid: str) -> List[Dict[str, Any]]:
        p = self._profiles.get(pid)
        return p.journal() if p else []

    # ------------------------------------------------------------ bulk edit
    def bulk_update(self, ids: List[str], data: Dict[str, Any]) -> Dict[str, Any]:
        """Change only the fields present in `data` on many profiles.
        tags_mode: add | remove | replace; proxies: list spread round-robin ("proxy" = one for all);
        fp: only the given fingerprint switches change."""
        data = dict(data or {})
        try:
            proxies: List[str] = []
            if data.get("proxies"):
                for line in data["proxies"] if isinstance(data["proxies"], list) else str(data["proxies"]).splitlines():
                    if line.strip():
                        proxies.append(parse_proxy(line, data.get("proxy_type") or "http").url())
            elif "proxy" in data:
                proxies = [parse_proxy(data["proxy"], data.get("proxy_type") or "http").url() if data["proxy"] else ""]
            simple = self._clean({k: data[k] for k in ("folder", "status", "color", "os", "start_url", "notes",
                                                       "locale", "geoip", "block_webrtc", "block_images",
                                                       "restore_tabs", "use_extensions", "economy", "rotation",
                                                       "rotation_hours", "rotation_pool", "rotation_country")
                                   if k in data})
            tags = self._clean({"tags": data["tags"]})["tags"] if "tags" in data else None
            fp_patch = {k: v for k, v in (data.get("fp") or {}).items() if k in fpconfig.DEFAULTS}
            raw_fields = data.get("fields") or {}
            fields_patch = self._clean_fields({k: v for k, v in raw_fields.items() if str(v or "").strip()})
            fields_patch.update({k: "" for k, v in raw_fields.items() if not str(v or "").strip()
                                 and k in self._field_map()})
            if fp_patch:
                fpconfig.normalize(fp_patch)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        mode = data.get("tags_mode") or "add"
        changed, skipped = 0, []
        with self._lock:
            for i, pid in enumerate(ids):
                p = self._profiles.get(pid)
                if not p:
                    continue
                running = self._launcher.is_running(pid)
                upd: Dict[str, Any] = dict(simple)
                if proxies:
                    upd["proxy"] = proxies[i % len(proxies)]
                if tags is not None:
                    upd["tags"] = (list(dict.fromkeys(p.tags + tags)) if mode == "add" else
                                   [t for t in p.tags if t not in tags] if mode == "remove" else tags)
                if fp_patch:
                    upd["fp"] = {**fpconfig.normalize(p.fp), **fp_patch}
                if fields_patch:
                    merged = {**p.fields, **fields_patch}
                    upd["fields"] = {k: v for k, v in merged.items() if v}
                if running and set(upd) - LIVE_EDIT:
                    skipped.append(p.name)
                    continue
                if not upd:
                    continue
                res = self.update_profile(pid, upd)
                if not res.get("ok"):
                    skipped.append(f"{p.name}: {res['error']}")
                    continue
                changed += 1
        msg = f"Изменено профилей: {changed}"
        if skipped:
            msg += f". Пропущено {len(skipped)} (запущены или ошибка): " + "; ".join(skipped[:3])
        return _ok(count=changed, message=msg, skipped=len(skipped))

    def clone_profiles(self, ids: List[str]) -> Dict[str, Any]:
        for pid in ids:
            if p := self._profiles.get(pid):
                self._profiles.clone(p)
        return _ok()

    def regenerate_fingerprints(self, ids: List[str]) -> Dict[str, Any]:
        n = 0
        for pid in ids:
            p = self._profiles.get(pid)
            if p and not self._launcher.is_running(pid):
                p.regenerate_fingerprint()
                n += 1
        return _ok(count=n)

    def clear_tabs(self, pid: str) -> Dict[str, Any]:
        if p := self._profiles.get(pid):
            p.saved_tabs = []
            self._profiles.save(p)
        return _ok()

    def open_folder(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        return self._open_path(p.dir) if p else _err("Профиль не найден")

    # ------------------------------------------------------------ export / import
    def export_profile(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        try:
            safe = "".join(c if c.isalnum() or c in " -_" else "_" for c in p.name).strip() or p.id
            dest = self._dialog("save", save_filename=f"{safe}.antyprofile.zip",
                                file_types=("Профиль (*.zip)",))
            if not dest:
                return _ok(cancelled=True)
            self._profiles.export_zip(p, Path(dest))
            return _ok(path=dest)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def pick_import_profiles(self) -> Dict[str, Any]:
        """Native file dialog: the file is read from disk, nothing big passes through the UI bridge."""
        try:
            files = self._dialog_many(file_types=("Профиль (*.zip)", "Все файлы (*.*)"))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        if not files:
            return _ok(cancelled=True)
        done, errors = [], []
        for f in files:
            try:
                done.append(self._profiles.import_zip(Path(f)).name)
            except KeyError:
                errors.append(f"{Path(f).name}: это не экспорт профиля")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{Path(f).name}: {exc}")
        return {"ok": not errors or bool(done), "names": done, "errors": errors,
                "error": "; ".join(errors)}

    def import_profile_data(self, filename: str, b64: str) -> Dict[str, Any]:
        """Import from a file picked in the page (<input type=file>)."""
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / "p.zip"
                f.write_bytes(base64.b64decode(b64))
                p = self._profiles.import_zip(f)
            return _ok(profile=self._profile_json(p))
        except KeyError:
            return _err("В архиве нет profile.json: это не экспорт профиля")
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    # ------------------------------------------------------------ cookies
    def import_cookies(self, ids: List[str], text: str) -> Dict[str, Any]:
        try:
            parsed = cookies.parse_cookies(text)
        except Exception as exc:  # noqa: BLE001
            return _err(f"Не удалось разобрать cookies: {exc}")
        live = 0
        for pid in ids:
            if p := self._profiles.get(pid):
                cookies.queue_import(p.cookies_import_path, parsed)
                live += self._launcher.is_running(pid)
                p.log_event("cookies", f"Импорт cookies: {len(parsed)}")
        return _ok(count=len(parsed), live=live)

    def export_cookies(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        if self._launcher.is_running(pid):
            r = self._api_command(pid, "cookies")
            if r.get("ok"):
                data = r.get("result") or []
                return _ok(count=len(data), text=json.dumps(data, ensure_ascii=False, indent=2))
        if p.engine == "chromium":
            return _err("Cookies профиля Chromium выгружаются из открытого окна: запустите профиль")
        try:
            data = cookies.export_cookies(p.browser_dir)
            return _ok(count=len(data), text=json.dumps(data, ensure_ascii=False, indent=2))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def save_text(self, filename: str, text: str) -> Dict[str, Any]:
        try:
            dest = self._dialog("save", save_filename=filename)
            if not dest:
                return _ok(cancelled=True)
            Path(dest).write_text(text, encoding="utf-8")
            return _ok(path=dest)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    # ------------------------------------------------------------ browser
    def launch(self, ids: List[str], script: str = "", urls: Optional[List[str]] = None,
               headless: bool = False, warm: bool = False,
               scenario: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not self._setup.ready and not all((p := self._profiles.get(i)) and p.engine == "chromium" for i in ids):
            return _err("Браузер ещё готовится: " + self._setup.message)
        kw = {"headless": headless, "script": script, "urls": urls, "warm": warm, "scenario": scenario}
        n = queued = 0
        with self._lock:
            for pid in ids:
                if not self._profiles.get(pid) or self._launcher.is_running(pid) or any(q == pid for q, _ in self._queue):
                    continue
                if self._free_slots() <= 0:
                    self._queue.append((pid, kw))
                    self._status[pid] = "в очереди"
                    queued += 1
                elif self._launch_one(pid, kw):
                    n += 1
        return _ok(count=n + queued, queued=queued)

    def _free_slots(self) -> int:
        limit = int(self._settings.get("max_running") or 0)
        return 10 ** 6 if limit <= 0 else limit - len(self._launcher.running_ids())

    def _launch_one(self, pid: str, kw: Dict[str, Any]) -> bool:
        p = self._profiles.get(pid)
        if not p:
            return False
        addons = extensions.enabled_dirs(self._settings.get("disabled_extensions"))
        try:
            self._rotate(p)
        except Exception:  # noqa: BLE001  rotation is a bonus: launch with the current proxy
            traceback.print_exc()
        if not self._launcher.launch(p, addons if p.use_extensions else [],
                                     thumbnails=bool(self._settings.get("thumbnails")),
                                     chromium_path=str(self._settings.get("chromium_path") or ""),
                                     default_url=str(self._settings.get("default_start_url") or ""),
                                     pre_launch=self._team_acquire if self._team_on() else None,
                                     check_proxy_first=bool(self._settings.get("check_proxy_before_launch")),
                                     headless=kw.get("headless", False), script=kw.get("script", ""),
                                     extra_urls=kw.get("urls"), scenario=kw.get("scenario"),
                                     warmup=self._warmup_opts() if kw.get("warm") else None):
            return False
        self._status[pid] = "запуск…"
        p.launches += 1
        p.last_launch = datetime.now().isoformat(timespec="seconds")
        self._profiles.save(p)
        what = (", прогрев" if kw.get("warm") else f", скрипт {kw['script']}" if kw.get("script") else
                f", сценарий {kw['scenario']['name']}" if kw.get("scenario") else "")
        p.log_event("launch", "Запуск" + (" без окна" if kw.get("headless") else "") + what)
        return True

    # ------------------------------------------------------------ proxy rotation
    def _rotation_due(self, p: Profile) -> bool:
        if p.rotation == "launch":
            return True
        if p.rotation == "hours":
            if not p.rotated_at:
                return True
            try:
                age = (datetime.now() - datetime.fromisoformat(p.rotated_at)).total_seconds()
            except ValueError:
                return True
            return age >= p.rotation_hours * 3600
        return False

    def _rotation_pool(self, p: Profile) -> List[Dict[str, Any]]:
        items = [it for it in self._proxies.all() if it.get("status") != "error"]
        if p.rotation_pool.startswith("src:"):
            items = [it for it in items if it.get("source") == p.rotation_pool[4:]]
        if p.rotation_country:
            items = [it for it in items if (it.get("country") or "").upper() == p.rotation_country]
        return items

    def _rotate(self, p: Profile) -> str:
        """Give the profile the next proxy from its pool when rotation is due. Picks the proxy used
        longest ago, avoiding ones that running profiles use now and ones other profiles keep."""
        if not p.rotation or not self._rotation_due(p):
            return ""
        with self._lock:
            pool = [it for it in self._rotation_pool(p) if it["url"] != p.proxy]
            if not pool:
                p.log_event("proxy", "Ротация: в пуле нет другого рабочего прокси"
                            + (f" страны {p.rotation_country} (проверьте прокси, страна известна после проверки)"
                               if p.rotation_country else ""))
                return ""
            running = {q.proxy for q in self._profiles.all() if q.id != p.id and self._launcher.is_running(q.id)}
            kept = {q.proxy for q in self._profiles.all() if q.id != p.id and not q.rotation}
            pool.sort(key=lambda it: (it["url"] in running, it["url"] in kept, it.get("last_used") or ""))
            it = pool[0]
            self._proxies.update(it["id"], last_used=datetime.now().isoformat(timespec="seconds"))
            p.proxy = it["url"]
            p.rotated_at = datetime.now().isoformat(timespec="seconds")
            self._profiles.save(p)
            info = _proxy_info(it["url"])
            p.log_event("proxy", f"Ротация: новый прокси {info['host']}:{info['port']}"
                        + (f" ({it['country']})" if it.get("country") else ""))
            return it["url"]

    def rotation_pool_size(self, pool: str, country: str) -> Dict[str, Any]:
        probe = Profile(name="x", rotation_pool=str(pool or ""), rotation_country=str(country or "").strip().upper()[:2])
        items = self._rotation_pool(probe)
        return _ok(count=len(items), unchecked=sum(1 for it in self._proxies.all() if not it.get("country")))

    # ------------------------------------------------------------ Chromium engine
    def chromium_browsers(self) -> Dict[str, Any]:
        """Chrome/Edge found on this PC (the first one is used for Chromium profiles)."""
        from . import chromium

        found = chromium.find_browsers(str(self._settings.get("chromium_path") or ""))
        return _ok(browsers=found, host_os=chromium.HOST_OS)

    def chromium_fingerprint(self, pid: str) -> Dict[str, Any]:
        """What a Chromium profile shows sites (generated on the first call, then kept)."""
        from . import chromium

        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        fp = fpconfig.normalize(p.fp)
        data = chromium.fingerprint(p)
        found = chromium.find_browsers(str(self._settings.get("chromium_path") or ""))
        b = found[0] if found else {"kind": "chrome", "version": ""}
        ua, _ = chromium.user_agent(p.os, b["kind"], b.get("version", ""))
        screen = fp["screen_value"] if fp["screen"] == "manual" else "x".join(map(str, data["screen"]))
        return _ok(userAgent=ua, platform=chromium.NAV_PLATFORM.get(p.os, ""), screen=screen,
                   cores=fp["cpu_value"] if fp["cpu"] == "manual" else data["cores"], memory=data["memory"],
                   gpu="" if fp["webgl"] == "off" else data["gpu"][1])

    # ------------------------------------------------------------ thumbnails
    def profile_thumb(self, pid: str) -> Dict[str, Any]:
        """The last screenshot of the profile window as a data URL."""
        p = self._profiles.get(pid)
        if not p or not p.thumb_path.exists():
            return _ok(src="")
        try:
            data = p.thumb_path.read_bytes()
            at = datetime.fromtimestamp(p.thumb_path.stat().st_mtime).isoformat(timespec="seconds")
        except OSError:
            return _ok(src="")
        return _ok(src="data:image/jpeg;base64," + base64.b64encode(data).decode(), at=at,
                   url=(p.saved_tabs[-1] if p.saved_tabs else ""))

    # ------------------------------------------------------------ overview (dashboard)
    def dashboard(self, days: int = 14) -> Dict[str, Any]:
        """Reads every profile's journal: cached for 20 s so switching pages back and forth stays instant."""
        days = max(7, min(60, int(days or 14)))
        cache = getattr(self, "_dash_cache", None)
        if cache is None:
            cache = self._dash_cache = {}
        hit = cache.get(days)
        if hit and time.monotonic() - hit[0] < 20:
            return hit[1]
        out = self._dashboard(days)
        cache[days] = (time.monotonic(), out)
        return out

    def _dashboard(self, days: int) -> Dict[str, Any]:
        today = datetime.now().date()
        keys = [(today - timedelta(days=days - 1 - i)).isoformat() for i in range(days)]
        launches = dict.fromkeys(keys, 0)
        errors = dict.fromkeys(keys, 0)
        traffic = dict.fromkeys(keys, 0)
        statuses = self._settings.get("statuses") or []
        ban_names = {s["name"] for s in statuses if re.search(r"бан|ban|блок|block", s["name"], re.I)}
        bans = dict.fromkeys(keys, 0)
        recent_errors: List[Dict[str, Any]] = []
        profiles = self._profiles.all()
        first = keys[0]
        for p in profiles:
            for e in p.journal(limit=JOURNAL_SCAN):
                day = (e.get("t") or "")[:10]
                if day < first:
                    break  # newest first
                if day not in launches:
                    continue
                kind = e.get("kind")
                if kind == "launch":
                    launches[day] += 1
                elif kind == "error":
                    errors[day] += 1
                    if len(recent_errors) < 400:
                        recent_errors.append({"t": e["t"], "pid": p.id, "name": p.name, "num": p.num, "text": e.get("text", "")})
                elif kind == "stop" and e.get("bytes"):
                    traffic[day] += int(e["bytes"])
                elif kind == "status" and ban_names and any(e.get("text", "").endswith(n) for n in ban_names):
                    bans[day] += 1
        recent_errors.sort(key=lambda x: x["t"], reverse=True)
        week_ago = (today - timedelta(days=7)).isoformat()
        by_status = [{"name": s["name"], "color": s["color"], "count": sum(1 for p in profiles if p.status == s["name"])}
                     for s in statuses]
        none = sum(1 for p in profiles if not p.status)
        if none:
            by_status.append({"name": "Без статуса", "color": "", "count": none})
        proxies = self._proxies.all()
        kinds: Dict[str, int] = {}
        countries: Dict[str, int] = {}
        for it in proxies:
            if it.get("kind"):
                kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
            if it.get("country"):
                countries[it["country"]] = countries.get(it["country"], 0) + 1
        running = [p for p in profiles if self._launcher.is_running(p.id)]
        top = sorted((p for p in profiles if p.traffic), key=lambda p: -p.traffic)[:5]
        return _ok(
            days=keys, launches=[launches[k] for k in keys], errors=[errors[k] for k in keys],
            traffic=[traffic[k] for k in keys], bans=[bans[k] for k in keys], ban_names=sorted(ban_names),
            totals={"profiles": len(profiles), "running": len(running),
                    "new_week": sum(1 for p in profiles if (p.created or "")[:10] > week_ago),
                    "launches_week": sum(launches[k] for k in keys[-7:]),
                    "errors_week": sum(errors[k] for k in keys[-7:]), "bans_week": sum(bans[k] for k in keys[-7:]),
                    "traffic_week": netinfo.fmt_bytes(sum(traffic[k] for k in keys[-7:])),
                    "traffic_total": netinfo.fmt_bytes(sum(p.traffic for p in profiles)),
                    "no_proxy": sum(1 for p in profiles if not p.proxy),
                    "rotating": sum(1 for p in profiles if p.rotation)},
            by_status=by_status,
            proxies={"total": len(proxies), "ok": sum(1 for it in proxies if it.get("status") == "ok"),
                     "error": sum(1 for it in proxies if it.get("status") == "error"),
                     "unchecked": sum(1 for it in proxies if it.get("status") not in ("ok", "error")),
                     "kinds": kinds, "countries": sorted(countries.items(), key=lambda x: -x[1])[:8]},
            top_traffic=[{"pid": p.id, "name": p.name, "num": p.num, "traffic": netinfo.fmt_bytes(p.traffic),
                          "bytes": p.traffic} for p in top],
            recent_errors=recent_errors[:8],
            live=[{"pid": p.id, "name": p.name, "num": p.num, "has_thumb": p.thumb_path.exists()} for p in running][:12],
            recent=[{"pid": p.id, "name": p.name, "num": p.num, "last_launch": p.last_launch}
                    for p in sorted((p for p in profiles if p.last_launch and p.thumb_path.exists()),
                                    key=lambda p: p.last_launch, reverse=True)[:8]])

    def _queue_loop(self) -> None:
        while True:
            time.sleep(1)
            if not self._queue:
                continue
            with self._lock:
                while self._queue and self._free_slots() > 0:
                    pid, kw = self._queue.pop(0)
                    try:
                        self._launch_one(pid, kw)
                    except Exception:  # noqa: BLE001
                        traceback.print_exc()

    def queue_info(self) -> Dict[str, Any]:
        return {"queued": [q for q, _ in self._queue], "limit": int(self._settings.get("max_running") or 0)}

    def stop(self, ids: List[str]) -> Dict[str, Any]:
        with self._lock:
            dropped = {q for q, _ in self._queue if q in ids}
            self._queue = [(q, kw) for q, kw in self._queue if q not in ids]
        for pid in dropped:
            self._status[pid] = ""
        for pid in ids:
            self._launcher.stop(pid)
        return _ok()

    def stop_all(self) -> Dict[str, Any]:
        with self._lock:
            for q, _ in self._queue:
                self._status[q] = ""
            self._queue = []
        self._launcher.stop_all()
        return _ok()

    def running_count(self) -> int:
        return len(self._launcher.running_ids())

    def shutdown(self) -> None:
        if self._localapi:
            try:
                self._localapi.stop()
            except Exception:  # noqa: BLE001
                pass
        self._bot.stop()
        self._launcher.stop_all()
        for s in list(self._launcher.sessions.values()):
            s.join(timeout=6)

    def _command_async(self, pid: str, name: str, /, **kw: Any) -> None:
        def work():
            s = self._launcher.session(pid)
            if not s:
                return
            try:
                s.command(name, timeout=None, **kw)
            except Exception as exc:  # noqa: BLE001
                if name != "script":  # script errors are already in the status
                    self._status[pid] = f"работает · ошибка: {exc}"[:200]

        self._pool.submit(work)

    # ------------------------------------------------------------ scripts & fingerprint check
    def list_scripts(self) -> List[Dict[str, Any]]:
        return scripts.list_scripts()

    def open_scripts_dir(self) -> Dict[str, Any]:
        scripts.ensure_example()
        return self._open_path(paths.SCRIPTS_DIR)

    def run_script(self, ids: List[str], name: str) -> Dict[str, Any]:
        """Running profiles run it now; stopped ones are launched and run it after start."""
        try:
            scripts._path(name)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        to_launch = []
        for pid in ids:
            self._log(pid, "script", f"Скрипт {name}")
            if self._launcher.is_running(pid):
                self._command_async(pid, "script", name=name)
            else:
                to_launch.append(pid)
        if to_launch:
            res = self.launch(to_launch, script=name)
            if not res.get("ok"):
                return res
        return _ok(count=len(ids))

    def _warmup_opts(self) -> Dict[str, Any]:
        return {"sites": self._settings.get("warmup_sites") or warmup.DEFAULT_SITES,
                "count": self._settings.get("warmup_count"), "per_site": self._settings.get("warmup_per_site")}

    def warmup_profiles(self, ids: List[str]) -> Dict[str, Any]:
        """Running profiles start warming up now; stopped ones are launched first."""
        to_launch = []
        for pid in ids:
            self._log(pid, "warmup", "Прогрев cookies")
            if self._launcher.is_running(pid):
                self._command_async(pid, "warmup", **self._warmup_opts())
            else:
                to_launch.append(pid)
        if to_launch:
            res = self.launch(to_launch, warm=True)
            if not res.get("ok"):
                return res
        return _ok(count=len(ids))

    def arrange_windows(self, mode: str = "grid") -> Dict[str, Any]:
        try:
            n = windows.arrange("cascade" if mode == "cascade" else "grid")
            return _ok(count=n) if n else _err("Нет открытых окон профилей")
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    # ------------------------------------------------------------ scenarios (no-code automation)
    def list_scenarios(self) -> List[Dict[str, Any]]:
        return scenarios.list_all()

    def scenario_types(self) -> Dict[str, List[str]]:
        return scenarios.STEP_TYPES

    def save_scenario(self, scn: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return _ok(scenario=scenarios.save(scn or {}))
        except ValueError as exc:
            return _err(str(exc))

    def delete_scenario(self, sid: str) -> Dict[str, Any]:
        scenarios.delete(sid)
        return _ok()

    def duplicate_scenario(self, sid: str) -> Dict[str, Any]:
        s = scenarios.get(sid)
        if not s:
            return _err("Сценарий не найден")
        return self.save_scenario({**s, "id": None, "name": s["name"] + " (копия)"})

    def run_scenario(self, ids: List[str], sid: str) -> Dict[str, Any]:
        """Running profiles run it now; stopped ones are launched and run it after start."""
        scn = scenarios.get(sid)
        if not scn:
            return _err("Сценарий не найден")
        scn = {**scn, "field_names": {f["id"]: f["name"] for f in self.list_custom_fields()}}
        to_launch = []
        for pid in ids:
            self._log(pid, "script", f"Сценарий {scn['name']}")
            if self._launcher.is_running(pid):
                self._command_async(pid, "scenario", scenario=scn)
            else:
                to_launch.append(pid)
        if to_launch:
            res = self.launch(to_launch, scenario=scn)
            if not res.get("ok"):
                return res
        return _ok(count=len(ids))

    def record_start(self, pid: str) -> Dict[str, Any]:
        s = self._launcher.session(pid)
        if not s or not s.ready.is_set():
            return _err("Запустите профиль, в котором будете записывать")
        if self._sync["leader"] or s.sync_follower is not None:
            return _err("Сначала остановите синхронизацию")
        if self._rec:
            return _err("Запись уже идёт")
        start_url = ""
        try:
            tabs = s.command("tabs", timeout=10)
            start_url = next((t["url"] for t in reversed(tabs) if t["url"].startswith("http")), "")
        except Exception:  # noqa: BLE001
            pass
        events: List[Dict[str, Any]] = []
        s.sync_leader = sync.Leader(lambda ev: events.append({**ev, "ts": time.monotonic()}))
        self._rec = {"pid": pid, "events": events, "start_url": start_url}
        return _ok()

    def record_stop(self) -> Dict[str, Any]:
        rec, self._rec = self._rec, {}
        if not rec:
            return _err("Запись не идёт")
        if s := self._launcher.sessions.get(rec["pid"]):
            s.sync_leader = None
        steps = scenarios.events_to_steps(rec["events"])
        if rec["start_url"]:
            steps.insert(0, {"type": "goto", "url": rec["start_url"]})
        p = self._profiles.get(rec["pid"])
        return _ok(steps=steps, profile=p.name if p else "")

    def record_state(self) -> Dict[str, Any]:
        if not self._rec:
            return {"active": False}
        if not self._launcher.is_running(self._rec["pid"]):
            self._rec = {}
            return {"active": False}
        p = self._profiles.get(self._rec["pid"])
        return {"active": True, "profile": p.name if p else "", "events": len(self._rec["events"])}

    # ------------------------------------------------------------ synchronizer
    def _sync_state(self) -> Dict[str, Any]:
        st = self._sync
        if not st["leader"]:
            return {"active": False}
        if not self._launcher.is_running(st["leader"]):
            self.sync_stop()
            return {"active": False, "ended": "Ведущий профиль закрыт: синхронизация остановлена"}
        alive = [f for f in st["followers"] if self._launcher.is_running(f)]
        if not alive:
            self.sync_stop()
            return {"active": False, "ended": "Все ведомые профили закрыты: синхронизация остановлена"}
        st["followers"] = alive
        name = lambda pid: (p.name if (p := self._profiles.get(pid)) else pid)  # noqa: E731
        return {"active": True, "leader": st["leader"], "leader_name": name(st["leader"]),
                "followers": alive, "follower_names": [name(f) for f in alive]}

    def sync_start(self, leader: str, followers: List[str], arrange: bool = False) -> Dict[str, Any]:
        lead = self._launcher.session(leader)
        if not lead or not lead.ready.is_set():
            return _err("Ведущий профиль должен быть запущен")
        sessions = [s for f in dict.fromkeys(followers) if f != leader and (s := self._launcher.session(f))]
        if not sessions:
            return _err("Выберите хотя бы один запущенный ведомый профиль")
        self.sync_stop()
        for s in sessions:
            s.sync_follower = sync.Follower(lambda t, pid=s.profile.id: print(f"[{pid}] {t}"),
                                            delay_max=int(self._settings.get("sync_delay_max") or 0))

        def sink(ev: Dict[str, Any]) -> None:  # runs in the leader's thread: only queues, never waits
            for s in sessions:
                if s.sync_follower is not None:
                    s.post("sync_apply", ev=ev)

        lead.sync_leader = sync.Leader(sink)
        self._sync = {"leader": leader, "followers": [s.profile.id for s in sessions]}
        self.sync_align()
        if arrange:
            try:
                windows.arrange("grid")
            except Exception:  # noqa: BLE001  not on Windows
                pass
        return _ok(count=len(sessions))

    def sync_align(self) -> Dict[str, Any]:
        """Open the leader's tabs in every follower (same order, same pages)."""
        lead = self._launcher.session(self._sync["leader"])
        if not lead or lead.sync_leader is None:
            return _err("Синхронизация не запущена")
        try:
            tabs = lead.command("tabs", timeout=15)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        lead.sync_leader.sink({"t": "align", "urls": [t["url"] for t in tabs]})
        return _ok()

    def sync_stop(self) -> Dict[str, Any]:
        for pid in [self._sync["leader"], *self._sync["followers"]]:
            if s := self._launcher.sessions.get(pid):
                s.sync_leader = None
                s.sync_follower = None
        self._sync = {"leader": "", "followers": []}
        return _ok()

    # ------------------------------------------------------------ bulk create from a template
    def bulk_create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if self._bulk_state["busy"]:
            return _err("Профили уже создаются")
        try:
            count = int(data.get("count") or 0)
        except (TypeError, ValueError):
            return _err("Количество: нужно число")
        if not 1 <= count <= 500:
            return _err("Количество: от 1 до 500")
        os_choice = data.get("os") or "windows"
        if os_choice not in OS_CHOICES + ["mix"]:
            return _err("Неизвестная ОС")
        base = self._template_base(data.get("template_id") or "")
        try:
            extra = self._clean({k: data[k] for k in ("folder", "tags", "start_url", "color") if data.get(k)})
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        base.update(extra)
        mode = data.get("proxies_mode") or "none"
        proxies: List[str] = []
        if mode == "saved":
            proxies = [it["url"] for it in self._proxies.all() if it.get("status") != "error"]
            if not proxies:
                return _err("В списке прокси нет рабочих прокси")
        elif mode == "list":
            bad = []
            for line in str(data.get("proxies_text") or "").splitlines():
                if line.strip() and not line.strip().startswith("#"):
                    try:
                        proxies.append(parse_proxy(line, data.get("proxy_type") or "http").url())
                    except ValueError:
                        bad.append(line.strip())
            if bad:
                return _err("Не разобраны строки: " + "; ".join(bad[:5]))
            if not proxies:
                return _err("Вставьте прокси, по одному на строку")
        prefix = str(data.get("prefix") or "Профиль").strip()
        try:
            start = int(data.get("start") or len(self._profiles.all()) + 1)
        except (TypeError, ValueError):
            start = len(self._profiles.all()) + 1
        rows = [{"name": f"{prefix} {start + i}", **({"proxy": proxies[i % len(proxies)]} if proxies else {})}
                for i in range(count)]
        self._bulk_make(base, rows, os_choice, bool(data.get("os")))
        return _ok()

    def _bulk_make(self, base: Dict[str, Any], rows: List[Dict[str, Any]], os_choice: str, os_given: bool) -> None:
        """Create one profile per row (row values override the template) in a background thread."""
        count = len(rows)
        self._bulk_state.update(busy=True, done=0, total=count, message=f"Создаю профили: 0/{count}")

        def work():
            import random

            made = 0
            try:
                for row in rows:
                    d = copy.deepcopy(base)
                    cookie_text = row.pop("cookies", "")
                    d.update(row)
                    d["os"] = random.choice(OS_CHOICES) if os_choice == "mix" else (
                        os_choice if os_given else d.get("os", "windows"))
                    fp = fpconfig.normalize(d.get("fp"))
                    if fp["webgl_info"] == "manual":
                        try:
                            fpconfig.check_gpu(fp, d["os"])
                        except ValueError:
                            fp["webgl_info"] = "auto"  # the template's GPU does not exist on this OS
                    d["fp"] = fp
                    p = self._profiles.create(Profile(**d))
                    if p.proxy:
                        self._proxies.add(p.proxy)
                    if cookie_text:
                        try:
                            cookies.queue_import(p.cookies_import_path, cookies.parse_cookies(cookie_text))
                        except Exception as exc:  # noqa: BLE001  the profile is still useful without cookies
                            p.log_event("error", f"cookies не разобраны: {exc}")
                    made += 1
                    self._bulk_state.update(done=made, message=f"Создаю профили: {made}/{count}")
                self._bulk_state["message"] = f"Создано профилей: {made}"
            except Exception as exc:  # noqa: BLE001
                traceback.print_exc()
                self._bulk_state["message"] = f"Ошибка после {made} профилей: {exc}"[:200]
            finally:
                self._bulk_state["busy"] = False

        threading.Thread(target=work, daemon=True, name="bulk-create").start()

    # ------------------------------------------------------------ accounts import
    _ACCOUNT_FIELDS = ("login", "password", "totp", "proxy", "cookies", "name", "notes", "skip")

    def parse_accounts(self, text: str, template: str, sep: str = ":") -> Dict[str, Any]:
        """Lines like "login:password:totp:proxy" -> rows. The last field takes the rest of the line,
        so a proxy "host:port:user:pass" or a JSON cookie array can come last with ":" as separator."""
        fields = [f.strip().lower() for f in re.split(r"[;:|,\s]+", template or "") if f.strip()]
        bad = [f for f in fields if f not in self._ACCOUNT_FIELDS]
        if not fields or bad:
            return _err("Шаблон: поля " + ", ".join(self._ACCOUNT_FIELDS[:-1]) + " и skip, например login:password:proxy")
        sep = {"tab": "\t", "space": " "}.get(sep, sep) or ":"
        rows, errors = [], []
        for n, line in enumerate((text or "").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(sep, len(fields) - 1)
            row: Dict[str, Any] = {}
            for f, v in zip(fields, parts):
                if f != "skip" and v.strip():
                    row[f] = v.strip()
            try:
                if row.get("proxy"):
                    row["proxy"] = parse_proxy(row["proxy"]).url()
                if row.get("totp") and not totp.valid(row["totp"]):
                    raise ValueError("ключ 2FA не base32")
                if row.get("cookies"):
                    raw = row["cookies"]
                    if not raw.lstrip().startswith(("[", "{")):
                        raw = base64.b64decode(raw).decode("utf-8")  # base64 cookies, as some shops sell them
                    cookies.parse_cookies(raw)
                    row["cookies"] = raw
            except Exception as exc:  # noqa: BLE001
                errors.append(f"строка {n}: {exc}")
                continue
            rows.append(row)
        return _ok(rows=rows, errors=errors[:20], bad=len(errors))

    def import_accounts(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if self._bulk_state["busy"]:
            return _err("Профили уже создаются")
        res = self.parse_accounts(data.get("text", ""), data.get("template", ""), data.get("sep", ":"))
        if not res["ok"]:
            return res
        if not res["rows"]:
            return _err("Нет ни одной подходящей строки" + (f": {res['errors'][0]}" if res["errors"] else ""))
        if len(res["rows"]) > 1000:
            return _err("Не больше 1000 аккаунтов за раз")
        base = self._template_base(data.get("template_id") or "")
        base.pop("notes", None)
        try:
            base.update(self._clean({k: data[k] for k in ("folder", "tags", "status", "start_url") if data.get(k)}))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        prefix = str(data.get("prefix") or "Аккаунт").strip()
        rows = []
        for i, row in enumerate(res["rows"], 1):
            row = dict(row)
            row["name"] = (row.get("name") or row.get("login") or f"{prefix} {i}")[:80]
            rows.append(row)
        os_choice = data.get("os") or ""
        self._bulk_make(base, rows, os_choice or "windows", bool(os_choice))
        return _ok(count=len(rows), bad=res["bad"])

    # ------------------------------------------------------------ custom fields
    def _field_map(self) -> Dict[str, Dict[str, Any]]:
        return {f["id"]: f for f in self._settings.get("custom_fields") or []}

    def _clean_fields(self, values: Any) -> Dict[str, str]:
        """{field id: value} -> only known fields, values checked by the field type, empty ones dropped."""
        known = self._field_map()
        out: Dict[str, str] = {}
        for fid, v in (values or {}).items() if isinstance(values, dict) else []:
            f = known.get(fid)
            v = str(v if v is not None else "").strip()[:500]
            if not f or not v:
                continue
            if f["type"] == "number":
                n = v.replace(" ", "").replace("\u00a0", "").replace(",", ".")
                try:
                    float(n)
                except ValueError:
                    raise ValueError(f"Поле «{f['name']}»: нужно число") from None
                v = n
            elif f["type"] == "date":
                m = re.fullmatch(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", v)
                if m:
                    v = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v[:10]):
                    raise ValueError(f"Поле «{f['name']}»: нужна дата, например 2026-12-31")
                v = v[:10]
            elif f["type"] == "url" and "://" not in v:
                v = "https://" + v
            out[fid] = v
        return out

    def list_custom_fields(self) -> List[Dict[str, Any]]:
        return list(self._settings.get("custom_fields") or [])

    def save_custom_fields(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        out: List[Dict[str, Any]] = []
        names = set()
        for it in items or []:
            name = str(it.get("name") or "").strip()[:40]
            if not name:
                continue
            if name.lower() in names:
                return _err(f"Поле «{name}» указано дважды")
            names.add(name.lower())
            fid = str(it.get("id") or "")
            out.append({"id": fid if re.fullmatch(r"[0-9a-f]{6,12}", fid) else uuid_hex()[:8], "name": name,
                        "type": it.get("type") if it.get("type") in FIELD_TYPES else "text",
                        "table": bool(it.get("table", True))})
        if len(out) > 30:
            return _err("Не больше 30 полей")
        self._settings.set("custom_fields", out)
        return _ok(fields=out)

    def _fields_by_name(self, names: List[str]) -> Dict[str, str]:
        """Field ids for names (case-insensitive); missing text fields are created (import)."""
        fields = self.list_custom_fields()
        by = {f["name"].lower(): f["id"] for f in fields}
        new = [n for n in dict.fromkeys(names) if n.strip() and n.strip().lower()[:40] not in by]
        if new:
            res = self.save_custom_fields(fields + [{"name": n.strip(), "type": "text", "table": True} for n in new])
            if not res["ok"]:
                raise ValueError(res["error"])
            by = {f["name"].lower(): f["id"] for f in res["fields"]}
        return {n: by[n.strip().lower()[:40]] for n in names if n.strip()}

    # ------------------------------------------------------------ profile templates
    def list_templates(self) -> List[Dict[str, Any]]:
        return list(self._settings.get("templates") or [])

    def _find_template(self, key: str) -> Optional[Dict[str, Any]]:
        key = (key or "").removeprefix("tpl:")
        return next((t for t in self.list_templates() if t["id"] == key or t["name"].lower() == key.lower()), None)

    def save_template(self, name: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Save profile settings (the editor form, without the account and the proxy) as a template.
        A template with the same name is replaced."""
        name = str(name or "").strip()[:60]
        if not name:
            return _err("Введите название шаблона")
        try:
            d = self._clean({k: v for k, v in (data or {}).items() if k in TEMPLATE_KEYS})
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        tpls = self.list_templates()
        old = next((t for t in tpls if t["name"].lower() == name.lower()), None)
        if not old and len(tpls) >= 100:
            return _err("Не больше 100 шаблонов")
        tpl = {"id": old["id"] if old else uuid_hex(), "name": name, "data": d,
               "created": datetime.now().isoformat(timespec="seconds")}
        self._settings.set("templates", [t for t in tpls if t is not old] + [tpl])
        return _ok(template=tpl, replaced=bool(old))

    def template_from_profile(self, pid: str, name: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        return self.save_template(name, {k: copy.deepcopy(getattr(p, k)) for k in TEMPLATE_KEYS})

    def delete_template(self, tid: str) -> Dict[str, Any]:
        self._settings.set("templates", [t for t in self.list_templates() if t["id"] != tid])
        return _ok()

    def _template_base(self, key: str) -> Dict[str, Any]:
        """Settings to start new profiles from: a saved template ("tpl:<id>") or an existing profile's id."""
        if not key:
            return {}
        if key.startswith("tpl:"):
            tpl = self._find_template(key)
            return copy.deepcopy(tpl["data"]) if tpl else {}
        p = self._profiles.get(key)
        if not p:
            return {}
        base = {k: copy.deepcopy(getattr(p, k)) for k in TEMPLATE_KEYS}
        base.pop("status", None)  # an account's own state
        return base

    # ------------------------------------------------------------ import from tables / other antidetects
    def table_load(self, filename: str, b64: str) -> Dict[str, Any]:
        try:
            rows = importer.read_table(filename, base64.b64decode(b64))
        except Exception as exc:  # noqa: BLE001
            return _err(f"Не удалось прочитать файл: {str(exc)[:200]}")
        heads = importer.headers_of(rows)
        mapping = importer.guess_mapping(heads)
        fields = {f["name"].lower(): f["name"] for f in self.list_custom_fields()}
        for h in heads:  # columns named like an existing custom field go there
            if not mapping[h] and h.strip().lower() in fields:
                mapping[h] = "field:" + fields[h.strip().lower()]
        self._table = {"name": filename, "rows": rows}
        samples = {h: next((str(r.get(h)) for r in rows if r.get(h)), "")[:80] for h in heads}
        return _ok(name=filename, count=len(rows), headers=heads, mapping=mapping, samples=samples,
                   targets=importer.TARGETS)

    def table_preview(self, mapping: Dict[str, str], default_type: str = "http") -> Dict[str, Any]:
        if not self._table:
            return _err("Сначала выберите файл")
        good, errors = importer.convert(self._table["rows"], mapping or {}, default_type)
        keys = ("name", "login", "proxy", "os", "folder", "status")
        return _ok(count=len(good), bad=len(errors), errors=errors[:10],
                   unnamed=sum(1 for r in good if not r.get("name")),
                   sample=[{k: r.get(k, "") for k in keys} | {"cookies": bool(r.get("cookies")),
                                                               "fields": len(r.get("fields") or {})}
                           for r in good[:5]])

    def table_import(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if self._bulk_state["busy"]:
            return _err("Профили уже создаются")
        if not self._table:
            return _err("Сначала выберите файл")
        good, errors = importer.convert(self._table["rows"], data.get("mapping") or {},
                                        data.get("proxy_type") or "http")
        if not good:
            return _err("Нет ни одной подходящей строки" + (f": {errors[0]}" if errors else ""))
        try:
            ids = self._fields_by_name([n for r in good for n in (r.get("fields") or {})])
            base = self._template_base(data.get("template_id") or "")
            base.update(self._clean({k: data[k] for k in ("folder", "status", "tags") if data.get(k)}))
            # unknown statuses from the other browser become statuses here
            statuses = list(self._settings.get("statuses") or [])
            have = {s["name"].lower() for s in statuses}
            for r in good:
                st = str(r.get("status") or "").strip()[:30]
                if st and st.lower() not in have and len(statuses) < 30:
                    statuses.append({"name": st, "color": "#8b93a7"})
                    have.add(st.lower())
            self._settings.set("statuses", statuses)
            prefix = str(data.get("prefix") or "Профиль").strip()
            rows = []
            for i, r in enumerate(good, 1):
                cookie_text = r.pop("cookies", "")
                if r.get("fields"):
                    r["fields"] = {ids[n]: v for n, v in r["fields"].items() if n in ids}
                try:
                    row = self._clean(r)
                except ValueError as exc:
                    errors.append(f"«{r.get('name') or i}»: {exc}")
                    continue
                for k in ("status", "folder"):
                    if not row.get(k):
                        row.pop(k, None)  # keep the default from the dialog
                if base.get("tags") and row.get("tags"):
                    row["tags"] = list(dict.fromkeys(base["tags"] + row["tags"]))
                row["name"] = row.get("name") or f"{prefix} {i}"
                if cookie_text:
                    row["cookies"] = cookie_text
                rows.append(row)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        if not rows:
            return _err("Нет ни одной подходящей строки" + (f": {errors[0]}" if errors else ""))
        os_choice = data.get("os") or ""
        self._bulk_make(base, rows, os_choice or "windows", bool(os_choice))
        self._table = None
        return _ok(count=len(rows), bad=len(errors), errors=errors[:10])

    # ------------------------------------------------------------ schedule
    def list_tasks(self) -> List[Dict[str, Any]]:
        return list(self._settings.get("schedule") or [])

    def save_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        try:
            t = scheduler.normalize(task or {})
        except ValueError as exc:
            return _err(str(exc))
        with self._lock:
            tasks = [x for x in self.list_tasks() if x.get("id") != t["id"]]
            old = next((x for x in self.list_tasks() if x.get("id") == t["id"]), None)
            if old:
                t["last_run"], t["last_result"] = old.get("last_run", ""), old.get("last_result", "")
            tasks.append(t)
            tasks.sort(key=lambda x: x["time"])
            self._settings.set("schedule", tasks)
        return _ok(task=t)

    def delete_task(self, task_id: str) -> Dict[str, Any]:
        with self._lock:
            self._settings.set("schedule", [x for x in self.list_tasks() if x.get("id") != task_id])
        return _ok()

    def run_task_now(self, task_id: str) -> Dict[str, Any]:
        t = next((x for x in self.list_tasks() if x.get("id") == task_id), None)
        if not t:
            return _err("Задача не найдена")
        result = self._run_task(t)
        self._save_task_result(task_id, datetime.now().isoformat(timespec="seconds"), result)
        return _ok(result=result)

    def _task_ids(self, t: Dict[str, Any]) -> List[str]:
        profiles = self._profiles.all()
        if t["target"] == "folder":
            return [p.id for p in profiles if p.folder == t["folder"]]
        if t["target"] == "profiles":
            known = {p.id for p in profiles}
            return [i for i in t["ids"] if i in known]
        return [p.id for p in profiles]

    def _run_task(self, t: Dict[str, Any]) -> str:
        """Runs from the scheduler thread even while the app is locked with a password."""
        if self._sealed():
            return "пропущено: данные зашифрованы, приложение ждёт мастер-пароль"
        ids = self._task_ids(t)
        if not ids:
            return "нет профилей"
        prev = getattr(self._trusted, "ok", False)
        self._trusted.ok = True
        try:
            if t["action"] == "stop":
                self.stop(ids)
                return f"остановлено: {len(ids)}"
            res = {"start": lambda: self.launch(ids),
                   "script": lambda: self.run_script(ids, t["script"]),
                   "warmup": lambda: self.warmup_profiles(ids),
                   "scenario": lambda: self.run_scenario(ids, t.get("scenario", ""))}[t["action"]]()
            return f"профилей: {len(ids)}" if res.get("ok") else f"ошибка: {res.get('error')}"
        finally:
            self._trusted.ok = prev

    def _save_task_result(self, task_id: str, stamp: str, result: str) -> None:
        with self._lock:
            tasks = self.list_tasks()
            for x in tasks:
                if x.get("id") == task_id:
                    x["last_run"], x["last_result"] = stamp, result[:200]
                    self._bot.notify("task", f"🕒 Задача «{x.get('name', '')}»: {result}")
            self._settings.set("schedule", tasks)

    def open_check_sites(self, pid: str) -> Dict[str, Any]:
        urls = [u for u in self._settings.get("check_sites") or [] if u]
        if not urls:
            return _err("Список сайтов проверки пуст (Настройки)")
        if self._launcher.is_running(pid):
            self._command_async(pid, "open", urls=urls)
            return _ok(launched=False)
        res = self.launch([pid], urls=urls)
        return res if not res.get("ok") else _ok(launched=True)

    # ------------------------------------------------------------ proxies
    def test_proxy(self, text: str, default_type: str = "http") -> Dict[str, Any]:
        try:
            ip, cc, tz = check_proxy(parse_proxy(text, default_type))
            return _ok(ip=ip, country=cc, timezone=tz)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def check_profiles(self, ids: List[str]) -> Dict[str, Any]:
        for pid in ids:
            if p := self._profiles.get(pid):
                self._status[pid] = "проверка прокси…"
                self._pool.submit(self._check_profile, p.id)
        return _ok()

    def _check_profile(self, pid: str) -> None:
        p = self._profiles.get(pid)
        if not p:
            return
        try:
            q = netinfo.check_full(parse_proxy(p.proxy) if p.proxy else None)
            with self._lock:
                self._note_ip(p, q["ip"], q["country"])
            if not self._launcher.is_running(pid):
                kind = {"mobile": "мобильный", "residential": "резидентный", "datacenter": "серверный"}.get(q.get("kind", ""), "")
                extra = " · ".join(x for x in (f"{q['ms']} мс", kind, q.get("isp", ""),
                                               "в базах прокси" if q.get("flagged") else "") if x)
                self._status[pid] = f"прокси OK · {q['ip']} {q['country']} {q['timezone']} · {extra}".strip()
        except Exception as exc:  # noqa: BLE001
            if not self._launcher.is_running(pid):
                self._status[pid] = f"ошибка прокси: {exc}"[:160]

    def change_ip(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p or not p.change_ip_url:
            return _err("У профиля не задана ссылка смены IP (вкладка «Прокси»)")
        old = p.last_ip
        self._status[pid] = "смена IP…"

        def work():
            import time

            import requests

            try:
                r = requests.get(p.change_ip_url, timeout=30)
                r.raise_for_status()
                time.sleep(3)  # mobile proxies need a moment to reconnect
                self._check_profile(pid)
                fresh = self._profiles.get(pid)
                if fresh and not self._launcher.is_running(pid):
                    changed = fresh.last_ip and fresh.last_ip != old
                    self._status[pid] = (f"IP сменён: {old or '?'} → {fresh.last_ip}" if changed
                                        else self._status.get(pid, ""))
            except Exception as exc:  # noqa: BLE001
                self._status[pid] = f"ошибка смены IP: {exc}"[:160]

        self._pool.submit(work)
        return _ok()

    def list_proxies(self) -> List[Dict[str, Any]]:
        used: Dict[str, int] = {}
        for p in self._profiles.all():
            if p.proxy:
                used[p.proxy] = used.get(p.proxy, 0) + 1
        hide = self._settings.get("operator_mode") and not getattr(self._trusted, "ok", False)
        return [{**it, **(_proxy_info(it["url"]) or {}), "profiles": used.get(it["url"], 0),
                 **({"url": _hide_auth(it["url"])} if hide else {})}
                for it in self._proxies.all()]

    def import_proxies(self, text: str, default_type: str = "http",
                       create_profiles: bool = False, prefix: str = "Профиль") -> Dict[str, Any]:
        lines = [l.strip() for l in (text or "").splitlines() if l.strip() and not l.startswith("#")]
        urls, bad = [], []
        for l in lines:
            try:
                urls.append(parse_proxy(l, default_type).url())
            except ValueError:
                bad.append(l)
        if bad:
            return _err("Не разобраны строки: " + "; ".join(bad[:5]))
        for u in urls:
            self._proxies.add(u)
        if create_profiles:
            start = len(self._profiles.all()) + 1
            for i, u in enumerate(urls):
                self._profiles.create(Profile(name=f"{prefix or 'Профиль'} {start + i}", proxy=u))
        return _ok(count=len(urls))

    def check_proxies(self, ids: List[str]) -> Dict[str, Any]:
        items = {it["id"]: it for it in self._proxies.all()}
        for pid in ids:
            if pid in items:
                self._proxies.update(pid, status="checking")
                self._pool.submit(self._check_saved, items[pid])
        return _ok()

    def _check_saved(self, it: Dict[str, Any]) -> None:
        now = datetime.now().strftime("%H:%M")
        try:
            q = netinfo.check_full(parse_proxy(it["url"]))
            hist = ([q["ip"]] + [x for x in it.get("ips") or [] if x != q["ip"]])[:10]
            self._proxies.update(it["id"], ip=q["ip"], country=q["country"], timezone=q["timezone"], status="ok",
                                 checked=now, error="", ms=q["ms"], isp=q.get("isp", ""), kind=q.get("kind", ""),
                                 flagged=q.get("flagged", False), ips=hist, ok_count=int(it.get("ok_count") or 0) + 1)
        except Exception as exc:  # noqa: BLE001
            self._proxies.update(it["id"], status="error", error=str(exc)[:160], checked=now,
                                 fail_count=int(it.get("fail_count") or 0) + 1)

    def update_proxy(self, pid: str, text: str, default_type: str = "http") -> Dict[str, Any]:
        """Change a saved proxy; profiles that use it get the new one too."""
        try:
            info = parse_proxy(text, default_type if default_type in ("http", "socks5", "socks4") else "http")
        except ValueError as exc:
            return _err(str(exc))
        if not info:
            return _err("Введите прокси")
        new = info.url()
        with self._lock:
            items = self._proxies.all()
            cur = next((it for it in items if it["id"] == pid), None)
            if not cur:
                return _err("Прокси не найден")
            if any(it["url"] == new and it["id"] != pid for it in items):
                return _err("Такой прокси уже есть в списке")
            old = cur["url"]
            self._proxies.update(pid, url=new, status="", ip="", country="", timezone="", error="", checked="",
                                 ms=0, isp="", kind="", flagged=False)
            n = 0
            for p in self._profiles.all():
                if p.proxy == old:
                    p.proxy = new
                    self._profiles.save(p)
                    p.log_event("proxy", f"Прокси изменён на {info.host}:{info.port}")
                    n += 1
        return _ok(profiles=n)

    def delete_proxies(self, ids: List[str]) -> Dict[str, Any]:
        self._proxies.delete(ids)
        return _ok()

    # ------------------------------------------------------------ proxy sources (provider list URLs)
    def list_proxy_sources(self) -> List[Dict[str, Any]]:
        counts: Dict[str, int] = {}
        for it in self._proxies.all():
            if it.get("source"):
                counts[it["source"]] = counts.get(it["source"], 0) + 1
        return [{**s, "count": counts.get(s["id"], 0)} for s in self._settings.get("proxy_sources") or []]

    def save_proxy_source(self, data: Dict[str, Any]) -> Dict[str, Any]:
        url = str(data.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            return _err("Ссылка должна начинаться с http:// или https://")
        try:
            every = max(0, min(10080, int(data.get("every") or 0)))
        except (TypeError, ValueError):
            every = 0
        kind = data.get("type") if data.get("type") in ("http", "socks5", "socks4") else "http"
        with self._lock:
            items = list(self._settings.get("proxy_sources") or [])
            sid = str(data.get("id") or "")
            cur = next((s for s in items if s["id"] == sid), None)
            if cur is None:
                cur = {"id": uuid_hex(), "fetched": "", "error": ""}
                items.append(cur)
            cur.update(name=str(data.get("name") or "").strip()[:60] or url.split("/")[2], url=url, type=kind, every=every)
            self._settings.set("proxy_sources", items)
        return self.fetch_proxy_source(cur["id"])

    def delete_proxy_source(self, sid: str, remove_proxies: bool = False) -> Dict[str, Any]:
        with self._lock:
            self._settings.set("proxy_sources", [s for s in self._settings.get("proxy_sources") or [] if s["id"] != sid])
            if remove_proxies:
                used = {p.proxy for p in self._profiles.all()}
                self._proxies.delete([it["id"] for it in self._proxies.all()
                                      if it.get("source") == sid and it["url"] not in used])
        return _ok()

    def fetch_proxy_source(self, sid: str) -> Dict[str, Any]:
        src = next((s for s in self._settings.get("proxy_sources") or [] if s["id"] == sid), None)
        if not src:
            return _err("Источник не найден")
        import requests

        now = datetime.now().isoformat(timespec="minutes")
        try:
            r = requests.get(src["url"], timeout=25)
            r.raise_for_status()
            text = r.text
            if text.lstrip().startswith(("[", "{")):  # JSON list of strings or {"proxies": [...]}
                d = json.loads(text)
                d = (d.get("proxies") or d.get("data") or []) if isinstance(d, dict) else d
                text = "\n".join(x if isinstance(x, str) else str(x.get("proxy") or x.get("url") or "") for x in d)
            urls, bad = [], 0
            for line in re.split(r"[\r\n,]+", text):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                try:
                    urls.append(parse_proxy(line, src["type"]).url())
                except ValueError:
                    bad += 1
            if not urls:
                raise ValueError("в ответе нет ни одного прокси" + (f" (не разобрано строк: {bad})" if bad else ""))
            urls = urls[:5000]
            with self._lock:
                used = {p.proxy for p in self._profiles.all()}
                fresh = set(urls)
                self._proxies.delete([it["id"] for it in self._proxies.all()
                                      if it.get("source") == sid and it["url"] not in fresh and it["url"] not in used])
                for u in urls:
                    self._proxies.add(u, source=sid)
            self._update_source(sid, fetched=now, error="")
            return _ok(count=len(urls), bad=bad)
        except Exception as exc:  # noqa: BLE001
            self._update_source(sid, fetched=now, error=str(exc)[:160])
            return _err(f"Источник «{src['name']}»: {exc}"[:200])

    def _update_source(self, sid: str, **values: Any) -> None:
        with self._lock:
            items = list(self._settings.get("proxy_sources") or [])
            for s in items:
                if s["id"] == sid:
                    s.update(values)
            self._settings.set("proxy_sources", items)

    def _sources_loop(self) -> None:
        while True:
            time.sleep(60)
            for s in self._settings.get("proxy_sources") or []:
                if not s.get("every"):
                    continue
                try:
                    last = datetime.fromisoformat(s["fetched"]) if s.get("fetched") else None
                except ValueError:
                    last = None
                if last is None or (datetime.now() - last).total_seconds() >= s["every"] * 60:
                    try:
                        self.fetch_proxy_source(s["id"])
                    except Exception:  # noqa: BLE001
                        traceback.print_exc()

    # ------------------------------------------------------------ fingerprint self-check
    def fp_check(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        if (self._fpreports.get(pid) or {}).get("busy"):
            return _ok()
        self._fpreports[pid] = {"busy": True, "message": "запускаю профиль…" if not self._launcher.is_running(pid)
                                else "проверяю…"}
        was_running = self._launcher.is_running(pid)
        if not was_running:
            res = self.launch([pid])
            if not res.get("ok"):
                self._fpreports[pid] = {"busy": False, "error": res.get("error", "не удалось запустить")}
                return res
        self._pool.submit(self._fp_work, pid)
        return _ok()

    def _fp_work(self, pid: str) -> None:
        rep: Dict[str, Any] = {"busy": False}
        try:
            deadline = time.time() + 180
            s = None
            while time.time() < deadline:
                s = self._launcher.sessions.get(pid)
                if s and s.ready.wait(1):
                    break
                if pid not in self._launcher.sessions and not any(q == pid for q, _ in self._queue):
                    break
            s = self._launcher.session(pid)
            if not s or not s.ready.is_set():
                raise RuntimeError(self._status.get(pid) or "профиль не запустился")
            self._fpreports[pid] = {"busy": True, "message": "проверяю: IP, WebRTC, часовой пояс, отпечаток…"}
            fp = s.command("fpcheck", timeout=90)
            p = self._profiles.get(pid)
            ip = fp.get("ip") or ""
            g = netinfo.geo(ip) if ip else {"country": "", "timezone": ""}
            rows = netinfo.build_report(fp, p.os if p else "windows", p.last_ip if p and p.proxy else "",
                                        g["country"], g["timezone"],
                                        bool(p and (p.block_webrtc or fpconfig.normalize(p.fp).get("webrtc") == "off")))
            q = netinfo.ip_quality(ip) if ip else {}
            if q:
                kind = {"mobile": "мобильный", "residential": "резидентный", "datacenter": "серверный (хостинг)"}[q["kind"]]
                rows.insert(1, {"name": "Тип IP", "value": f"{kind} · {q.get('isp', '')}", "note":
                                "IP в базах прокси/VPN" if q.get("flagged") else
                                ("сайты часто строже к серверным IP" if q["kind"] == "datacenter" else ""),
                                "level": "warn" if q.get("flagged") or q["kind"] == "datacenter" else "ok"})
            sc = netinfo.score(rows)
            rep.update(rows=rows, score=sc, at=datetime.now().strftime("%d.%m %H:%M"), ua=fp.get("ua", ""))
            if p:
                bad = [r["name"] for r in rows if r["level"] == "fail"]
                p.log_event("check", f"Проверка отпечатка: {sc}/100" + (f", проблемы: {', '.join(bad)}" if bad else ""))
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            rep["error"] = str(exc)[:200]
        self._fpreports[pid] = rep

    def fp_report(self, pid: str) -> Dict[str, Any]:
        return dict(self._fpreports.get(pid) or {})

    def profile_extra(self, pid: str) -> Dict[str, Any]:
        """IP history and traffic for the profile drawer."""
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        s = self._launcher.session(pid)
        return _ok(ip_history=p.ip_history, traffic=netinfo.fmt_bytes(p.traffic),
                   traffic_last=netinfo.fmt_bytes(p.traffic_last),
                   traffic_now=netinfo.fmt_bytes(s.traffic) if s else "")

    # ------------------------------------------------------------ sync between PCs
    def cloud_settings(self) -> Dict[str, Any]:
        g = self._settings.get
        return {"kind": g("sync_kind") or "", "path": g("sync_path") or "", "user": g("sync_user") or "",
                "pass_set": bool(g("sync_pass")), "secret_set": bool(g("sync_secret")), "every": g("sync_every") or 0,
                "on_close": bool(g("sync_on_close")), "device": g("sync_device") or "", "last": g("sync_last") or "",
                **self._cloud}

    def cloud_save(self, data: Dict[str, Any]) -> Dict[str, Any]:
        kind = data.get("kind") or ""
        if kind not in ("", "folder", "webdav"):
            return _err("Неизвестный тип хранилища")
        upd: Dict[str, Any] = {"sync_kind": kind, "sync_path": str(data.get("path") or "").strip(),
                               "sync_user": str(data.get("user") or "").strip(),
                               "sync_on_close": bool(data.get("on_close", True))}
        try:
            upd["sync_every"] = max(0, min(1440, int(data.get("every") or 0)))
        except (TypeError, ValueError):
            upd["sync_every"] = 0
        if data.get("pass"):
            upd["sync_pass"] = str(data["pass"])
        if data.get("secret"):
            if len(str(data["secret"])) < 8:
                return _err("Ключ синхронизации: не короче 8 символов")
            upd["sync_secret"] = str(data["secret"])
        if data.get("device"):
            upd["sync_device"] = str(data["device"]).strip()[:40]
        if kind and not upd["sync_path"]:
            return _err("Укажите папку или адрес WebDAV")
        if kind == "folder" and not Path(upd["sync_path"]).expanduser().exists():
            return _err("Такой папки нет")
        if kind == "webdav" and not upd["sync_path"].startswith(("http://", "https://")):
            return _err("Адрес WebDAV должен начинаться с https://")
        if kind and not (upd.get("sync_secret") or self._settings.get("sync_secret")):
            return _err("Задайте ключ синхронизации: он шифрует профили в хранилище, на всех ПК одинаковый")
        self._settings.update(**upd)
        return _ok(cloud=self.cloud_settings())

    def cloud_sync_now(self) -> Dict[str, Any]:
        if not self._settings.get("sync_kind"):
            return _err("Сначала настройте синхронизацию")
        if self._cloud["busy"]:
            return _ok()
        self._cloud.update(busy=True, message="Подключаюсь к хранилищу…", error="")
        self._pool.submit(self._cloud_run)
        return _ok()

    def _cloud_syncer(self) -> "cloudsync.Syncer":
        return cloudsync.Syncer(self._settings, self._profiles, self._launcher.running_ids,
                                self._log, lambda m: self._cloud.update(message=m))

    def _cloud_run(self) -> None:
        with self._cloud_lock:
            self._cloud.update(busy=True, error="")
            try:
                st = self._cloud_syncer().run()
                self._cloud.update(stats=st, message=(f"Готово: отправлено {st['sent']}, получено {st['got']}"
                                                      + (f", удалено {st['deleted']}" if st["deleted"] else "")
                                                      + (f", запущенных пропущено {st['skipped']}" if st["skipped"] else "")))
                self._settings.set("sync_last", datetime.now().isoformat(timespec="seconds"))
            except Exception as exc:  # noqa: BLE001
                traceback.print_exc()
                self._cloud.update(error=str(exc)[:200], message="")
            finally:
                self._cloud["busy"] = False

    def _cloud_push_one(self, pid: str) -> None:
        if self._sealed():
            return
        with self._cloud_lock:
            try:
                self._cloud_syncer().push_one(pid)
            except Exception as exc:  # noqa: BLE001
                self._log(pid, "sync", f"Не удалось отправить в хранилище: {exc}"[:200])

    def _cloud_loop(self) -> None:
        while True:
            time.sleep(60)
            every = int(self._settings.get("sync_every") or 0)
            if not every or not self._settings.get("sync_kind") or self._sealed() or self._cloud["busy"]:
                continue
            last = self._settings.get("sync_last") or ""
            try:
                due = not last or (datetime.now() - datetime.fromisoformat(last)).total_seconds() >= every * 60
            except ValueError:
                due = True
            if due:
                self._cloud.update(busy=True, message="Синхронизация по расписанию…", error="")
                self._cloud_run()

    # ------------------------------------------------------------ team work
    def _team_on(self) -> bool:
        g = self._settings.get
        return bool(g("team_lock") and g("sync_kind") and g("sync_secret"))

    def _actor(self) -> str:
        user = (self._settings.get("team_user") or "").strip()
        device = (self._settings.get("sync_device") or "") if self._settings.get("sync_kind") else ""
        return " · ".join(x for x in (user, device) if x)

    def _team_acquire(self, pid: str) -> str:
        """Runs in the profile's thread before the browser starts: "" = go, else why not."""
        try:
            lock = self._locks.acquire(pid, self._settings.get("team_user") or "")
        except Exception as exc:  # noqa: BLE001  storage unreachable: work goes on, but say so
            self._log(pid, "sync", f"Не удалось отметить профиль как занятый в хранилище: {exc}"[:200])
            return ""
        if lock:
            who = lock.get("device", "?") + (f" ({lock['user']})" if lock.get("user") else "")
            since = (lock.get("since") or "")[11:16]
            return f"профиль уже открыт на {who}" + (f" с {since}" if since else "")
        self._held.add(pid)
        return ""

    def _team_release(self, pid: str) -> None:
        try:
            self._locks.release(pid)
        except Exception:  # noqa: BLE001  the mark goes stale by itself
            traceback.print_exc()

    def _team_loop(self) -> None:
        while True:
            time.sleep(60)
            held = [pid for pid in list(self._held) if self._launcher.is_running(pid)]
            if not held or not self._team_on():
                continue
            try:
                self._locks.refresh(held, self._settings.get("team_user") or "")
            except Exception:  # noqa: BLE001
                traceback.print_exc()

    def team_state(self) -> Dict[str, Any]:
        g = self._settings.get
        return _ok(sync=bool(g("sync_kind")), lock=bool(g("team_lock")), active=self._team_on(),
                   user=g("team_user") or "", device=g("sync_device") or "", held=len(self._held),
                   operator=bool(g("operator_mode")), operator_password=bool(g("operator_hash")))

    def team_save(self, data: Dict[str, Any]) -> Dict[str, Any]:
        upd: Dict[str, Any] = {}
        if "user" in data:
            upd["team_user"] = str(data["user"] or "").strip()[:40]
        if "lock" in data:
            upd["team_lock"] = bool(data["lock"])
        self._settings.update(**upd)
        storage_mod.ACTOR = self._actor()
        return self.team_state()

    def operator_state(self) -> Dict[str, Any]:
        return _ok(on=bool(self._settings.get("operator_mode")), password=bool(self._settings.get("operator_hash")))

    def operator_enter(self, password: str = "") -> Dict[str, Any]:
        """Switch to operator mode. The first time, the password given becomes the admin password."""
        stored = self._settings.get("operator_hash") or ""
        if not stored:
            if len(password or "") < 4:
                return _err("Задайте пароль администратора: не короче 4 символов")
            self._settings.set("operator_hash", secure.hash_password(password))
        self._settings.set("operator_mode", True)
        return self.operator_state()

    def operator_exit(self, password: str) -> Dict[str, Any]:
        stored = self._settings.get("operator_hash") or ""
        if stored and not secure.check_password(password or "", stored):
            return _err("Неверный пароль администратора")
        self._settings.set("operator_mode", False)
        return self.operator_state()

    def operator_password(self, old: str, new: str) -> Dict[str, Any]:
        stored = self._settings.get("operator_hash") or ""
        if stored and not secure.check_password(old or "", stored):
            return _err("Неверный текущий пароль администратора")
        if new and len(new) < 4:
            return _err("Пароль администратора: не короче 4 символов")
        self._settings.set("operator_hash", secure.hash_password(new) if new else "")
        return self.operator_state()

    # ------------------------------------------------------------ telegram
    def tg_status(self) -> Dict[str, Any]:
        st = self._bot.status()
        tok = self._settings.get("tg_token") or ""
        return {**st, "enabled": bool(self._settings.get("tg_enabled")), "token_set": bool(tok),
                "token_hint": (tok[:6] + "…" + tok[-4:]) if len(tok) > 12 else "",
                "code": self._settings.get("tg_code") or "", "notify": self._settings.get("tg_notify") or []}

    def tg_save(self, data: Dict[str, Any]) -> Dict[str, Any]:
        upd: Dict[str, Any] = {}
        if "token" in data and str(data["token"]).strip():
            tok = str(data["token"]).strip()
            if not re.fullmatch(r"\d{5,}:[\w-]{30,}", tok):
                return _err("Это не похоже на токен бота: его выдаёт @BotFather, вид 123456:ABC…")
            if tok != self._settings.get("tg_token"):
                upd.update(tg_token=tok, tg_chat="")
        if "enabled" in data:
            upd["tg_enabled"] = bool(data["enabled"])
        if "notify" in data:
            upd["tg_notify"] = [k for k in data["notify"] if k in ("error", "proxy", "task", "scenario")]
        if upd.get("tg_enabled") and not (upd.get("tg_token") or self._settings.get("tg_token")):
            return _err("Сначала вставьте токен бота")
        if not self._settings.get("tg_chat") and not self._settings.get("tg_code"):
            upd["tg_code"] = uuid_hex()[:6].upper()
        self._settings.update(**upd)
        self._bot.restart()
        return _ok(telegram=self.tg_status())

    def tg_unbind(self) -> Dict[str, Any]:
        self._settings.update(tg_chat="", tg_code=uuid_hex()[:6].upper())
        return _ok(telegram=self.tg_status())

    def tg_test(self) -> Dict[str, Any]:
        if not self._settings.get("tg_chat"):
            return _err("Чат ещё не привязан: отправьте боту /start с кодом")
        ok = self._bot.send("✅ RRK Browser: проверка связи")
        return _ok() if ok else _err(self._bot.error or "Не отправилось")

    def _tg_command(self, cmd: str, arg: str) -> Any:
        """Runs in the bot thread, also while the app is locked with a password."""
        if self._sealed():
            return "Данные зашифрованы мастер-паролем: откройте приложение и введите пароль"
        prev = getattr(self._trusted, "ok", False)
        self._trusted.ok = True
        try:
            return self._tg_do(cmd, arg)
        finally:
            self._trusted.ok = prev

    def _tg_do(self, cmd: str, arg: str) -> Any:
        allp = self._profiles.all()
        allp = sorted(allp, key=lambda p: p.num)

        def line(p: Profile) -> str:
            st = self._status.get(p.id, "")
            ip = f" · {p.last_ip} {p.last_country}".rstrip() if p.last_ip else ""
            return f"#{p.num} {p.name}{ip}" + (f"\n   {st}" if st and self._launcher.is_running(p.id) else "")

        def one() -> Profile:
            if not arg and len(allp) == 1:
                return allp[0]  # the only profile: no need to name it
            found = telegram.pick(allp, arg)
            if not found:
                head = f"Профиль «{arg}» не найден." if arg else f"Укажите профиль: /{cmd} {allp[0].num if allp else 1} или /{cmd} {allp[0].name if allp else 'имя'}"
                return_list = "\n".join(line(p) for p in allp[:40])
                raise ValueError(head + ("\n\n" + return_list if return_list else "\n\nПрофилей пока нет"))
            if len(found) > 1:
                raise ValueError("Подходит несколько:\n" + "\n".join(line(p) for p in found[:15]))
            return found[0]

        if cmd == "list":
            run = [p for p in allp if self._launcher.is_running(p.id)]
            head = f"Запущено {len(run)} из {len(allp)}"
            q = len(self._queue)
            return head + (f", в очереди {q}" if q else "") + ("\n\n" + "\n".join(line(p) for p in run) if run else "")
        if cmd == "find":
            found = telegram.pick(allp, arg) if arg else allp
            return "\n".join(line(p) for p in found[:40]) or "Ничего не найдено"
        if cmd == "run":
            p = one()
            res = self.launch([p.id])
            return f"▶️ {p.name}: " + ("в очереди" if res.get("queued") else "запускаю") if res.get("ok") else res.get("error")
        if cmd == "stop":
            p = one()
            self.stop([p.id])
            return f"⏹ {p.name}: останавливаю"
        if cmd == "stopall":
            n = len(self._launcher.running_ids())
            self.stop_all()
            return f"⏹ Останавливаю все: {n}"
        if cmd == "shot":
            p = one()
            s = self._launcher.session(p.id)
            if not s or not s.ready.is_set():
                return f"{p.name} не запущен"
            data, url = s.command("shot", timeout=40)
            return data, f"{p.name} · {url}"
        if cmd == "ip":
            p = one()
            self._check_profile(p.id)
            return f"{p.name}: {self._status.get(p.id, '')}"
        if cmd == "scn":
            sname, _, parg = arg.partition("|")
            scn = next((s for s in scenarios.list_all() if s["name"].lower() == sname.strip().lower()), None)
            if not scn:
                return "Сценарий не найден. Есть: " + ", ".join(s["name"] for s in scenarios.list_all())
            arg = parg.strip()
            p = one()
            res = self.run_scenario([p.id], scn["id"])
            return f"▶️ {p.name}: сценарий «{scn['name']}»" if res.get("ok") else res.get("error")
        return "Неизвестная команда. /help"

    # ------------------------------------------------------------ extensions
    def list_extensions(self) -> List[Dict[str, Any]]:
        return extensions.list_extensions(self._settings.get("disabled_extensions"))

    def add_extension_data(self, filename: str, b64: str) -> Dict[str, Any]:
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / (Path(filename).name or "extension.xpi")
                f.write_bytes(base64.b64decode(b64))
                extensions.install(f)
            return _ok()
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def pick_extensions(self) -> Dict[str, Any]:
        try:
            files = self._dialog_many(file_types=("Расширения Firefox (*.xpi;*.zip)", "Все файлы (*.*)"))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        if not files:
            return _ok(cancelled=True)
        done, errors = [], []
        for f in files:
            try:
                extensions.install(Path(f))
                done.append(Path(f).name)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{Path(f).name}: {exc}")
        return {"ok": not errors or bool(done), "names": done, "errors": errors, "error": "; ".join(errors)}

    def toggle_extension(self, ext_id: str) -> Dict[str, Any]:
        disabled = list(self._settings.get("disabled_extensions"))
        if ext_id in disabled:
            disabled.remove(ext_id)
        else:
            disabled.append(ext_id)
        self._settings.set("disabled_extensions", disabled)
        return _ok()

    def remove_extension(self, ext_id: str) -> Dict[str, Any]:
        extensions.remove(ext_id)
        return _ok()

    def open_extensions_dir(self) -> Dict[str, Any]:
        return self._open_path(paths.EXTENSIONS_DIR)

    # ------------------------------------------------------------ folders
    def set_folder(self, ids: List[str], folder: str) -> Dict[str, Any]:
        folder = str(folder or "").strip()[:60]
        with self._lock:
            for pid in ids:
                if p := self._profiles.get(pid):
                    p.folder = folder
                    self._profiles.save(p)
        return _ok(count=len(ids))

    def rename_folder(self, old: str, new: str) -> Dict[str, Any]:
        new = str(new or "").strip()[:60]
        with self._lock:
            for p in self._profiles.all():
                if p.folder == old:
                    p.folder = new
                    self._profiles.save(p)
        return _ok()

    # ------------------------------------------------------------ settings
    def get_settings(self) -> Dict[str, Any]:
        s = {k: self._settings.get(k) for k in USER_SETTINGS}
        api = self._localapi
        return {**s, "api_token": self._settings.get("api_token"),
                "api_running": bool(api and api.running), "api_error": api.error if api else "",
                "password_set": bool(self._settings.get("password_hash")),
                "encryption": secure.AVAILABLE, "last_backup": self._settings.get("last_backup"),
                "backups": backup.list_backups(), "data_dir": str(paths.DATA_DIR),
                "scripts_dir": str(paths.SCRIPTS_DIR), "update": self._updater.status(),
                "search_engines": list(SEARCH_ENGINES), "statuses": self._settings.get("statuses"),
                "trash": ProfileStore.list_trash(), "telegram": self.tg_status(),
                "master_encrypt": bool(self._settings.get("master_encrypt")), "master_supported": secure.master_supported(),
                "cloud": self.cloud_settings(), "custom_fields": self.list_custom_fields(),
                "templates": self.list_templates(), "team": self.team_state(),
                **({"api_token": "", "telegram": {}} if self._settings.get("operator_mode")
                   and not getattr(self._trusted, "ok", False) else {})}

    def set_settings(self, data: Dict[str, Any]) -> Dict[str, Any]:
        clean: Dict[str, Any] = {}
        for k, v in (data or {}).items():
            kind = USER_SETTINGS.get(k)
            if kind is None:
                continue
            if kind is list:
                v = [str(x).strip() for x in (v if isinstance(v, list) else str(v).splitlines()) if str(x).strip()]
                v = [x if "://" in x else "https://" + x for x in v][:20]
            elif kind is str:
                v = str(v)
                if k == "search_engine" and v not in SEARCH_ENGINES:
                    return _err("Неизвестный поисковик")
                if k == "default_start_url":
                    v = v.strip()
                    if v and v != "about:blank" and "://" not in v:
                        v = "https://" + v
            elif kind is int:
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    return _err(f"Неверное число: {k}")
            else:
                v = bool(v)
            clean[k] = v
        if "api_port" in clean and not 1024 <= clean["api_port"] <= 65535:
            return _err("Порт API должен быть от 1024 до 65535")
        if "backup_keep" in clean:
            clean["backup_keep"] = max(1, min(50, clean["backup_keep"]))
        for k, lo, hi in (("trash_days", 1, 90), ("max_running", 0, 200), ("sync_delay_max", 0, 10000)):
            if k in clean:
                clean[k] = max(lo, min(hi, clean[k]))
        if "theme" in clean and clean["theme"] not in ("dark", "light", "system"):
            clean["theme"] = "dark"
        if "language" in clean and clean["language"] not in ("ru", "en"):
            clean["language"] = "ru"
        api_changed = any(k in clean and clean[k] != self._settings.get(k) for k in ("api_enabled", "api_port"))
        self._settings.update(**clean)
        if "search_engine" in clean:
            self._setup.search_engine = clean["search_engine"]
            if self._setup.ready:
                try:
                    apply_search_engine(clean["search_engine"])
                except Exception as exc:  # noqa: BLE001
                    return _err(f"Не удалось сменить поисковик: {exc}")
        if api_changed:
            err = self._restart_localapi()
            if err:
                return _err(err)
        return _ok(settings=self.get_settings())

    def regenerate_api_token(self) -> Dict[str, Any]:
        import uuid

        self._settings.set("api_token", uuid.uuid4().hex)
        self._restart_localapi()
        return _ok(token=self._settings.get("api_token"))

    def _restart_localapi(self) -> str:
        if self._localapi:
            self._localapi.stop()
            self._localapi = None
        if not self._settings.get("api_enabled"):
            return ""
        srv = LocalApiServer(self, int(self._settings.get("api_port")), self._settings.get("api_token"))
        try:
            srv.start()
        except RuntimeError as exc:
            return str(exc)
        self._localapi = srv
        return ""

    # ------------------------------------------------------------ backups
    def backup_now(self) -> Dict[str, Any]:
        if self._backup_state["busy"]:
            return _err("Бэкап уже создаётся")
        self._backup_state.update(busy=True, message="Создаю бэкап…")

        def work():
            try:
                r = self._backup.backup_now()
                self._backup_state["message"] = f"Бэкап создан: {r['name']} ({r['size'] / 1048576:.1f} МБ)"
            except Exception as exc:  # noqa: BLE001
                traceback.print_exc()
                self._backup_state["message"] = f"Ошибка бэкапа: {exc}"[:200]
            finally:
                self._backup_state["busy"] = False

        threading.Thread(target=work, daemon=True, name="backup").start()
        return _ok()

    def list_backups(self) -> List[Dict[str, Any]]:
        return backup.list_backups()

    def restore_backup(self, name: str) -> Dict[str, Any]:
        try:
            r = backup.restore_backup(name, self._profiles, self._proxies, self._launcher.is_running)
            return _ok(**r)
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            return _err(str(exc))

    def delete_backup(self, name: str) -> Dict[str, Any]:
        try:
            backup.delete_backup(name)
            return _ok()
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def open_backups_dir(self) -> Dict[str, Any]:
        return self._open_path(paths.BACKUPS_DIR)

    # ------------------------------------------------------------ logs
    def read_log(self, max_lines: int = 400) -> Dict[str, Any]:
        f = paths.LOG_FILE
        if not f.exists():
            return _ok(text="", path=str(f))
        with open(f, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - 256 * 1024))
            text = fh.read().decode("utf-8", errors="replace")
        lines = text.splitlines()[-int(max_lines):]
        return _ok(text="\n".join(lines), path=str(f), size=size)

    def clear_log(self) -> Dict[str, Any]:
        try:
            with open(paths.LOG_FILE, "w", encoding="utf-8"):
                pass
            return _ok()
        except OSError as exc:
            return _err(str(exc))

    # ------------------------------------------------------------ updates
    def check_updates(self) -> Dict[str, Any]:
        return _ok(update=self._updater.check())

    def install_update(self) -> Dict[str, Any]:
        try:
            self._updater.download_and_run(self._quit_for_update)
            return _ok()
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def open_url(self, url: str) -> Dict[str, Any]:
        if not str(url).startswith(("https://", "http://")):
            return _err("Неверная ссылка")
        import webbrowser

        webbrowser.open(url)
        return _ok()

    def _quit_for_update(self) -> None:
        self._force_quit = True
        self.shutdown()
        if self._window is not None:
            self._window.destroy()
        else:
            os._exit(0)

    # ------------------------------------------------------------ helpers for the local REST API
    def _api_profile(self, pid: str) -> Optional[Dict[str, Any]]:
        p = self._profiles.get(pid)
        if not p:
            return None
        j = self._profile_json(p)
        for k in ("proxy", "change_ip_url", "password", "totp"):
            j.pop(k, None)
        return j

    def _api_profiles(self) -> List[Dict[str, Any]]:
        return [self._api_profile(p.id) for p in self._profiles.all()]

    def _api_status(self) -> Dict[str, Any]:
        return {"version": __version__, "browser": self._setup.status(),
                "running": self._launcher.running_ids(), "profiles": len(self._profiles.all())}

    def _api_start(self, pid: str, headless: bool, script: str, urls: List[str], wait: bool) -> Dict[str, Any]:
        if script:
            try:
                scripts._path(script)
            except Exception as exc:  # noqa: BLE001
                return _err(str(exc))
        if self._launcher.is_running(pid):
            return _err("Профиль уже запущен")
        res = self.launch([pid], script=script, urls=list(urls), headless=headless)
        if not res.get("ok") or not res.get("count"):
            return res if not res.get("ok") else _err("Не удалось запустить")
        s = self._launcher.session(pid)
        if wait and s:
            s.ready.wait(180)
            if s.error or not s.is_alive():
                return _err(s.error or self._status.get(pid, "Профиль закрылся"))
        return _ok(profile=self._api_profile(pid))

    def _api_command(self, pid: str, name: str, /, timeout: Optional[float] = 120, **kw: Any) -> Dict[str, Any]:
        s = self._launcher.session(pid)
        if not s:
            return _err("Профиль не запущен")
        if not s.ready.wait(180):
            return _err("Профиль ещё запускается")
        try:
            return _ok(result=s.command(name, timeout=timeout, **kw))
        except Exception as exc:  # noqa: BLE001
            return _err(f"{type(exc).__name__}: {exc}")

    def _api_cookies(self, pid: str) -> Dict[str, Any]:
        if self._launcher.is_running(pid):
            return self._api_command(pid, "cookies")
        p = self._profiles.get(pid)
        return _ok(result=cookies.export_cookies(p.browser_dir))


for _name, _fn in list(vars(Api).items()):
    if callable(_fn) and not _name.startswith("_") and _name not in UNLOCKED_METHODS:
        setattr(Api, _name, _guard(_fn))

__all__ = ["Api", "profile_from_dict"]
