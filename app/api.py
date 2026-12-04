"""Python side of the UI: every public method is callable from JS as
`await pywebview.api.<method>(...)` and returns plain JSON data.

The methods live in app/apimix/, one mixin per area; this file holds the constructor, the
callbacks from the browser sessions and the _guard wrapping of every public method."""
from __future__ import annotations

from .apimix.automation import AutomationMixin
from .apimix.browser import BrowserMixin
from .apimix.common import (
    COLORS,
    OS_CHOICES,
    UNLOCKED_METHODS,
    Any,
    BrowserSetup,
    Dict,
    Launcher,
    List,
    LocalApiServer,
    Optional,
    Path,
    Profile,
    ProfileStore,
    ProxyStore,
    Settings,
    ThreadPoolExecutor,
    Tuple,
    Updater,
    __version__,
    _err,
    _ok,
    _operator_refuses,
    _proxy_info,
    backup,
    cloudsync,
    datetime,
    functools,
    inspect,
    netinfo,
    os,
    paths,
    profile_from_dict,
    scheduler,
    scripts,
    secure,
    stats,
    storage_mod,
    subprocess,
    sys,
    telegram,
    threading,
    time,
    traceback,
    windows,
)
from .apimix.profiles import ProfilesMixin
from .apimix.proxies import ProxiesMixin
from .apimix.system import SystemMixin
from .apimix.team import TeamMixin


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


class Api(ProfilesMixin, BrowserMixin, AutomationMixin, ProxiesMixin, TeamMixin, SystemMixin):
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
        self._stats = stats.DailyStats(statuses=lambda: self._settings.get("statuses") or [])
        storage_mod.EVENT_HOOK = self._stats.record
        if not self._stats.built:  # first start with counters: count once from the journals
            threading.Thread(target=lambda: self._stats.rebuild(self._profiles.all()), daemon=True,
                             name="stats-build").start()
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
        threading.Thread(target=self._rent_loop, daemon=True, name="proxy-rent").start()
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
                "language": self._settings.get("language") or "ru", "windows_layout": windows.SUPPORTED,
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


# every public method, wherever it is defined, is wrapped once (inherited ones on Api itself)
_seen: set = set()
for _cls in Api.__mro__[:-1]:
    for _name, _fn in list(vars(_cls).items()):
        if _name in _seen or _name.startswith("_") or not callable(_fn):
            continue
        _seen.add(_name)
        if _name not in UNLOCKED_METHODS:
            setattr(Api, _name, _guard(_fn))

__all__ = ["Api", "profile_from_dict"]
