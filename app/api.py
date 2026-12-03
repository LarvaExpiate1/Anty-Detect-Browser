"""Python side of the UI: every public method is callable from JS as
`await pywebview.api.<method>(...)` and returns plain JSON data."""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import tempfile
import threading
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import __version__, cookies, extensions, paths
from .launcher import Launcher
from .proxy import check_proxy, parse_proxy
from .setup import BrowserSetup
from .storage import COLORS, OS_CHOICES, Profile, ProfileStore, ProxyStore, Settings, profile_from_dict

EDITABLE = {"name", "os", "proxy", "change_ip_url", "start_url", "notes", "tags", "color", "pinned",
            "locale", "geoip", "block_webrtc", "block_images", "restore_tabs", "use_extensions", "economy"}
STATE_KEYS = ("state", "status_text", "running", "last_ip", "last_country", "launches", "last_launch")


def _ok(**data: Any) -> Dict[str, Any]:
    return {"ok": True, **data}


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


class Api:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._window = None                     # set by main.py (for native file dialogs)
        self._profiles = ProfileStore()
        self._proxies = ProxyStore()
        self._settings = Settings()
        self._status: Dict[str, str] = {}
        self._launcher = Launcher(self._on_status, self._on_exit)
        self._setup = BrowserSetup()
        self._setup.start()

    # ------------------------------------------------------------ callbacks
    def _on_status(self, pid: str, st: str) -> None:
        self._status[pid] = st

    def _on_exit(self, pid: str, tabs: List[str]) -> None:
        with self._lock:
            p = self._profiles.get(pid)
            if p and tabs and p.restore_tabs:
                p.saved_tabs = tabs[:30]
                self._profiles.save(p)

    # ------------------------------------------------------------ app
    def app_info(self) -> Dict[str, Any]:
        return {"version": __version__, "os_choices": OS_CHOICES, "colors": COLORS,
                "data_dir": str(paths.DATA_DIR), "native": self._window is not None}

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

    # ------------------------------------------------------------ profiles: queries
    def _profile_json(self, p: Profile) -> Dict[str, Any]:
        d = asdict(p)
        running = self._launcher.is_running(p.id)
        st = self._status.get(p.id, "")
        d.update(proxy_info=_proxy_info(p.proxy), running=running, tabs=len(p.saved_tabs),
                 state=("running" if running and st.startswith("работает") else
                        "starting" if running else
                        "error" if st.startswith("ошибка") else
                        "checking" if st.startswith(("проверка", "смена IP")) else "idle"),
                 status_text=st)
        d.pop("saved_tabs")
        return d

    def list_profiles(self) -> List[Dict[str, Any]]:
        return [self._profile_json(p) for p in self._profiles.all()]

    def get_state(self) -> Dict[str, Any]:
        """Cheap 1-second poll: everything comes from memory, no disk access."""
        out = {}
        for p in self._profiles.all():
            j = self._profile_json(p)
            out[p.id] = {k: j[k] for k in STATE_KEYS}
        return {"profiles": out, "setup": self._setup.status()}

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
        if d.get("os") and d["os"] not in OS_CHOICES:
            raise ValueError("Неизвестная ОС")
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
            if not d.get("name"):
                return _err("Введите название профиля")
            p = self._profiles.create(Profile(**d))
            if p.proxy:
                self._proxies.add(p.proxy)
            return _ok(profile=self._profile_json(p))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def update_profile(self, pid: str, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            with self._lock:
                p = self._profiles.get(pid)
                if not p:
                    return _err("Профиль не найден")
                d = self._clean(data)
                running = self._launcher.is_running(pid)
                if running and set(d) - {"name", "notes", "tags", "color", "pinned"}:
                    if any(getattr(p, k) != v for k, v in d.items()
                           if k not in {"name", "notes", "tags", "color", "pinned"}):
                        return _err("Профиль запущен: остановите его, чтобы менять прокси и отпечаток")
                if "name" in d and not d["name"]:
                    return _err("Введите название профиля")
                old_os = p.os
                for k, v in d.items():
                    setattr(p, k, v)
                if p.os != old_os:
                    p.regenerate_fingerprint()
                self._profiles.save(p)
                if p.proxy:
                    self._proxies.add(p.proxy)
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
                self._profiles.delete(p)
                self._status.pop(pid, None)
                n += 1
        return _ok(count=n)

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
        return _ok(count=len(parsed), live=live)

    def export_cookies(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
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
    def launch(self, ids: List[str]) -> Dict[str, Any]:
        if not self._setup.ready:
            return _err("Браузер ещё готовится: " + self._setup.message)
        addons = extensions.enabled_dirs(self._settings.get("disabled_extensions"))
        n = 0
        for pid in ids:
            p = self._profiles.get(pid)
            if p and self._launcher.launch(p, addons if p.use_extensions else []):
                self._status[pid] = "запуск…"
                p.launches += 1
                p.last_launch = datetime.now().isoformat(timespec="seconds")
                self._profiles.save(p)
                n += 1
        return _ok(count=n)

    def stop(self, ids: List[str]) -> Dict[str, Any]:
        for pid in ids:
            self._launcher.stop(pid)
        return _ok()

    def stop_all(self) -> Dict[str, Any]:
        self._launcher.stop_all()
        return _ok()

    def running_count(self) -> int:
        return len(self._launcher.running_ids())

    def shutdown(self) -> None:
        self._launcher.stop_all()
        for s in list(self._launcher.sessions.values()):
            s.join(timeout=6)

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
                threading.Thread(target=self._check_profile, args=(p.id,), daemon=True).start()
        return _ok()

    def _check_profile(self, pid: str) -> None:
        p = self._profiles.get(pid)
        if not p:
            return
        try:
            ip, cc, tz = check_proxy(parse_proxy(p.proxy) if p.proxy else None)
            p.last_ip, p.last_country = ip, cc
            self._profiles.save(p)
            if not self._launcher.is_running(pid):
                self._status[pid] = f"прокси OK · {ip} {cc} {tz}".strip()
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

        threading.Thread(target=work, daemon=True).start()
        return _ok()

    def list_proxies(self) -> List[Dict[str, Any]]:
        used: Dict[str, int] = {}
        for p in self._profiles.all():
            if p.proxy:
                used[p.proxy] = used.get(p.proxy, 0) + 1
        return [{**it, **(_proxy_info(it["url"]) or {}), "profiles": used.get(it["url"], 0)}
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
                threading.Thread(target=self._check_saved, args=(items[pid],), daemon=True).start()
        return _ok()

    def _check_saved(self, it: Dict[str, Any]) -> None:
        now = datetime.now().strftime("%H:%M")
        try:
            ip, cc, tz = check_proxy(parse_proxy(it["url"]))
            self._proxies.update(it["id"], ip=ip, country=cc, timezone=tz, status="ok", checked=now, error="")
        except Exception as exc:  # noqa: BLE001
            self._proxies.update(it["id"], status="error", error=str(exc)[:160], checked=now)

    def delete_proxies(self, ids: List[str]) -> Dict[str, Any]:
        self._proxies.delete(ids)
        return _ok()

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


__all__ = ["Api", "profile_from_dict"]
