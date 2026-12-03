"""Cookie import/export.

Import accepts: JSON array (EditThisCookie / Dolphin / Playwright format) or Netscape cookies.txt.
Export reads Firefox's cookies.sqlite (a copy, so it works even while the browser runs).
"""
from __future__ import annotations

import json
import shutil
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

_SAMESITE_IN = {"strict": "Strict", "lax": "Lax", "none": "None", "no_restriction": "None",
                "unspecified": "Lax", "": "Lax"}
_SAMESITE_DB = {0: "None", 1: "Lax", 2: "Strict"}


def parse_cookies(text: str) -> List[Dict[str, Any]]:
    text = (text or "").strip()
    if not text:
        raise ValueError("Пусто")
    if text[0] in "[{":
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("cookies", [data])
        return [c for c in (_from_json(x) for x in data) if c]
    return _from_netscape(text)


def _from_json(c: Dict[str, Any]) -> Dict[str, Any]:
    name, domain = c.get("name"), c.get("domain") or c.get("host")
    if not name or not domain:
        return {}
    out: Dict[str, Any] = {
        "name": str(name), "value": str(c.get("value", "")), "domain": str(domain),
        "path": c.get("path") or "/", "secure": bool(c.get("secure", False)),
        "httpOnly": bool(c.get("httpOnly", False)),
        "sameSite": _SAMESITE_IN.get(str(c.get("sameSite", "")).lower(), "Lax"),
    }
    exp = c.get("expires", c.get("expirationDate", c.get("expiry")))
    if exp not in (None, "", -1) and not c.get("session", False):
        exp = float(exp)
        out["expires"] = exp / 1000 if exp > 1e11 else exp  # ms -> s
    if out["sameSite"] == "None":
        out["secure"] = True
    return out


def _from_netscape(text: str) -> List[Dict[str, Any]]:
    out = []
    for line in text.splitlines():
        http_only = line.startswith("#HttpOnly_")
        if http_only:
            line = line[len("#HttpOnly_"):]
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 7:
            continue
        domain, _flag, path, secure, expires, name, value = parts[:7]
        c = {"name": name, "value": value.rstrip("\r\n"), "domain": domain, "path": path or "/",
             "secure": secure.upper() == "TRUE", "httpOnly": http_only, "sameSite": "Lax"}
        if expires.strip() not in ("", "0"):
            c["expires"] = float(expires)
        out.append(c)
    if not out:
        raise ValueError("Не удалось распознать cookies (нужен JSON или Netscape cookies.txt)")
    return out


def queue_import(target: Path, cookies: List[Dict[str, Any]]) -> None:
    """Cookies are added by the browser session (now, if it's running; else at next launch)."""
    existing: List[Dict[str, Any]] = []
    if target.exists():
        try:
            existing = json.loads(target.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            existing = []
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(existing + cookies, ensure_ascii=False), encoding="utf-8")


def export_cookies(browser_dir: Path) -> List[Dict[str, Any]]:
    db = browser_dir / "cookies.sqlite"
    if not db.exists():
        return []
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "cookies.sqlite"
        shutil.copy2(db, copy)
        for ext in ("-wal", "-shm"):  # include not-yet-checkpointed changes
            if (browser_dir / f"cookies.sqlite{ext}").exists():
                shutil.copy2(browser_dir / f"cookies.sqlite{ext}", Path(tmp) / f"cookies.sqlite{ext}")
        con = sqlite3.connect(copy)
        try:
            rows = con.execute(
                "SELECT host, name, value, path, expiry, isSecure, isHttpOnly, sameSite FROM moz_cookies"
            ).fetchall()
        finally:
            con.close()
    now = time.time()
    out = []
    for host, name, value, path, expiry, secure, http_only, same_site in rows:
        if expiry > 1e11:  # newer Firefox stores ms
            expiry = expiry / 1000
        if expiry and expiry < now:
            continue
        out.append({"domain": host, "name": name, "value": value, "path": path,
                    "expirationDate": int(expiry), "secure": bool(secure), "httpOnly": bool(http_only),
                    "sameSite": _SAMESITE_DB.get(same_site, "Lax"), "hostOnly": not host.startswith("."),
                    "session": False})
    return out
