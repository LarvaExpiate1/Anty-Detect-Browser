"""Automation: no-code scenarios, the synchronizer and the schedule."""
from __future__ import annotations

from .common import (
    Any,
    Dict,
    List,
    _err,
    _ok,
    datetime,
    scenarios,
    scheduler,
    sync,
    time,
    windows,
)


class AutomationMixin:
    """Part of Api (see app/api.py): attributes that are not API methods start with \"_\"."""

    # ------------------------------------------------------------ scenarios (no-code automation)
    def list_scenarios(self) -> List[Dict[str, Any]]:
        return scenarios.list_all()

    def scenario_types(self) -> Dict[str, List[str]]:
        return scenarios.STEP_TYPES

    def save_scenario(self, scn: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return _ok(scenario=scenarios.save(scn or {}))
        except ValueError as exc:
            return _err(str(exc))

    def delete_scenario(self, sid: str) -> Dict[str, Any]:
        scenarios.delete(sid)
        return _ok()

    def duplicate_scenario(self, sid: str) -> Dict[str, Any]:
        s = scenarios.get(sid)
        if not s:
            return _err("Сценарий не найден")
        return self.save_scenario({**s, "id": None, "name": s["name"] + " (копия)"})

    def run_scenario(self, ids: List[str], sid: str) -> Dict[str, Any]:
        """Running profiles run it now; stopped ones are launched and run it after start."""
        scn = scenarios.get(sid)
        if not scn:
            return _err("Сценарий не найден")
        scn = {**scn, "field_names": {f["id"]: f["name"] for f in self.list_custom_fields()}}
        to_launch = []
        for pid in ids:
            self._log(pid, "script", f"Сценарий {scn['name']}")
            if self._launcher.is_running(pid):
                self._command_async(pid, "scenario", scenario=scn)
            else:
                to_launch.append(pid)
        if to_launch:
            res = self.launch(to_launch, scenario=scn)
            if not res.get("ok"):
                return res
        return _ok(count=len(ids))

    def record_start(self, pid: str) -> Dict[str, Any]:
        s = self._launcher.session(pid)
        if not s or not s.ready.is_set():
            return _err("Запустите профиль, в котором будете записывать")
        if self._sync["leader"] or s.sync_follower is not None:
            return _err("Сначала остановите синхронизацию")
        if self._rec:
            return _err("Запись уже идёт")
        start_url = ""
        try:
            tabs = s.command("tabs", timeout=10)
            start_url = next((t["url"] for t in reversed(tabs) if t["url"].startswith("http")), "")
        except Exception:  # noqa: BLE001
            pass
        events: List[Dict[str, Any]] = []
        s.sync_leader = sync.Leader(lambda ev: events.append({**ev, "ts": time.monotonic()}))
        self._rec = {"pid": pid, "events": events, "start_url": start_url}
        return _ok()

    def record_stop(self) -> Dict[str, Any]:
        rec, self._rec = self._rec, {}
        if not rec:
            return _err("Запись не идёт")
        if s := self._launcher.sessions.get(rec["pid"]):
            s.sync_leader = None
        steps = scenarios.events_to_steps(rec["events"])
        if rec["start_url"]:
            steps.insert(0, {"type": "goto", "url": rec["start_url"]})
        p = self._profiles.get(rec["pid"])
        return _ok(steps=steps, profile=p.name if p else "")

    def record_state(self) -> Dict[str, Any]:
        if not self._rec:
            return {"active": False}
        if not self._launcher.is_running(self._rec["pid"]):
            self._rec = {}
            return {"active": False}
        p = self._profiles.get(self._rec["pid"])
        return {"active": True, "profile": p.name if p else "", "events": len(self._rec["events"])}

    # ------------------------------------------------------------ synchronizer
    def _sync_state(self) -> Dict[str, Any]:
        st = self._sync
        if not st["leader"]:
            return {"active": False}
        if not self._launcher.is_running(st["leader"]):
            self.sync_stop()
            return {"active": False, "ended": "Ведущий профиль закрыт: синхронизация остановлена"}
        alive = [f for f in st["followers"] if self._launcher.is_running(f)]
        if not alive:
            self.sync_stop()
            return {"active": False, "ended": "Все ведомые профили закрыты: синхронизация остановлена"}
        st["followers"] = alive
        name = lambda pid: (p.name if (p := self._profiles.get(pid)) else pid)  # noqa: E731
        return {"active": True, "leader": st["leader"], "leader_name": name(st["leader"]),
                "followers": alive, "follower_names": [name(f) for f in alive]}

    def sync_start(self, leader: str, followers: List[str], arrange: bool = False) -> Dict[str, Any]:
        lead = self._launcher.session(leader)
        if not lead or not lead.ready.is_set():
            return _err("Ведущий профиль должен быть запущен")
        sessions = [s for f in dict.fromkeys(followers) if f != leader and (s := self._launcher.session(f))]
        if not sessions:
            return _err("Выберите хотя бы один запущенный ведомый профиль")
        self.sync_stop()
        for s in sessions:
            s.sync_follower = sync.Follower(lambda t, pid=s.profile.id: print(f"[{pid}] {t}"),
                                            delay_max=int(self._settings.get("sync_delay_max") or 0))

        def sink(ev: Dict[str, Any]) -> None:  # runs in the leader's thread: only queues, never waits
            for s in sessions:
                if s.sync_follower is not None:
                    s.post("sync_apply", ev=ev)

        lead.sync_leader = sync.Leader(sink)
        self._sync = {"leader": leader, "followers": [s.profile.id for s in sessions]}
        self.sync_align()
        if arrange:
            try:
                windows.arrange("grid")
            except Exception:  # noqa: BLE001  not on Windows
                pass
        return _ok(count=len(sessions))

    def sync_align(self) -> Dict[str, Any]:
        """Open the leader's tabs in every follower (same order, same pages)."""
        lead = self._launcher.session(self._sync["leader"])
        if not lead or lead.sync_leader is None:
            return _err("Синхронизация не запущена")
        try:
            tabs = lead.command("tabs", timeout=15)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        lead.sync_leader.sink({"t": "align", "urls": [t["url"] for t in tabs]})
        return _ok()

    def sync_stop(self) -> Dict[str, Any]:
        for pid in [self._sync["leader"], *self._sync["followers"]]:
            if s := self._launcher.sessions.get(pid):
                s.sync_leader = None
                s.sync_follower = None
        self._sync = {"leader": "", "followers": []}
        return _ok()

    # ------------------------------------------------------------ schedule
    def list_tasks(self) -> List[Dict[str, Any]]:
        return list(self._settings.get("schedule") or [])

    def save_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        try:
            t = scheduler.normalize(task or {})
        except ValueError as exc:
            return _err(str(exc))
        with self._lock:
            tasks = [x for x in self.list_tasks() if x.get("id") != t["id"]]
            old = next((x for x in self.list_tasks() if x.get("id") == t["id"]), None)
            if old:
                t["last_run"], t["last_result"] = old.get("last_run", ""), old.get("last_result", "")
            tasks.append(t)
            tasks.sort(key=lambda x: x["time"])
            self._settings.set("schedule", tasks)
        return _ok(task=t)

    def delete_task(self, task_id: str) -> Dict[str, Any]:
        with self._lock:
            self._settings.set("schedule", [x for x in self.list_tasks() if x.get("id") != task_id])
        return _ok()

    def run_task_now(self, task_id: str) -> Dict[str, Any]:
        t = next((x for x in self.list_tasks() if x.get("id") == task_id), None)
        if not t:
            return _err("Задача не найдена")
        result = self._run_task(t)
        self._save_task_result(task_id, datetime.now().isoformat(timespec="seconds"), result)
        return _ok(result=result)

    def _task_ids(self, t: Dict[str, Any]) -> List[str]:
        profiles = self._profiles.all()
        if t["target"] == "folder":
            return [p.id for p in profiles if p.folder == t["folder"]]
        if t["target"] == "profiles":
            known = {p.id for p in profiles}
            return [i for i in t["ids"] if i in known]
        return [p.id for p in profiles]

    def _run_task(self, t: Dict[str, Any]) -> str:
        """Runs from the scheduler thread even while the app is locked with a password."""
        if self._sealed():
            return "пропущено: данные зашифрованы, приложение ждёт мастер-пароль"
        ids = self._task_ids(t)
        if not ids:
            return "нет профилей"
        prev = getattr(self._trusted, "ok", False)
        self._trusted.ok = True
        try:
            if t["action"] == "stop":
                self.stop(ids)
                return f"остановлено: {len(ids)}"
            res = {"start": lambda: self.launch(ids),
                   "script": lambda: self.run_script(ids, t["script"]),
                   "warmup": lambda: self.warmup_profiles(ids),
                   "scenario": lambda: self.run_scenario(ids, t.get("scenario", ""))}[t["action"]]()
            return f"профилей: {len(ids)}" if res.get("ok") else f"ошибка: {res.get('error')}"
        finally:
            self._trusted.ok = prev

    def _save_task_result(self, task_id: str, stamp: str, result: str) -> None:
        with self._lock:
            tasks = self.list_tasks()
            for x in tasks:
                if x.get("id") == task_id:
                    x["last_run"], x["last_result"] = stamp, result[:200]
                    self._bot.notify("task", f"🕒 Задача «{x.get('name', '')}»: {result}")
            self._settings.set("schedule", tasks)

    def open_check_sites(self, pid: str) -> Dict[str, Any]:
        urls = [u for u in self._settings.get("check_sites") or [] if u]
        if not urls:
            return _err("Список сайтов проверки пуст (Настройки)")
        if self._launcher.is_running(pid):
            self._command_async(pid, "open", urls=urls)
            return _ok(launched=False)
        res = self.launch([pid], urls=urls)
        return res if not res.get("ok") else _ok(launched=True)
