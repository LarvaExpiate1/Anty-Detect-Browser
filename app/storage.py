"""Profiles on disk: profiles/<id>/profile.json, fingerprint.json and browser/ (cookies, storage)."""
from __future__ import annotations

import json
import shutil
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
PROFILES_DIR = BASE_DIR / "profiles"

OS_CHOICES = ["windows", "macos", "linux"]


@dataclass
class Profile:
    name: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    os: str = "windows"
    proxy: str = ""              # e.g. socks5://user:pass@1.2.3.4:1080 (empty = no proxy)
    start_url: str = ""
    notes: str = ""
    tags: List[str] = field(default_factory=list)
    locale: str = ""             # empty = auto by proxy IP
    geoip: bool = True           # timezone/geolocation/locale from the exit IP
    block_webrtc: bool = False   # off: WebRTC shows the proxy IP instead (Camoufox spoofs it)
    block_images: bool = False
    last_ip: str = ""
    last_country: str = ""
    created: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    # ---- paths ----
    @property
    def dir(self) -> Path:
        return PROFILES_DIR / self.id

    @property
    def browser_dir(self) -> Path:
        return self.dir / "browser"

    @property
    def fingerprint_path(self) -> Path:
        return self.dir / "fingerprint.json"

    # ---- fingerprint ----
    def load_fingerprint(self) -> Dict[str, Any]:
        if not self.fingerprint_path.exists():
            self.regenerate_fingerprint()
        return json.loads(self.fingerprint_path.read_text(encoding="utf-8"))

    def regenerate_fingerprint(self) -> None:
        from camoufox.fingerprints import generate_fingerprint

        self.dir.mkdir(parents=True, exist_ok=True)
        fp = generate_fingerprint(os=self.os)
        self.fingerprint_path.write_text(json.dumps(fp), encoding="utf-8")

    def fingerprint_summary(self) -> str:
        try:
            fp = self.load_fingerprint()
        except Exception as exc:  # noqa: BLE001
            return f"ошибка: {exc}"
        nav, scr = fp.get("navigator", {}), fp.get("screen", {})
        gpu = (fp.get("gpu") or fp.get("webgl") or {})
        renderer = gpu.get("renderer") or gpu.get("unmaskedRenderer") or ""
        return (f"{nav.get('userAgent', '?')}\n"
                f"Экран: {scr.get('width')}x{scr.get('height')}  "
                f"Ядер: {nav.get('hardwareConcurrency')}  {renderer}")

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
            "gpuVendor": gpu.get("vendor") or gpu.get("unmaskedVendor") or "",
            "gpu": gpu.get("renderer") or gpu.get("unmaskedRenderer") or "",
            "fonts": len(fp.get("allFonts") or []),
        }


class ProfileStore:
    def __init__(self, root: Path = PROFILES_DIR):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def all(self) -> List[Profile]:
        out = []
        for p in sorted(self.root.glob("*/profile.json")):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                known = Profile.__dataclass_fields__
                out.append(Profile(**{k: v for k, v in data.items() if k in known}))
            except Exception:  # noqa: BLE001  (skip broken profile)
                continue
        out.sort(key=lambda pr: (pr.created, pr.name))
        return out

    def get(self, pid: str) -> Optional[Profile]:
        return next((p for p in self.all() if p.id == pid), None)

    def save(self, profile: Profile) -> None:
        profile.dir.mkdir(parents=True, exist_ok=True)
        (profile.dir / "profile.json").write_text(
            json.dumps(asdict(profile), ensure_ascii=False, indent=2), encoding="utf-8")

    def create(self, profile: Profile) -> Profile:
        self.save(profile)
        profile.regenerate_fingerprint()
        return profile

    def delete(self, profile: Profile) -> None:
        shutil.rmtree(profile.dir, ignore_errors=True)

    def clone(self, profile: Profile) -> Profile:
        data = asdict(profile)
        for k in ("id", "created", "last_ip", "last_country"):
            data.pop(k)
        data["name"] = profile.name + " (копия)"
        return self.create(Profile(**data))  # new fingerprint, empty cookies


# ----------------------------------------------------------------- saved proxies
PROXIES_FILE = BASE_DIR / "proxies.json"


class ProxyStore:
    """Saved proxy list (proxies.json). Profiles keep their own copy of the proxy string."""

    def __init__(self, path: Path = PROXIES_FILE):
        self.path = path

    def all(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return []

    def _write(self, items: List[Dict[str, Any]]) -> None:
        self.path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    def add(self, url: str, name: str = "") -> Dict[str, Any]:
        items = self.all()
        for it in items:
            if it["url"] == url:
                return it
        item = {"id": uuid.uuid4().hex[:10], "name": name, "url": url,
                "ip": "", "country": "", "timezone": "", "status": "", "checked": ""}
        items.append(item)
        self._write(items)
        return item

    def update(self, pid: str, **fields: Any) -> None:
        items = self.all()
        for it in items:
            if it["id"] == pid:
                it.update(fields)
        self._write(items)

    def delete(self, ids: List[str]) -> None:
        self._write([it for it in self.all() if it["id"] not in ids])
