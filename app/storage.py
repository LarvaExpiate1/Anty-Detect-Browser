"""Profiles on disk (profiles/<id>/profile.json, fingerprint.json, browser/), cached in memory."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading
import uuid
import zipfile
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import paths, secure

OS_CHOICES = ["windows", "macos", "linux"]
COLORS = ["", "#6b7bff", "#2fcf7a", "#ffb547", "#ff5d6c", "#b06cff", "#40beff", "#ff7ac6"]
# Firefox cache folders: not worth exporting
SECRET_FIELDS = ("proxy", "change_ip_url", "password", "totp")   # encrypted on disk (see secure.py)
DEFAULT_STATUSES = [{"name": "Новый", "color": "#40beff"}, {"name": "Прогрет", "color": "#2fcf7a"},
                    {"name": "В работе", "color": "#ffb547"}, {"name": "Бан", "color": "#ff5d6c"}]
JOURNAL_MAX = 500
_SKIP_EXPORT = {"cache2", "startupCache", "thumbnails", "crashes", "minidumps", "shader-cache",
                "safebrowsing", "datareporting", "saved-telemetry-pings",
                # Chromium profiles (engine "chromium"): caches that rebuild themselves
                "Cache", "Code Cache", "GPUCache", "GrShaderCache", "GraphiteDawnCache", "ShaderCache", "DawnCache",
                "DawnGraphiteCache", "CacheStorage", "ScriptCache", "Crashpad", "Safe Browsing", "component_crx_cache",
                "optimization_guide_model_store", "OptimizationHints", "segmentation_platform", "BrowserMetrics",
                "extensions_crx_cache", "Subresource Filter", "OnDeviceHeadSuggestModel"}
_SKIP_FILES = ("parent.lock", "lock", ".parentlock", "SingletonLock", "SingletonSocket", "SingletonCookie",
               "LOCK", "thumb.part")


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _write_json(path: Path, data: Any, indent: Optional[int] = 2) -> None:
    """Atomic write: a crash mid-save never leaves a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
    os.replace(tmp, path)


# who is working on this PC ("Анна · Office-PC"): written into journal entries in a team
ACTOR = ""
EVENT_HOOK = None   # callable(profile_id, entry): counts journal entries for the overview (stats.DailyStats)

@dataclass
class Profile:
    name: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    num: int = 0                 # permanent number shown in the list (#12), used by the Telegram bot
    os: str = "windows"
    engine: str = "camoufox"     # camoufox (Firefox, masking in the engine) | chromium (installed Chrome/Edge)
    proxy: str = ""              # socks5://user:pass@1.2.3.4:1080 (empty = direct)
    change_ip_url: str = ""      # mobile proxies: URL that rotates the exit IP
    start_url: str = ""
    notes: str = ""
    tags: List[str] = field(default_factory=list)
    folder: str = ""
    status: str = ""             # one of settings["statuses"] names
    login: str = ""              # account data for the site this profile is for
    password: str = ""
    totp: str = ""               # 2FA secret (base32 or otpauth://)
    color: str = ""
    pinned: bool = False
    locale: str = ""             # empty = from the proxy IP
    geoip: bool = True
    block_webrtc: bool = False
    block_images: bool = False
    restore_tabs: bool = True
    use_extensions: bool = True
    economy: bool = False        # fewer content processes, smaller caches
    fp: Dict[str, Any] = field(default_factory=dict)   # fingerprint switches, see fpconfig.py
    saved_tabs: List[str] = field(default_factory=list)
    launches: int = 0
    last_launch: str = ""
    last_ip: str = ""
    last_country: str = ""
    ip_history: List[Dict[str, Any]] = field(default_factory=list)   # [{ip, cc, at}], newest first
    traffic: int = 0             # bytes received over all launches (approximate)
    traffic_last: int = 0        # bytes received in the last launch
    modified: str = ""           # last change (settings or browser data), for sync between PCs
    sync_rev: int = 0            # revision in the sync storage this copy is based on (0: never synced)
    sync_at: str = ""            # "modified" at the moment of the last sync
    fields: Dict[str, str] = field(default_factory=dict)   # custom fields: {field id: value}
    rotation: str = ""           # proxy rotation: "" (off) | "launch" (every launch) | "hours"
    rotation_hours: int = 24
    rotation_pool: str = ""      # "" = all saved proxies, "src:<id>" = from a proxy source
    rotation_country: str = ""   # only proxies of this country (2 letters), "" = any
    rotated_at: str = ""
    created: str = field(default_factory=_now)

    # ---- paths ----
    @property
    def dir(self) -> Path:
        return paths.PROFILES_DIR / self.id

    @property
    def browser_dir(self) -> Path:
        return self.dir / "browser"

    @property
    def fingerprint_path(self) -> Path:
        return self.dir / "fingerprint.json"

    @property
    def cookies_import_path(self) -> Path:
        return self.dir / "cookies_import.json"

    @property
    def thumb_path(self) -> Path:
        return self.dir / "thumb.jpg"

    @property
    def journal_path(self) -> Path:
        return self.dir / "journal.jsonl"

    def log_event(self, kind: str, text: str, **extra: Any) -> None:  # noqa: D401
        """Per-profile activity journal (launches, IPs, edits, errors), newest last.
        `extra`: small machine-readable values for statistics (e.g. bytes=...)."""
        if ACTOR and "by" not in extra:
            extra["by"] = ACTOR
        entry = {"t": _now(), "kind": kind, "text": text[:300], **extra}
        line = json.dumps(entry, ensure_ascii=False)
        if EVENT_HOOK is not None:
            try:
                EVENT_HOOK(self.id, entry)
            except Exception:  # noqa: BLE001  statistics must never break the journal
                pass
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            with open(self.journal_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
            if self.journal_path.stat().st_size > 400_000:  # keep the last JOURNAL_MAX entries
                lines = self.journal_path.read_text(encoding="utf-8").splitlines()[-JOURNAL_MAX:]
                self.journal_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        except OSError:
            pass

    def journal(self, limit: int = 300) -> List[Dict[str, Any]]:
        """Newest first. Reads only the end of the file: entries are short (~150 bytes)."""
        try:
            with open(self.journal_path, "rb") as f:
                f.seek(0, 2)
                size = f.tell()
                chunk = min(size, limit * 600)
                f.seek(size - chunk)
                data = f.read().decode("utf-8", errors="replace")
        except OSError:
            return []
        lines = data.splitlines()
        if chunk < size and lines:
            lines = lines[1:]  # the first line is probably cut
        lines = lines[-limit:]
        out = []
        for line in reversed(lines):
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
        return out

    # ---- fingerprint ----
    def load_fingerprint(self) -> Dict[str, Any]:
        if not self.fingerprint_path.exists():
            self.regenerate_fingerprint()
        return json.loads(self.fingerprint_path.read_text(encoding="utf-8"))

    def regenerate_fingerprint(self) -> None:
        from .setup import import_camoufox

        import_camoufox()
        from camoufox.fingerprints import generate_fingerprint

        from .fpconfig import normalize, screen_constraint

        screen = screen_constraint(normalize(self.fp))
        try:
            data = generate_fingerprint(os=self.os, screen=screen) if screen else generate_fingerprint(os=self.os)
        except Exception as exc:  # noqa: BLE001
            if not screen:
                raise
            raise ValueError(f"Для {self.os} нет реальных отпечатков с экраном "
                             f"{self.fp.get('screen_value')}: выберите другой размер ({exc})") from None
        _write_json(self.fingerprint_path, data, indent=None)

    def fingerprint_info(self) -> Dict[str, Any]:
        try:
            fp = self.load_fingerprint()
        except Exception as exc:  # noqa: BLE001
            return {"error": str(exc)}
        nav, scr = fp.get("navigator", {}), fp.get("screen", {})
        gpu = fp.get("gpu") or fp.get("webgl") or {}
        num = lambda v: v if isinstance(v, (int, float)) and not isinstance(v, bool) else None  # noqa: E731
        return {
            "userAgent": nav.get("userAgent", ""),
            "platform": nav.get("platform", ""),
            "screen": f"{scr.get('width')}×{scr.get('height')}",
            "cores": num(nav.get("hardwareConcurrency")),
            "memory": num(nav.get("deviceMemory")),
            "gpu": gpu.get("renderer") or gpu.get("unmaskedRenderer") or "",
            "fonts": len(fp.get("allFonts") or []),
        }


_FIELDS = {f.name for f in fields(Profile)}


def profile_from_dict(data: Dict[str, Any]) -> Profile:
    return Profile(**{k: v for k, v in data.items() if k in _FIELDS})


def _to_disk(profile: Profile) -> Dict[str, Any]:
    d = asdict(profile)
    for k in SECRET_FIELDS:
        d[k] = secure.protect(d[k])
    return d


def read_profile_json(path: Path) -> Profile:
    data = json.loads(path.read_text(encoding="utf-8"))
    for k in SECRET_FIELDS:
        if isinstance(data.get(k), str):
            data[k] = secure.unprotect(data[k])
    return profile_from_dict(data)


def skip_in_archive(rel: Path) -> bool:
    """Caches and lock files are not worth exporting or backing up."""
    return any(part in _SKIP_EXPORT for part in rel.parts) or rel.name in _SKIP_FILES


class ProfileStore:
    """All profiles are read once and kept in memory; every change is written through."""

    def __init__(self, root: Optional[Path] = None):
        self.root = root or paths.PROFILES_DIR
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._cache: Dict[str, Profile] = {}
        for p in sorted(x for x in self.root.glob("*/profile.json") if not x.parent.name.startswith(".")):
            self.load(p.parent.name)
        self._ensure_nums()

    def next_num(self) -> int:
        with self._lock:
            return max((p.num for p in self._cache.values()), default=0) + 1

    def _ensure_nums(self) -> None:
        """Give every profile a unique number (profiles from older versions have none)."""
        with self._lock:
            seen, fix = set(), []
            for p in sorted(self._cache.values(), key=lambda pr: (pr.created, pr.name)):
                if p.num <= 0 or p.num in seen:
                    fix.append(p)
                else:
                    seen.add(p.num)
            n = max(seen, default=0)
            for p in fix:
                n += 1
                p.num = n
                self.save(p, touch=False)

    def load(self, pid: str) -> Optional[Profile]:
        """(Re)read one profile from disk, e.g. after restoring it from a backup."""
        path = self.root / pid / "profile.json"
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            pr = read_profile_json(path)
        except Exception:  # noqa: BLE001  (skip a broken profile)
            return None
        pr.id = pid
        with self._lock:
            self._cache[pid] = pr
        if (secure.AVAILABLE or secure.master_active()) and any(
                raw.get(k) and not str(raw[k]).startswith((secure.PREFIX, secure.MK_PREFIX)) for k in SECRET_FIELDS):
            self.save(pr)  # saved by an older version: encrypt the proxy now
        return pr

    def reload(self) -> None:
        """Re-read every profile (e.g. after the master password unsealed the secrets)."""
        for p in sorted(x for x in self.root.glob("*/profile.json") if not x.parent.name.startswith(".")):
            self.load(p.parent.name)

    def resave_all(self) -> None:
        """Write every profile again, so secrets are encrypted with the current key."""
        for p in self.all():
            self.save(p, touch=False)

    def folders(self) -> List[str]:
        return sorted({p.folder for p in self.all() if p.folder}, key=str.lower)

    def all(self) -> List[Profile]:
        with self._lock:
            return sorted(self._cache.values(), key=lambda pr: (pr.created, pr.name))

    def get(self, pid: str) -> Optional[Profile]:
        return self._cache.get(pid)

    def save(self, profile: Profile, touch: bool = True) -> None:
        with self._lock:
            if touch:
                profile.modified = datetime.now().isoformat(timespec="microseconds")
            self._cache[profile.id] = profile
            _write_json(profile.dir / "profile.json", _to_disk(profile))

    def create(self, profile: Profile) -> Profile:
        profile.num = self.next_num()
        profile.regenerate_fingerprint()
        self.save(profile)
        return profile

    def delete(self, profile: Profile) -> None:
        with self._lock:
            self._cache.pop(profile.id, None)
        shutil.rmtree(profile.dir, ignore_errors=True)

    # ---- trash: deleted profiles are kept for a while ----
    def trash(self, profile: Profile, trash_dir: Optional[Path] = None) -> None:
        trash_dir = trash_dir or paths.TRASH_DIR
        trash_dir.mkdir(parents=True, exist_ok=True)
        profile.log_event("trash", "Перемещён в корзину")
        dest = trash_dir / f"{profile.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        with self._lock:
            shutil.move(str(profile.dir), str(dest))
            self._cache.pop(profile.id, None)

    @staticmethod
    def list_trash(trash_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
        trash_dir = trash_dir or paths.TRASH_DIR
        out = []
        for d in sorted(trash_dir.glob("*_*"), reverse=True) if trash_dir.exists() else []:
            try:
                p = read_profile_json(d / "profile.json")
                deleted = datetime.strptime(d.name.rsplit("_", 1)[1], "%Y%m%d%H%M%S")
            except Exception:  # noqa: BLE001
                continue
            out.append({"key": d.name, "id": p.id, "name": p.name, "folder": p.folder, "os": p.os,
                        "deleted": deleted.isoformat(timespec="seconds")})
        return out

    def restore_trash(self, key: str, trash_dir: Optional[Path] = None) -> Profile:
        trash_dir = trash_dir or paths.TRASH_DIR
        src = trash_dir / key
        if "/" in key or "\\" in key or not (src / "profile.json").exists():
            raise ValueError("Нет такого профиля в корзине")
        pid = key.rsplit("_", 1)[0]
        if self.get(pid) or (self.root / pid).exists():
            pid = uuid.uuid4().hex[:12]
        shutil.move(str(src), str(self.root / pid))
        p = self.load(pid)
        if p is None:
            raise ValueError("Профиль повреждён")
        if p.num <= 0 or any(q.num == p.num and q.id != p.id for q in self.all()):
            p.num = self.next_num()
            self.save(p, touch=False)
        if p.id != pid:
            p.id = pid
            self.save(p)
        p.log_event("restore", "Восстановлен из корзины")
        return p

    @staticmethod
    def purge_trash(days: int, keys: Optional[List[str]] = None, trash_dir: Optional[Path] = None) -> int:
        """Delete trashed profiles older than `days` (or exactly `keys`)."""
        trash_dir = trash_dir or paths.TRASH_DIR
        n = 0
        now = datetime.now()
        for d in list(trash_dir.glob("*_*")) if trash_dir.exists() else []:
            try:
                deleted = datetime.strptime(d.name.rsplit("_", 1)[1], "%Y%m%d%H%M%S")
            except ValueError:
                continue
            if (keys is not None and d.name in keys) or (keys is None and (now - deleted).days >= days):
                shutil.rmtree(d, ignore_errors=True)
                n += 1
        return n

    def clone(self, profile: Profile) -> Profile:
        data = asdict(profile)
        for k in ("id", "created", "last_ip", "last_country", "saved_tabs", "launches", "last_launch",
                  "login", "password", "totp", "ip_history", "traffic", "traffic_last", "modified",
                  "sync_rev", "sync_at", "fields", "num", "rotated_at"):
            data.pop(k)
        data["name"] = profile.name + " (копия)"
        data["pinned"] = False
        return self.create(profile_from_dict(data))  # new fingerprint, empty cookies

    # ---- whole-profile transfer ----
    def export_zip(self, profile: Profile, dest: Path) -> None:
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            # plain text on purpose: the file is meant to be opened on another PC
            z.writestr("profile.json", json.dumps(asdict(profile), ensure_ascii=False, indent=2))
            for f in profile.dir.rglob("*"):
                rel = f.relative_to(profile.dir)
                if f.is_dir() or skip_in_archive(rel) or rel.as_posix() == "profile.json":
                    continue
                try:
                    z.write(f, rel.as_posix())
                except OSError:  # file locked by a running browser
                    continue

    def replace_from_zip(self, src: Path, pid: str) -> Profile:
        """Put the profile from an export archive in place of profile `pid`, keeping its id."""
        stage = self.root / f".{pid}.incoming"
        old = self.root / f".{pid}.old"
        shutil.rmtree(stage, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)
        stage.mkdir(parents=True)
        root = stage.resolve()
        with zipfile.ZipFile(src) as z:
            for info in z.infolist():
                target = (stage / info.filename).resolve()
                if root not in target.parents and target != root:  # zip-slip guard
                    continue
                z.extract(info, stage)
        meta = json.loads((stage / "profile.json").read_text(encoding="utf-8"))
        meta["id"] = pid
        pr = profile_from_dict(meta)
        mine = self.get(pid)
        if mine:
            pr.num = mine.num  # numbers are per PC: keep this PC's number
        elif pr.num <= 0 or any(p.num == pr.num for p in self.all()):
            pr.num = self.next_num()
        dest = self.root / pid
        with self._lock:
            if dest.exists():
                dest.rename(old)
            stage.rename(dest)
            shutil.rmtree(old, ignore_errors=True)
            self.save(pr, touch=False)  # re-encrypts the secrets for this PC
        return pr

    def import_zip(self, src: Path) -> Profile:
        with zipfile.ZipFile(src) as z:
            meta = json.loads(z.read("profile.json").decode("utf-8"))
            for k in SECRET_FIELDS:
                if isinstance(meta.get(k), str):
                    meta[k] = secure.unprotect(meta[k])
            pr = profile_from_dict(meta)
            pr.id = uuid.uuid4().hex[:12]
            pr.num = self.next_num()
            if self.get(meta.get("id", "")):
                pr.name += " (импорт)"
            pr.dir.mkdir(parents=True)
            root = pr.dir.resolve()
            for info in z.infolist():
                target = (pr.dir / info.filename).resolve()
                if root not in target.parents and target != root:  # zip-slip guard
                    continue
                z.extract(info, pr.dir)
        self.save(pr)
        return pr


# ----------------------------------------------------------------- saved proxies
class ProxyStore:
    """Saved proxy list (proxies.json). Profiles keep their own copy of the proxy string."""

    def __init__(self, path: Optional[Path] = None):
        self.path = path or paths.PROXIES_FILE
        self._lock = threading.RLock()
        self.reload()

    def resave(self) -> None:
        with self._lock:
            self._flush()

    def reload(self) -> None:
        try:
            self._items: List[Dict[str, Any]] = json.loads(self.path.read_text(encoding="utf-8"))
            for it in self._items:
                it["url"] = secure.unprotect(it.get("url", ""))
            self._items = [it for it in self._items if it["url"]]
            on_disk = json.loads(self.path.read_text(encoding="utf-8"))
            plain = any(it.get("url") and not str(it["url"]).startswith((secure.PREFIX, secure.MK_PREFIX))
                        for it in on_disk)
            if (secure.AVAILABLE or secure.master_active()) and plain:
                self._flush()  # saved by an older version: encrypt now
        except Exception:  # noqa: BLE001
            self._items = []

    def all(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [dict(it) for it in self._items]

    def _flush(self) -> None:
        _write_json(self.path, [{**it, "url": secure.protect(it["url"])} for it in self._items])

    def add(self, url: str, name: str = "", source: str = "") -> Dict[str, Any]:
        with self._lock:
            for it in self._items:
                if it["url"] == url:
                    return dict(it)
            item = {"id": uuid.uuid4().hex[:10], "name": name, "url": url, "source": source,
                    "ip": "", "country": "", "timezone": "", "status": "", "checked": ""}
            self._items.append(item)
            self._flush()
            return dict(item)

    def update(self, pid: str, **values: Any) -> None:
        with self._lock:
            for it in self._items:
                if it["id"] == pid:
                    it.update(values)
            self._flush()

    def delete(self, ids: List[str]) -> None:
        with self._lock:
            self._items = [it for it in self._items if it["id"] not in ids]
            self._flush()


# ----------------------------------------------------------------- settings
class Settings:
    DEFAULTS: Dict[str, Any] = {
        "disabled_extensions": [],
        "check_proxy_before_launch": True,
        "api_enabled": False,
        "api_port": 35555,
        "api_token": "",
        "backup_enabled": True,
        "backup_keep": 5,
        "backup_with_browser_data": True,
        "last_backup": "",
        "password_hash": "",
        "update_check": True,
        "search_engine": "DuckDuckGo",
        "proxy_autoreplace": False,
        "warmup_sites": [],          # empty = built-in list (app/warmup.py)
        "warmup_count": 8,
        "warmup_per_site": 25,
        "schedule": [],
        "statuses": DEFAULT_STATUSES,
        "trash_days": 7,
        "max_running": 0,            # 0 = no limit; more launches wait in a queue
        "theme": "dark",
        "sync_delay_max": 0,         # ms: random delay before each follower repeats an action
        "skipped_version": "",
        "tg_enabled": False,
        "tg_token": "",
        "tg_chat": "",               # bound chat id ("/start <tg_code>" in the bot)
        "tg_code": "",
        "tg_notify": ["error", "proxy", "task", "scenario"],
        "proxy_sources": [],
        "master_encrypt": False,     # secrets encrypted with a key from the app password
        "master_salt": "",
        "sync_kind": "",             # "" (off) | "folder" | "webdav"
        "sync_path": "",             # folder path or WebDAV URL
        "sync_user": "",
        "sync_pass": "",             # WebDAV password (encrypted on disk)
        "sync_secret": "",           # passphrase that encrypts profiles in the shared storage
        "sync_every": 0,             # minutes, 0 = by hand
        "sync_on_close": True,       # push a profile after its window is closed
        "sync_device": "",
        "sync_deleted": [],          # synced profiles deleted here, to delete in the storage too
        "sync_last": "",
        "custom_fields": [],         # [{id, name, type: text|number|date|url, table: bool}]
        "templates": [],             # [{id, name, data: {profile settings}, created}]
        "thumbnails": True,          # keep a small screenshot of each profile window
        "chromium_path": "",         # Chrome/Edge for Chromium profiles; "" = found automatically
        "default_start_url": "https://www.google.com/",  # start page of profiles without their own; "" = blank
        "window_groups": [],         # [{id, name, ids, layout: grid|cascade|saved|none, rects: {pid: [x, y, w, h]}}]
        "team_lock": True,           # with sync on: mark open profiles in the storage, other PCs wait
        "team_user": "",             # employee name, written into journal entries
        "operator_mode": False,      # restricted mode for staff (see api.OPERATOR_ALLOWED)
        "operator_hash": "",         # admin password that leaves operator mode
        "language": "ru",         # [{id, name, url, type, every (minutes, 0 = by hand), fetched, count, error}]
        "check_sites": ["https://browserleaks.com/ip", "https://abrahamjuliot.github.io/creepjs/",
                        "https://pixelscan.net/"],
    }

    SECRET_KEYS = ("tg_token", "sync_secret", "sync_pass")   # encrypted on disk like profile secrets

    def __init__(self, path: Optional[Path] = None):
        self.path = path or paths.SETTINGS_FILE
        self._lock = threading.RLock()
        try:
            self.data = {**self.DEFAULTS, **json.loads(self.path.read_text(encoding="utf-8"))}
        except Exception:  # noqa: BLE001
            self.data = dict(self.DEFAULTS)
        self.reload_secrets()
        if not self.data.get("api_token"):
            self.set("api_token", uuid.uuid4().hex)

    def reload_secrets(self) -> None:
        try:
            disk = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            disk = {}
        with self._lock:
            for k in self.SECRET_KEYS:
                self.data[k] = secure.unprotect(str(disk.get(k) or self.data.get(k) or ""))

    def _disk(self) -> Dict[str, Any]:
        return {**self.data, **{k: secure.protect(str(self.data.get(k) or "")) for k in self.SECRET_KEYS}}

    def resave(self) -> None:
        with self._lock:
            _write_json(self.path, self._disk())

    def get(self, key: str) -> Any:
        with self._lock:
            return self.data.get(key, self.DEFAULTS.get(key))

    def set(self, key: str, value: Any) -> None:
        self.update(**{key: value})

    def update(self, **values: Any) -> None:
        with self._lock:
            self.data.update(values)
            _write_json(self.path, self._disk())
