"""Extensions, settings, backups, logs, updates and helpers for the local REST API."""
from __future__ import annotations

from .common import (
    SEARCH_ENGINES,
    USER_SETTINGS,
    Any,
    Dict,
    List,
    LocalApiServer,
    Optional,
    Path,
    ProfileStore,
    __version__,
    _err,
    _ok,
    apply_search_engine,
    backup,
    base64,
    cookies,
    extensions,
    os,
    paths,
    scripts,
    secure,
    tempfile,
    threading,
    traceback,
)


class SystemMixin:
    """Part of Api (see app/api.py): attributes that are not API methods start with \"_\"."""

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
