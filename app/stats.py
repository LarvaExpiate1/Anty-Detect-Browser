"""Daily counters for the overview page (launches, errors, traffic, bans per day).

Kept in stats.json and updated as journal entries are written, so the overview does not read every
profile's journal. Built once from the journals when the file is missing, and again on demand
(the refresh button), e.g. after profiles came from another PC through sync.
"""
from __future__ import annotations

import json
import re
import threading
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional

from . import paths

KEEP_DAYS = 90
KEEP_ERRORS = 50
JOURNAL_SCAN = 400          # journal entries per profile read when rebuilding
BAN_RE = re.compile(r"бан|ban|блок|block", re.I)
COUNTERS = ("launches", "errors", "traffic", "bans")


def ban_names(statuses: Iterable[Dict[str, Any]]) -> set:
    return {s["name"] for s in statuses or [] if BAN_RE.search(s.get("name", ""))}


class DailyStats:
    def __init__(self, path: Optional[Path] = None, statuses: Callable[[], List[Dict[str, Any]]] = list):
        self.path = path or paths.DATA_DIR / "stats.json"
        self._statuses = statuses
        self._lock = threading.RLock()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.days: Dict[str, Dict[str, int]] = data.get("days") or {}
            self.errors: List[Dict[str, Any]] = data.get("errors") or []
            self.built = bool(data.get("built"))
        except (OSError, ValueError, AttributeError):
            self.days, self.errors, self.built = {}, [], False

    # ---------------------------------------------------------------- writing
    def _count(self, day: str, key: str, n: int = 1) -> None:
        row = self.days.setdefault(day, dict.fromkeys(COUNTERS, 0))
        row[key] = row.get(key, 0) + n

    def _add(self, pid: str, entry: Dict[str, Any], bans: set) -> None:
        day = (entry.get("t") or "")[:10]
        kind = entry.get("kind")
        if not day:
            return
        if kind == "launch":
            self._count(day, "launches")
        elif kind == "error":
            self._count(day, "errors")
            self.errors.append({"t": entry["t"], "pid": pid, "text": entry.get("text", "")})
        elif kind == "stop" and entry.get("bytes"):
            self._count(day, "traffic", int(entry["bytes"]))
        elif kind == "status" and bans and any(entry.get("text", "").endswith(n) for n in bans):
            self._count(day, "bans")

    def record(self, pid: str, entry: Dict[str, Any]) -> None:
        """Called for every new journal entry (storage.EVENT_HOOK)."""
        if entry.get("kind") not in ("launch", "error", "stop", "status"):
            return
        with self._lock:
            self._add(pid, entry, ban_names(self._statuses()))
            self._trim()
            self.save()

    def rebuild(self, profiles: Iterable[Any]) -> None:
        """Count again from the journals (newest JOURNAL_SCAN entries of each profile)."""
        bans = ban_names(self._statuses())
        first = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
        days: Dict[str, Dict[str, int]] = {}
        errors: List[Dict[str, Any]] = []
        with self._lock:
            self.days, self.errors = days, errors
            for p in profiles:
                for e in p.journal(limit=JOURNAL_SCAN):
                    if (e.get("t") or "")[:10] < first:
                        break  # newest first
                    self._add(p.id, e, bans)
            self.built = True
            self._trim()
            self.save()

    def _trim(self) -> None:
        first = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
        for d in [d for d in self.days if d < first]:
            del self.days[d]
        self.errors.sort(key=lambda x: x.get("t", ""))
        del self.errors[:-KEEP_ERRORS]

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps({"built": self.built, "days": self.days, "errors": self.errors}), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            pass

    # ---------------------------------------------------------------- reading
    def series(self, keys: List[str]) -> Dict[str, List[int]]:
        with self._lock:
            return {c: [int(self.days.get(k, {}).get(c, 0)) for k in keys] for c in COUNTERS}

    def recent_errors(self, limit: int = 8) -> List[Dict[str, Any]]:
        with self._lock:
            return list(reversed(self.errors[-limit:]))


def day_keys(days: int, today: Optional[date] = None) -> List[str]:
    today = today or datetime.now().date()
    return [(today - timedelta(days=days - 1 - i)).isoformat() for i in range(days)]

