"""Profile sync between PCs through a shared folder (network drive, Dropbox/Яндекс Диск folder)
or a WebDAV server (Nextcloud, Яндекс Диск, Synology...).

Storage layout:  <root>/anty-sync/manifest.json   {"salt", "check", "profiles": {id: {...}}}
                 <root>/anty-sync/<id>.bin        encrypted zip of the profile (settings, fingerprint,
                                                  cookies and the browser data, without caches)

Every bundle is encrypted with AES-256-GCM under a key derived from the sync passphrase, so the
storage provider sees nothing. Newest change wins; a profile running on this PC is not touched.
"""
from __future__ import annotations

import base64
import json
import platform
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import quote

import requests

from . import secure
from .storage import Profile, ProfileStore

DIR = "anty-sync"
CHECK = b"anty-sync-v1"


class SyncError(Exception):
    pass


# ------------------------------------------------------------------ backends
class FolderBackend:
    def __init__(self, path: str):
        if not path:
            raise SyncError("Не указана папка синхронизации")
        self.root = Path(path).expanduser() / DIR
        if not self.root.parent.exists():
            raise SyncError(f"Папка не найдена: {path}")
        self.root.mkdir(exist_ok=True)

    def get(self, name: str) -> Optional[bytes]:
        f = self.root / name
        return f.read_bytes() if f.exists() else None

    def put(self, name: str, data: bytes) -> None:
        tmp = self.root / (name + ".part")
        tmp.write_bytes(data)
        tmp.replace(self.root / name)

    def delete(self, name: str) -> None:
        (self.root / name).unlink(missing_ok=True)


class WebDavBackend:
    def __init__(self, url: str, user: str = "", password: str = ""):
        if not url.startswith(("http://", "https://")):
            raise SyncError("Адрес WebDAV должен начинаться с https://")
        self.base = url.rstrip("/") + "/" + DIR + "/"
        self.s = requests.Session()
        if user:
            self.s.auth = (user, password)
        r = self.s.request("MKCOL", self.base, timeout=30)
        if r.status_code in (401, 403):
            raise SyncError("WebDAV: неверный логин или пароль")
        if r.status_code not in (201, 405, 301, 302):  # 405: already exists
            raise SyncError(f"WebDAV: не удалось создать папку ({r.status_code})")

    def _url(self, name: str) -> str:
        return self.base + quote(name)

    def get(self, name: str) -> Optional[bytes]:
        r = self.s.get(self._url(name), timeout=300)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.content

    def put(self, name: str, data: bytes) -> None:
        r = self.s.put(self._url(name), data=data, timeout=600)
        if r.status_code not in (200, 201, 204):
            raise SyncError(f"WebDAV: не удалось записать {name} ({r.status_code})")

    def delete(self, name: str) -> None:
        r = self.s.delete(self._url(name), timeout=60)
        if r.status_code not in (200, 204, 404):
            raise SyncError(f"WebDAV: не удалось удалить {name} ({r.status_code})")


def backend(settings) -> Any:
    kind = settings.get("sync_kind")
    if kind == "folder":
        return FolderBackend(settings.get("sync_path") or "")
    if kind == "webdav":
        return WebDavBackend(settings.get("sync_path") or "", settings.get("sync_user") or "",
                             settings.get("sync_pass") or "")
    raise SyncError("Синхронизация не настроена")


def device_name(settings) -> str:
    name = settings.get("sync_device")
    if not name:
        name = f"{platform.node() or 'PC'}-{uuid.uuid4().hex[:4]}"
        settings.set("sync_device", name)
    return name


def open_store(settings, be, create: bool = False) -> "tuple[Dict[str, Any], bytes]":
    """Read the manifest and derive the key. With create=True a missing manifest is written."""
    secret = settings.get("sync_secret") or ""
    if len(secret) < 8:
        raise SyncError("Задайте ключ синхронизации: не короче 8 символов, одинаковый на всех ПК")
    raw = be.get("manifest.json")
    if raw is None:
        salt = secure.new_salt()
        key = secure.derive_key(secret, salt)
        man = {"version": 1, "salt": salt, "check": base64.b64encode(secure.encrypt_bytes(CHECK, key)).decode(),
               "profiles": {}}
        if create:
            be.put("manifest.json", json.dumps(man, ensure_ascii=False, indent=1).encode("utf-8"))
        return man, key
    man = json.loads(raw.decode("utf-8"))
    key = secure.derive_key(secret, man["salt"])
    try:
        ok = secure.decrypt_bytes(base64.b64decode(man["check"]), key) == CHECK
    except Exception:  # noqa: BLE001
        ok = False
    if not ok:
        raise SyncError("Ключ синхронизации не совпадает с тем, что задан на другом ПК")
    return man, key


# ------------------------------------------------------------------ "in use" locks between PCs
class Locks:
    """A profile opened on one PC is marked in the shared storage (lock-<id>.bin, encrypted), so
    another PC of the team does not open it at the same time. The mark is refreshed every minute
    while the window is open and counts as stale after TTL seconds (a PC that crashed or went offline)."""

    TTL = 300

    def __init__(self, settings):
        self.settings = settings
        self._cache: Dict[str, bytes] = {}

    def _key(self, be) -> bytes:
        tag = f"{self.settings.get('sync_kind')}|{self.settings.get('sync_path')}|{self.settings.get('sync_secret')}"
        if tag not in self._cache:
            self._cache = {tag: open_store(self.settings, be, create=True)[1]}
        return self._cache[tag]

    def _read(self, be, key: bytes, pid: str) -> Optional[Dict[str, Any]]:
        blob = be.get(f"lock-{pid}.bin")
        if not blob:
            return None
        try:
            return json.loads(secure.decrypt_bytes(blob, key, b"lock:" + pid.encode()).decode("utf-8"))
        except Exception:  # noqa: BLE001  unreadable: treat as free
            return None

    @staticmethod
    def _fresh(lock: Dict[str, Any]) -> bool:
        try:
            return (datetime.now() - datetime.fromisoformat(lock["seen"])).total_seconds() < Locks.TTL
        except (KeyError, ValueError):
            return False

    def holder(self, pid: str) -> Optional[Dict[str, Any]]:
        """Who has the profile open on another PC right now (None: nobody)."""
        be = backend(self.settings)
        lock = self._read(be, self._key(be), pid)
        if lock and lock.get("device") != device_name(self.settings) and self._fresh(lock):
            return lock
        return None

    def acquire(self, pid: str, user: str = "") -> Optional[Dict[str, Any]]:
        """Take the profile. Returns the other PC's lock if it is busy there, else None."""
        be = backend(self.settings)
        key = self._key(be)
        lock = self._read(be, key, pid)
        me = device_name(self.settings)
        if lock and lock.get("device") != me and self._fresh(lock):
            return lock
        now = datetime.now().isoformat(timespec="seconds")
        since = lock["since"] if lock and lock.get("device") == me and self._fresh(lock) else now
        self._write(be, key, pid, {"device": me, "user": user, "since": since, "seen": now})
        return None

    def _write(self, be, key: bytes, pid: str, lock: Dict[str, Any]) -> None:
        be.put(f"lock-{pid}.bin", secure.encrypt_bytes(json.dumps(lock).encode("utf-8"), key, b"lock:" + pid.encode()))

    def refresh(self, pids: List[str], user: str = "") -> None:
        for pid in pids:
            self.acquire(pid, user)

    def release(self, pid: str) -> None:
        be = backend(self.settings)
        key = self._key(be)
        lock = self._read(be, key, pid)
        if lock and lock.get("device") == device_name(self.settings):
            be.delete(f"lock-{pid}.bin")


# ------------------------------------------------------------------ the sync itself
class Syncer:
    def __init__(self, settings, profiles: ProfileStore, running: Callable[[], List[str]],
                 log: Callable[[str, str, str], None], progress: Callable[[str], None]):
        self.settings = settings
        self.profiles = profiles
        self.running = running
        self.log = log            # (pid, kind, text) -> profile journal
        self.progress = progress  # status line in the UI

    # ---- manifest
    def _open(self, be) -> Dict[str, Any]:
        man, self._key = open_store(self.settings, be)
        return man

    def _save_manifest(self, be, man: Dict[str, Any]) -> None:
        be.put("manifest.json", json.dumps(man, ensure_ascii=False, indent=1).encode("utf-8"))

    # ---- bundles
    def _push(self, be, man: Dict[str, Any], p: Profile, device: str) -> None:
        self.progress(f"Отправляю «{p.name}»…")
        with tempfile.TemporaryDirectory() as tmp:
            z = Path(tmp) / "p.zip"
            self.profiles.export_zip(p, z)
            data = secure.encrypt_bytes(z.read_bytes(), self._key, p.id.encode())
        be.put(f"{p.id}.bin", data)
        rev = int((man["profiles"].get(p.id) or {}).get("rev") or 0) + 1
        man["profiles"][p.id] = {"name": p.name, "rev": rev, "modified": p.modified, "device": device,
                                 "size": len(data), "at": datetime.now().isoformat(timespec="seconds")}
        p.sync_rev, p.sync_at = rev, p.modified
        self.profiles.save(p, touch=False)
        self.log(p.id, "sync", f"Отправлен в хранилище (версия {rev})")

    def _pull(self, be, pid: str, meta: Dict[str, Any]) -> None:
        self.progress(f"Получаю «{meta.get('name', pid)}»…")
        blob = be.get(f"{pid}.bin")
        if blob is None:
            raise SyncError(f"В хранилище нет файла профиля «{meta.get('name', pid)}»")
        try:
            data = secure.decrypt_bytes(blob, self._key, pid.encode())
        except Exception as exc:  # noqa: BLE001
            raise SyncError(f"Файл профиля «{meta.get('name', pid)}» повреждён") from exc
        with tempfile.TemporaryDirectory() as tmp:
            z = Path(tmp) / "p.zip"
            z.write_bytes(data)
            p = self.profiles.replace_from_zip(z, pid)
        p.sync_rev = int(meta.get("rev") or 0)
        p.modified = p.sync_at = meta.get("modified") or p.modified
        self.profiles.save(p, touch=False)
        self.log(pid, "sync", f"Получен из хранилища (версия {p.sync_rev}, с {meta.get('device', '?')})")

    # ---- full pass
    def run(self) -> Dict[str, int]:
        be = backend(self.settings)
        man = self._open(be)
        device = device_name(self.settings)
        running = set(self.running())
        stats = {"sent": 0, "got": 0, "deleted": 0, "skipped": 0}
        remote = man["profiles"]

        # deletions made here
        deleted = list(self.settings.get("sync_deleted") or [])
        for pid in deleted:
            if pid in remote and not remote[pid].get("deleted"):
                remote[pid] = {**remote[pid], "deleted": True, "device": device,
                               "at": datetime.now().isoformat(timespec="seconds")}
                be.delete(f"{pid}.bin")
                stats["deleted"] += 1
        self.settings.set("sync_deleted", [])

        local = {p.id: p for p in self.profiles.all()}
        for pid, p in local.items():
            r = remote.get(pid)
            if pid in running:
                stats["skipped"] += 1
                continue
            if r and r.get("deleted"):
                if p.sync_rev:  # was synced, then deleted on another PC
                    self.profiles.trash(p)
                    stats["deleted"] += 1
                    continue
                r = None  # a new local profile with the same id: push it
            local_changed = not p.sync_rev or (p.modified or "") > (p.sync_at or "")
            remote_changed = bool(r) and int(r.get("rev") or 0) > p.sync_rev
            if remote_changed and local_changed:
                # changed on both PCs: the newest change wins, the other is noted in the journal
                if (r.get("modified") or "") > (p.modified or ""):
                    self.log(pid, "sync", f"Изменён и здесь, и на {r.get('device')}: взята более новая версия оттуда")
                    self._pull(be, pid, r)
                    stats["got"] += 1
                else:
                    self.log(pid, "sync", f"Изменён и здесь, и на {r.get('device')}: здесь новее, отправляю")
                    self._push(be, man, p, device)
                    stats["sent"] += 1
            elif remote_changed:
                self._pull(be, pid, r)
                stats["got"] += 1
            elif local_changed or not r:
                self._push(be, man, p, device)
                stats["sent"] += 1
            self._save_manifest(be, man)

        for pid, r in remote.items():
            if pid not in local and not r.get("deleted"):
                self._pull(be, pid, r)
                stats["got"] += 1
        self._save_manifest(be, man)
        return stats

    def push_one(self, pid: str) -> None:
        """After a profile window is closed: send just this one (if it changed)."""
        p = self.profiles.get(pid)
        if not p:
            return
        be = backend(self.settings)
        man = self._open(be)
        r = man["profiles"].get(pid)
        if r and int(r.get("rev") or 0) > p.sync_rev:
            return  # changed elsewhere too: leave it to a full sync
        self._push(be, man, p, device_name(self.settings))
        self._save_manifest(be, man)

