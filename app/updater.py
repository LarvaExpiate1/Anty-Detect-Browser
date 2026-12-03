"""Update check against GitHub Releases; the installed .exe can download and run the new installer."""
from __future__ import annotations

import re
import subprocess
import sys
import threading
import traceback
from typing import Any, Dict, Optional, Tuple

import requests

from . import __version__, paths

REPO = "LarvaExpiate1/Anty-Detect-Browser"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"


def _ver(text: str) -> Tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", text or "")[:3]) or (0,)


class Updater:
    def __init__(self) -> None:
        self.state = "idle"       # idle | checking | available | latest | downloading | error
        self.message = ""
        self.latest: Optional[Dict[str, Any]] = None
        self.progress = 0
        self._lock = threading.Lock()

    def status(self) -> Dict[str, Any]:
        return {"state": self.state, "message": self.message, "current": __version__,
                "latest": self.latest, "progress": self.progress,
                "can_install": paths.FROZEN and sys.platform == "win32"}

    def check(self) -> Dict[str, Any]:
        with self._lock:
            self.state, self.message = "checking", "Проверяю обновления…"
            try:
                r = requests.get(LATEST_URL, timeout=15, headers={"Accept": "application/vnd.github+json",
                                                                 "User-Agent": "AntyDetectBrowser-updater"})
                if r.status_code == 404:
                    self.state, self.message, self.latest = "latest", "Релизов пока нет", None
                    return self.status()
                r.raise_for_status()
                data = r.json()
                tag = data.get("tag_name", "")
                asset = next((a for a in data.get("assets", [])
                              if a.get("name", "").lower().endswith(".exe")), None)
                self.latest = {"version": tag.lstrip("vV"), "notes": (data.get("body") or "")[:3000],
                               "url": data.get("html_url") or RELEASES_PAGE,
                               "asset": asset and asset.get("browser_download_url"),
                               "asset_name": asset and asset.get("name"), "size": asset and asset.get("size")}
                if _ver(tag) > _ver(__version__):
                    self.state, self.message = "available", f"Доступна версия {self.latest['version']}"
                else:
                    self.state, self.message = "latest", "Установлена последняя версия"
            except Exception as exc:  # noqa: BLE001
                self.state, self.message = "error", f"Не удалось проверить обновления: {str(exc)[:160]}"
            return self.status()

    def check_async(self) -> None:
        threading.Thread(target=self.check, daemon=True, name="update-check").start()

    def download_and_run(self, on_ready) -> None:
        """Download the installer in the background, start it silently, then call on_ready()
        (the app quits so the installer can replace its files)."""
        if not (self.latest and self.latest.get("asset")):
            raise RuntimeError("В релизе нет установщика")
        if not (paths.FROZEN and sys.platform == "win32"):
            raise RuntimeError("Автоустановка работает только в установленной версии для Windows")

        def work() -> None:
            try:
                self.state, self.progress = "downloading", 0
                self.message = f"Скачиваю {self.latest['asset_name']}…"
                paths.UPDATES_DIR.mkdir(parents=True, exist_ok=True)
                dest = paths.UPDATES_DIR / re.sub(r"[^\w.\-]", "_", self.latest["asset_name"])
                tmp = dest.with_suffix(".part")
                with requests.get(self.latest["asset"], stream=True, timeout=30) as r:
                    r.raise_for_status()
                    total = int(r.headers.get("content-length") or self.latest.get("size") or 0)
                    done = 0
                    with open(tmp, "wb") as f:
                        for chunk in r.iter_content(1 << 16):
                            f.write(chunk)
                            done += len(chunk)
                            if total:
                                self.progress = int(done * 100 / total)
                tmp.replace(dest)
                self.message = "Устанавливаю обновление, приложение перезапустится…"
                subprocess.Popen([str(dest), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
                                 close_fds=True, creationflags=0x00000008)  # DETACHED_PROCESS
                on_ready()
            except Exception as exc:  # noqa: BLE001
                traceback.print_exc()
                self.state, self.message = "error", f"Не удалось обновиться: {str(exc)[:160]}"

        threading.Thread(target=work, daemon=True, name="update-download").start()
