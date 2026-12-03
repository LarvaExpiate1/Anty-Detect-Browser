"""Where things live.

Source checkout: data next to the code (profiles/, proxies.json …).
Installed .exe:  data in %LOCALAPPDATA%\\AntyDetectBrowser (Program Files is read-only).
macOS app:       ~/Library/Application Support/RRK Browser
Linux build:     ~/.local/share/rrk-browser
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
CODE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
WEB_DIR = CODE_DIR / "app" / "web"


def _data_dir() -> Path:
    if os.environ.get("ANTY_DATA_DIR"):
        return Path(os.environ["ANTY_DATA_DIR"])
    if FROZEN:
        if sys.platform == "darwin":
            return Path.home() / "Library" / "Application Support" / "RRK Browser"
        if sys.platform != "win32":
            return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "rrk-browser"
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "AntyDetectBrowser"
    return Path(__file__).resolve().parent.parent


DATA_DIR = _data_dir()
PROFILES_DIR = DATA_DIR / "profiles"
EXTENSIONS_DIR = DATA_DIR / "extensions"
BACKUPS_DIR = DATA_DIR / "backups"
TRASH_DIR = DATA_DIR / "trash"
SCENARIOS_DIR = DATA_DIR / "scenarios"
SCREENSHOTS_DIR = DATA_DIR / "screenshots"
SCRIPTS_DIR = DATA_DIR / "scripts"
UPDATES_DIR = DATA_DIR / "updates"
PROXIES_FILE = DATA_DIR / "proxies.json"
SETTINGS_FILE = DATA_DIR / "settings.json"
LOG_FILE = DATA_DIR / "app.log"

for _d in (DATA_DIR, PROFILES_DIR, EXTENSIONS_DIR, BACKUPS_DIR, SCRIPTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)
