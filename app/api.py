"""Python side of the UI: every public method is callable from JS as
`await pywebview.api.<method>(...)` and returns plain JSON data."""
from __future__ import annotations

import os
import subprocess
import sys
import threading
from dataclasses import asdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from . import __version__
from .launcher import Launcher
from .proxy import check_proxy, parse_proxy
from .storage import OS_CHOICES, Profile, ProfileStore, ProxyStore

EDITABLE = {"name", "os", "proxy", "start_url", "notes", "tags", "locale",
            "geoip", "block_webrtc", "block_images"}


def _ok(**data: Any) -> Dict[str, Any]:
    return {"ok": True, **data}


def _err(msg: str) -> Dict[str, Any]:
    return {"ok": False, "error": msg}


class Api:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.profiles = ProfileStore()
        self.proxies = ProxyStore()
        self.status: Dict[str, str] = {}
        self.launcher = Launcher(self._on_status)

    def _on_status(self, pid: str, st: str) -> None:
        self.status[pid] = st

    # ------------------------------------------------------------ queries
    def app_info(self) -> Dict[str, Any]:
        return {"version": __version__, "os_choices": OS_CHOICES}

    def _profile_json(self, p: Profile) -> Dict[str, Any]:
        d = asdict(p)
        proxy = None
        if p.proxy:
            try:
                px = parse_proxy(p.proxy)
                proxy = {"scheme": px.scheme, "host": px.host, "port": px.port, "auth": px.has_auth}
            except ValueError:
                proxy = {"scheme": "?", "host": p.proxy, "port": 0, "auth": False}
        running = self.launcher.is_running(p.id)
        st = self.status.get(p.id, "")
        d.update(proxy_info=proxy, running=running,
                 state=("running" if running and st == "работает" else
                        "starting" if running else
                        "error" if st.startswith("ошибка") else
                        "checking" if st.startswith("проверка") else "idle"),
                 status_text=st)
        return d

    def list_profiles(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [self._profile_json(p) for p in self.profiles.all()]

    def get_state(self) -> Dict[str, Any]:
        """Cheap poll for live status of every profile."""
        with self._lock:
            out = {}
            for p in self.profiles.all():
                j = self._profile_json(p)
                out[p.id] = {k: j[k] for k in ("state", "status_text", "running", "last_ip", "last_country")}
            return out

    def fingerprint(self, pid: str) -> Dict[str, Any]:
        p = self.profiles.get(pid)
        return p.fingerprint_info() if p else {"error": "профиль не найден"}

    # ------------------------------------------------------------ profiles
    def _clean(self, data: Dict[str, Any]) -> Dict[str, Any]:
        d = {k: v for k, v in (data or {}).items() if k in EDITABLE}
        if "name" in d:
            d["name"] = str(d["name"]).strip()
        if "tags" in d:
            tags = d["tags"]
            if isinstance(tags, str):
                tags = tags.split(",")
            d["tags"] = [t.strip() for t in tags if str(t).strip()]
        if d.get("proxy"):
            d["proxy"] = parse_proxy(d["proxy"], data.get("proxy_type") or "http").url()
        if d.get("os") and d["os"] not in OS_CHOICES:
            raise ValueError("Неизвестная ОС")
        return d

    def create_profile(self, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            d = self._clean(data)
            if not d.get("name"):
                return _err("Введите название профиля")
            with self._lock:
                p = self.profiles.create(Profile(**d))
                if p.proxy:
                    self.proxies.add(p.proxy)
            return _ok(profile=self._profile_json(p))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def update_profile(self, pid: str, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            with self._lock:
                p = self.profiles.get(pid)
                if not p:
                    return _err("Профиль не найден")
                if self.launcher.is_running(pid):
                    return _err("Сначала остановите профиль")
                d = self._clean(data)
                if "name" in d and not d["name"]:
                    return _err("Введите название профиля")
                old_os = p.os
                for k, v in d.items():
                    setattr(p, k, v)
                self.profiles.save(p)
                if p.os != old_os:
                    p.regenerate_fingerprint()
                if p.proxy:
                    self.proxies.add(p.proxy)
            return _ok(profile=self._profile_json(p))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def delete_profiles(self, ids: List[str]) -> Dict[str, Any]:
        n = 0
        with self._lock:
            for pid in ids:
                p = self.profiles.get(pid)
                if p and not self.launcher.is_running(pid):
                    self.profiles.delete(p)
                    self.status.pop(pid, None)
                    n += 1
        return _ok(count=n)

    def clone_profiles(self, ids: List[str]) -> Dict[str, Any]:
        with self._lock:
            for pid in ids:
                if p := self.profiles.get(pid):
                    self.profiles.clone(p)
        return _ok()

    def regenerate_fingerprints(self, ids: List[str]) -> Dict[str, Any]:
        n = 0
        with self._lock:
            for pid in ids:
                p = self.profiles.get(pid)
                if p and not self.launcher.is_running(pid):
                    p.regenerate_fingerprint()
                    n += 1
        return _ok(count=n)

    def open_folder(self, pid: str) -> Dict[str, Any]:
        p = self.profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        path = str(p.dir)
        try:
            if sys.platform == "win32":
                os.startfile(path)  # noqa: S606
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
            return _ok()
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    # ------------------------------------------------------------ browser
    def launch(self, ids: List[str]) -> Dict[str, Any]:
        n = 0
        for pid in ids:
            p = self.profiles.get(pid)
            if p and self.launcher.launch(p):
                self.status[pid] = "запуск…"
                n += 1
        return _ok(count=n)

    def stop(self, ids: List[str]) -> Dict[str, Any]:
        for pid in ids:
            self.launcher.stop(pid)
        return _ok()

    def running_count(self) -> int:
        return sum(self.launcher.is_running(p) for p in list(self.launcher.sessions))

    def shutdown(self) -> None:
        self.launcher.stop_all()
        for s in list(self.launcher.sessions.values()):
            s.join(timeout=5)

    # ------------------------------------------------------------ proxies
    def test_proxy(self, text: str, default_type: str = "http") -> Dict[str, Any]:
        """Check a proxy string typed in a form (blocking; pywebview runs it in a thread)."""
        try:
            px = parse_proxy(text, default_type)
            if not px:
                px = None
            ip, cc, tz = check_proxy(px)
            return _ok(ip=ip, country=cc, timezone=tz)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def check_profiles(self, ids: List[str]) -> Dict[str, Any]:
        for pid in ids:
            p = self.profiles.get(pid)
            if not p:
                continue
            self.status[pid] = "проверка прокси…"
            threading.Thread(target=self._check_profile, args=(p,), daemon=True).start()
        return _ok()

    def _check_profile(self, p: Profile) -> None:
        try:
            ip, cc, tz = check_proxy(parse_proxy(p.proxy) if p.proxy else None)
            with self._lock:
                fresh = self.profiles.get(p.id)
                if fresh:
                    fresh.last_ip, fresh.last_country = ip, cc
                    self.profiles.save(fresh)
            self.status[p.id] = f"прокси OK · {ip} {cc} {tz}".strip()
        except Exception as exc:  # noqa: BLE001
            self.status[p.id] = f"ошибка прокси: {exc}"[:160]

    def list_proxies(self) -> List[Dict[str, Any]]:
        used: Dict[str, int] = {}
        for p in self.profiles.all():
            if p.proxy:
                used[p.proxy] = used.get(p.proxy, 0) + 1
        out = []
        for it in self.proxies.all():
            try:
                px = parse_proxy(it["url"])
                info = {"scheme": px.scheme, "host": px.host, "port": px.port, "auth": px.has_auth}
            except ValueError:
                info = {"scheme": "?", "host": it["url"], "port": 0, "auth": False}
            out.append({**it, **info, "profiles": used.get(it["url"], 0)})
        return out

    def import_proxies(self, text: str, default_type: str = "http",
                       create_profiles: bool = False, prefix: str = "Профиль") -> Dict[str, Any]:
        lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
        urls, bad = [], []
        for l in lines:
            try:
                urls.append(parse_proxy(l, default_type).url())
            except ValueError:
                bad.append(l)
        if bad:
            return _err("Не разобраны строки: " + "; ".join(bad[:5]))
        with self._lock:
            for u in urls:
                self.proxies.add(u)
            if create_profiles:
                start = len(self.profiles.all()) + 1
                for i, u in enumerate(urls):
                    self.profiles.create(Profile(name=f"{prefix or 'Профиль'} {start + i}", proxy=u))
        return _ok(count=len(urls))

    def check_proxies(self, ids: List[str]) -> Dict[str, Any]:
        items = {it["id"]: it for it in self.proxies.all()}
        for pid in ids:
            if pid in items:
                self.proxies.update(pid, status="checking")
                threading.Thread(target=self._check_saved, args=(items[pid],), daemon=True).start()
        return _ok()

    def _check_saved(self, it: Dict[str, Any]) -> None:
        now = datetime.now().strftime("%H:%M")
        try:
            ip, cc, tz = check_proxy(parse_proxy(it["url"]))
            with self._lock:
                self.proxies.update(it["id"], ip=ip, country=cc, timezone=tz, status="ok", checked=now)
        except Exception as exc:  # noqa: BLE001
            with self._lock:
                self.proxies.update(it["id"], status="error", error=str(exc)[:160], checked=now)

    def delete_proxies(self, ids: List[str]) -> Dict[str, Any]:
        with self._lock:
            self.proxies.delete(ids)
        return _ok()
