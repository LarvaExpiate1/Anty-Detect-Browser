"""Imports, constants and small helpers shared by Api and its mixins (app/api.py)."""
from __future__ import annotations

import base64
import copy
import functools
import inspect
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .. import (
    __version__,
    backup,
    cloudsync,
    cookies,
    extensions,
    fpconfig,
    importer,
    netinfo,
    paths,
    scenarios,
    scheduler,
    scripts,
    secure,
    stats,
    sync,
    telegram,
    totp,
    warmup,
    windows,
)
from .. import storage as storage_mod
from ..launcher import Launcher
from ..localapi import LocalApiServer
from ..proxy import check_proxy, parse_proxy
from ..setup import SEARCH_ENGINES, BrowserSetup, apply_search_engine
from ..storage import (
    COLORS,
    OS_CHOICES,
    Profile,
    ProfileStore,
    ProxyStore,
    Settings,
    profile_from_dict,
)
from ..updater import Updater

EDITABLE = {"name", "os", "proxy", "change_ip_url", "start_url", "notes", "tags", "color", "pinned",
            "locale", "geoip", "block_webrtc", "block_images", "restore_tabs", "use_extensions", "economy",
            "folder", "fp", "status", "login", "password", "totp", "fields",
            "rotation", "rotation_hours", "rotation_pool", "rotation_country", "engine"}
FIELD_NAMES = {"name": "название", "os": "ОС", "proxy": "прокси", "change_ip_url": "ссылка смены IP",
               "start_url": "стартовая страница", "notes": "заметка", "tags": "теги", "color": "цвет",
               "pinned": "закрепление", "locale": "язык", "geoip": "гео по IP", "block_webrtc": "WebRTC",
               "block_images": "картинки", "restore_tabs": "восстановление вкладок", "use_extensions": "расширения",
               "economy": "экономия памяти", "folder": "папка", "fp": "параметры отпечатка", "status": "статус",
               "login": "логин", "password": "пароль", "totp": "ключ 2FA", "fields": "свои поля",
               "rotation": "ротация прокси", "rotation_hours": "ротация прокси", "rotation_pool": "ротация прокси",
               "rotation_country": "ротация прокси", "engine": "движок"}
# what a profile template keeps (not the account, the proxy, custom field values or the history)
TEMPLATE_KEYS = ("os", "fp", "geoip", "block_webrtc", "block_images", "restore_tabs", "use_extensions", "economy",
                 "locale", "start_url", "tags", "color", "folder", "status", "notes",
                 "rotation", "rotation_hours", "rotation_pool", "rotation_country", "engine")
FIELD_TYPES = ("text", "number", "date", "url")
# settings the UI may change (password, token and bookkeeping have their own methods)
USER_SETTINGS = {"check_proxy_before_launch": bool, "api_enabled": bool, "api_port": int,
                 "backup_enabled": bool, "backup_keep": int, "backup_with_browser_data": bool,
                 "update_check": bool, "check_sites": list, "search_engine": str,
                 "proxy_autoreplace": bool, "warmup_sites": list, "warmup_count": int, "warmup_per_site": int,
                 "trash_days": int, "max_running": int, "theme": str, "sync_delay_max": int, "language": str,
                 "thumbnails": bool, "chromium_path": str, "default_start_url": str}
# callable while the app is locked with a password
UNLOCKED_METHODS = {"app_info", "unlock", "setup_status", "get_state", "running_count", "shutdown"}
# fields a running profile may change
LIVE_EDIT = {"name", "notes", "tags", "color", "pinned", "fields", "status", "folder"}


def _ok(**data: Any) -> Dict[str, Any]:
    return {"ok": True, **data}


def uuid_hex() -> str:
    import uuid

    return uuid.uuid4().hex[:10]


def _err(msg: str) -> Dict[str, Any]:
    return {"ok": False, "error": msg}


def _days_left(expires: Any) -> Optional[int]:
    """Days until a paid-until date (0 = today, negative = already over), None without a date."""
    try:
        return (datetime.strptime(str(expires)[:10], "%Y-%m-%d").date() - datetime.now().date()).days
    except (TypeError, ValueError):
        return None


def _proxy_info(url: str) -> Optional[Dict[str, Any]]:
    if not url:
        return None
    try:
        px = parse_proxy(url)
        return {"scheme": px.scheme, "host": px.host, "port": px.port, "auth": px.has_auth}
    except ValueError:
        return {"scheme": "?", "host": url, "port": 0, "auth": False}


# operator mode (team work): what an operator may still do. Everything else is refused, and
# passwords, 2FA keys and proxy logins are hidden from them.
OPERATOR_ALLOWED = {
    "app_info", "lock_now", "setup_status", "list_profiles", "get_state", "fp_defaults", "list_gpus", "fingerprint",
    "set_status", "toggle_pin", "totp_code", "journal", "launch", "rotation_pool_size", "chromium_browsers",
    "chromium_fingerprint", "profile_thumb", "dashboard", "queue_info", "stop", "stop_all", "list_scripts", "run_script",
    "warmup_profiles", "arrange_windows", "list_scenarios", "scenario_types", "run_scenario", "record_state",
    "sync_start", "sync_align", "sync_stop", "list_custom_fields", "list_templates", "list_tasks", "open_check_sites",
    "check_profiles", "change_ip", "list_proxies", "check_proxies", "list_proxy_sources", "fp_check", "fp_report",
    "profile_extra", "cloud_settings", "cloud_sync_now", "tg_status", "list_extensions", "get_settings", "read_log",
    "check_updates", "open_url", "update_profile", "bulk_update", "set_settings", "operator_state", "operator_exit",
    "team_state", "test_proxy", "list_groups", "launch_group", "arrange_group",
}
OPERATOR_EDIT = {"status", "notes", "fields", "tags", "color", "pinned"}   # profile fields an operator may change
OPERATOR_SETTINGS = {"theme", "language"}


def _operator_refuses(name: str, args: tuple) -> str:
    if name not in OPERATOR_ALLOWED:
        return "Режим оператора: это действие доступно только администратору"
    keys: set = set()
    if name == "update_profile" and len(args) > 1 and isinstance(args[1], dict):
        keys = set(args[1]) - OPERATOR_EDIT
    elif name == "bulk_update" and len(args) > 1 and isinstance(args[1], dict):
        keys = set(args[1]) - OPERATOR_EDIT - {"tags_mode"}
    elif name == "set_settings" and args and isinstance(args[0], dict):
        keys = set(args[0]) - OPERATOR_SETTINGS
    return "Режим оператора: можно менять только статус, заметку, теги и свои поля" if keys else ""


def _hide_auth(url: str) -> str:
    """socks5://user:pass@host:port -> socks5://host:port (for operators)."""
    return re.sub(r"(^[a-z0-9]+://)?[^@/\s]*@", lambda m: m.group(1) or "", url or "")

# everything above is shared with app/api.py and the mixins
__all__ = [
    "base64", "copy", "functools", "inspect", "json", "os", "re", "subprocess", "sys", "tempfile", "threading",
    "time", "traceback", "ThreadPoolExecutor", "asdict", "datetime", "timedelta", "Path", "Any", "Dict", "List",
    "Optional", "Tuple", "__version__", "backup", "cloudsync", "cookies", "extensions", "fpconfig", "importer",
    "netinfo", "paths", "scenarios", "scheduler", "scripts", "secure", "stats", "sync", "telegram", "totp",
    "warmup", "windows", "storage_mod", "Launcher", "LocalApiServer", "check_proxy", "parse_proxy",
    "SEARCH_ENGINES", "BrowserSetup", "apply_search_engine", "COLORS", "OS_CHOICES", "Profile", "ProfileStore",
    "ProxyStore", "Settings", "profile_from_dict", "Updater", "EDITABLE", "FIELD_NAMES", "TEMPLATE_KEYS",
    "FIELD_TYPES", "USER_SETTINGS", "UNLOCKED_METHODS", "LIVE_EDIT", "_ok", "uuid_hex", "_err", "_days_left",
    "_proxy_info", "OPERATOR_ALLOWED", "OPERATOR_EDIT", "OPERATOR_SETTINGS", "_operator_refuses", "_hide_auth",
]
