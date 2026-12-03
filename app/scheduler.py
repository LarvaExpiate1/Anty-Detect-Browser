"""Scheduled tasks: "every day at 10:00 run script X on folder Y" while the app is open.

A task (stored in settings["schedule"]):
    {"id", "name", "enabled", "time": "HH:MM", "days": [0..6] (Mon=0),
     "target": "all" | "folder" | "profiles", "folder": str, "ids": [...],
     "action": "start" | "stop" | "script" | "warmup", "script": "x.py"}
"""
from __future__ import annotations

import re
import threading
import traceback
import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List

ACTIONS = ("start", "stop", "script", "warmup", "scenario")
TARGETS = ("all", "folder", "profiles")


def normalize(task: Dict[str, Any]) -> Dict[str, Any]:
    t = {
        "id": str(task.get("id") or uuid.uuid4().hex[:10]),
        "name": str(task.get("name") or "").strip()[:80],
        "enabled": bool(task.get("enabled", True)),
        "time": str(task.get("time") or "").strip(),
        "days": sorted({int(d) for d in (range(7) if task.get("days") is None else task["days"]) if str(d).isdigit() and 0 <= int(d) <= 6}),
        "target": task.get("target") if task.get("target") in TARGETS else "all",
        "folder": str(task.get("folder") or "").strip(),
        "ids": [str(i) for i in task.get("ids") or []],
        "action": task.get("action") if task.get("action") in ACTIONS else "start",
        "script": str(task.get("script") or "").strip(),
        "scenario": str(task.get("scenario") or "").strip(),
        "last_run": str(task.get("last_run") or ""),
        "last_result": str(task.get("last_result") or ""),
    }
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", t["time"])
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise ValueError("Время: в формате ЧЧ:ММ, например 09:30")
    t["time"] = f"{int(m.group(1)):02d}:{m.group(2)}"
    if not t["days"]:
        raise ValueError("Выберите хотя бы один день недели")
    if t["action"] == "script" and not t["script"]:
        raise ValueError("Выберите скрипт")
    if t["action"] == "scenario" and not t["scenario"]:
        raise ValueError("Выберите сценарий")
    if t["target"] == "folder" and not t["folder"]:
        raise ValueError("Выберите папку")
    if t["target"] == "profiles" and not t["ids"]:
        raise ValueError("Выберите профили")
    if not t["name"]:
        t["name"] = {"start": "Запуск", "stop": "Остановка", "script": f"Скрипт {t['script']}",
                     "warmup": "Прогрев", "scenario": "Сценарий"}[t["action"]]
    return t


def is_due(task: Dict[str, Any], now: datetime) -> bool:
    if not task.get("enabled") or now.weekday() not in task.get("days", []):
        return False
    if now.strftime("%H:%M") != task.get("time"):
        return False
    return not str(task.get("last_run", "")).startswith(now.strftime("%Y-%m-%dT%H:%M"))


class Scheduler(threading.Thread):
    def __init__(self, get_tasks: Callable[[], List[Dict[str, Any]]],
                 run_task: Callable[[Dict[str, Any]], str],
                 save_result: Callable[[str, str, str], None]):
        super().__init__(daemon=True, name="scheduler")
        self.get_tasks, self.run_task, self.save_result = get_tasks, run_task, save_result
        self._wake = threading.Event()

    def run(self) -> None:
        while True:
            self._wake.wait(20)
            now = datetime.now()
            for task in list(self.get_tasks()):
                if not is_due(task, now):
                    continue
                stamp = now.isoformat(timespec="seconds")
                try:
                    result = self.run_task(task)
                except Exception as exc:  # noqa: BLE001
                    traceback.print_exc()
                    result = f"ошибка: {exc}"
                print(f"[расписание] {task['name']}: {result}")
                self.save_result(task["id"], stamp, result)
