"""Automatic backups of profiles, proxies and settings: <data>/backups/backup-YYYYmmdd-HHMMSS.zip.

A backup has the same layout as the data folder (profiles/<id>/..., proxies.json, settings.json).
Proxy passwords stay encrypted inside (Windows DPAPI), so a backup is restored on the same PC
and Windows user; to move profiles to another PC use profile export instead.
"""
from __future__ import annotations

import shutil
import tempfile
import threading
import traceback
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List

from . import paths
from .storage import ProfileStore, ProxyStore, Settings, skip_in_archive

_NAME_FMT = "backup-%Y%m%d-%H%M%S.zip"
_lock = threading.Lock()


def list_backups() -> List[Dict[str, Any]]:
    out = []
    for f in sorted(paths.BACKUPS_DIR.glob("backup-*.zip"), reverse=True):
        try:
            created = datetime.strptime(f.name, _NAME_FMT).isoformat(timespec="seconds")
        except ValueError:
            continue
        info: Dict[str, Any] = {"name": f.name, "created": created, "size": f.stat().st_size, "profiles": 0}
        try:
            with zipfile.ZipFile(f) as z:
                info["profiles"] = sum(1 for n in z.namelist()
                                       if n.startswith("profiles/") and n.endswith("/profile.json"))
        except zipfile.BadZipFile:
            info["broken"] = True
        out.append(info)
    return out


def create_backup(profiles: ProfileStore, with_browser_data: bool = True,
                  skip_ids: Iterable[str] = (), keep: int = 5) -> Dict[str, Any]:
    """Zip everything. Browser data of running profiles (`skip_ids`) is skipped: files are in use."""
    with _lock:
        skip = set(skip_ids)
        dest = paths.BACKUPS_DIR / datetime.now().strftime(_NAME_FMT)
        tmp = dest.with_suffix(".tmp")
        count = 0
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
            for name in ("proxies.json", "settings.json"):
                f = paths.DATA_DIR / name
                if f.exists():
                    z.write(f, name)
            for p in profiles.all():
                if not p.dir.exists():
                    continue
                count += 1
                for f in p.dir.rglob("*"):
                    rel = f.relative_to(p.dir)
                    if f.is_dir() or skip_in_archive(rel):
                        continue
                    if rel.parts[0] == "browser" and (not with_browser_data or p.id in skip):
                        continue
                    try:
                        z.write(f, f"profiles/{p.id}/{rel.as_posix()}")
                    except OSError:  # locked file
                        continue
        tmp.replace(dest)
        _prune(keep)
        return {"name": dest.name, "profiles": count, "size": dest.stat().st_size}


def _prune(keep: int) -> None:
    files = sorted(paths.BACKUPS_DIR.glob("backup-*.zip"), reverse=True)
    for f in files[max(1, keep):]:
        try:
            f.unlink()
        except OSError:
            pass


def _backup_path(name: str) -> Path:
    f = (paths.BACKUPS_DIR / name).resolve()
    if f.parent != paths.BACKUPS_DIR.resolve() or not f.is_file():
        raise FileNotFoundError("Бэкап не найден")
    return f


def delete_backup(name: str) -> None:
    _backup_path(name).unlink()


def restore_backup(name: str, profiles: ProfileStore, proxies: ProxyStore,
                   is_running: Callable[[str], bool]) -> Dict[str, Any]:
    """Profiles from the backup replace the current ones with the same id (running ones are
    skipped); profiles that were deleted come back. Nothing else is deleted. Saved proxies are merged."""
    src = _backup_path(name)
    restored, skipped = 0, 0
    with zipfile.ZipFile(src) as z, tempfile.TemporaryDirectory(dir=paths.DATA_DIR) as tmp:
        ids = sorted({n.split("/")[1] for n in z.namelist()
                      if n.startswith("profiles/") and n.count("/") >= 2 and n.endswith("/profile.json")})
        root = Path(tmp).resolve()
        for info in z.infolist():
            target = (root / info.filename).resolve()
            if root in target.parents:
                z.extract(info, root)
        for pid in ids:
            if is_running(pid):
                skipped += 1
                continue
            src_dir = root / "profiles" / pid
            dst_dir = paths.PROFILES_DIR / pid
            if dst_dir.exists():
                # keep the current browser data if the backup was made without it
                if not (src_dir / "browser").exists() and (dst_dir / "browser").exists():
                    shutil.move(str(dst_dir / "browser"), str(src_dir / "browser"))
                shutil.rmtree(dst_dir, ignore_errors=True)
            shutil.move(str(src_dir), str(dst_dir))
            if profiles.load(pid):
                restored += 1
        px = root / "proxies.json"
        if px.exists():
            try:
                for it in ProxyStore(px).all():
                    proxies.add(it["url"], it.get("name", ""))
            except Exception:  # noqa: BLE001
                traceback.print_exc()
    return {"restored": restored, "skipped": skipped}


class AutoBackup(threading.Thread):
    """Once a day (checked every hour) while the app is open."""

    def __init__(self, settings: Settings, profiles: ProfileStore, running: Callable[[], List[str]]):
        super().__init__(daemon=True, name="auto-backup")
        self.settings, self.profiles, self.running = settings, profiles, running
        self._wake = threading.Event()

    def due(self) -> bool:
        if not self.settings.get("backup_enabled") or not self.profiles.all():
            return False
        last = self.settings.get("last_backup")
        try:
            return datetime.now() - datetime.fromisoformat(last) > timedelta(hours=24)
        except (TypeError, ValueError):
            return True

    def run(self) -> None:
        self._wake.wait(90)  # let the app start first
        while True:
            try:
                if self.due():
                    self.backup_now()
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            self._wake.wait(3600)

    def backup_now(self) -> Dict[str, Any]:
        res = create_backup(self.profiles, bool(self.settings.get("backup_with_browser_data")),
                            self.running(), int(self.settings.get("backup_keep") or 5))
        self.settings.set("last_backup", datetime.now().isoformat(timespec="seconds"))
        return res
