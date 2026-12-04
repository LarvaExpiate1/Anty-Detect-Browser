"""Running browsers: launch queue, proxy rotation, Chromium engine, thumbnails, overview page,
scripts, window groups and the fingerprint self-check."""
from __future__ import annotations

from .common import (
    Any,
    Dict,
    List,
    Optional,
    Profile,
    _err,
    _ok,
    _proxy_info,
    base64,
    datetime,
    extensions,
    fpconfig,
    netinfo,
    paths,
    re,
    scripts,
    stats,
    threading,
    time,
    timedelta,
    traceback,
    uuid_hex,
    warmup,
    windows,
)


class BrowserMixin:
    """Part of Api (see app/api.py): attributes that are not API methods start with \"_\"."""

    # ------------------------------------------------------------ browser
    def launch(self, ids: List[str], script: str = "", urls: Optional[List[str]] = None,
               headless: bool = False, warm: bool = False,
               scenario: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not self._setup.ready and not all((p := self._profiles.get(i)) and p.engine == "chromium" for i in ids):
            return _err("Браузер ещё готовится: " + self._setup.message)
        kw = {"headless": headless, "script": script, "urls": urls, "warm": warm, "scenario": scenario}
        n = queued = 0
        with self._lock:
            for pid in ids:
                if not self._profiles.get(pid) or self._launcher.is_running(pid) or any(q == pid for q, _ in self._queue):
                    continue
                if self._free_slots() <= 0:
                    self._queue.append((pid, kw))
                    self._status[pid] = "в очереди"
                    queued += 1
                elif self._launch_one(pid, kw):
                    n += 1
        return _ok(count=n + queued, queued=queued)

    def _free_slots(self) -> int:
        limit = int(self._settings.get("max_running") or 0)
        return 10 ** 6 if limit <= 0 else limit - len(self._launcher.running_ids())

    def _launch_one(self, pid: str, kw: Dict[str, Any]) -> bool:
        p = self._profiles.get(pid)
        if not p:
            return False
        addons = extensions.enabled_dirs(self._settings.get("disabled_extensions"))
        try:
            self._rotate(p)
        except Exception:  # noqa: BLE001  rotation is a bonus: launch with the current proxy
            traceback.print_exc()
        if not self._launcher.launch(p, addons if p.use_extensions else [],
                                     thumbnails=bool(self._settings.get("thumbnails")),
                                     chromium_path=str(self._settings.get("chromium_path") or ""),
                                     default_url=str(self._settings.get("default_start_url") or ""),
                                     pre_launch=self._team_acquire if self._team_on() else None,
                                     check_proxy_first=bool(self._settings.get("check_proxy_before_launch")),
                                     headless=kw.get("headless", False), script=kw.get("script", ""),
                                     extra_urls=kw.get("urls"), scenario=kw.get("scenario"),
                                     warmup=self._warmup_opts() if kw.get("warm") else None):
            return False
        self._status[pid] = "запуск…"
        p.launches += 1
        p.last_launch = datetime.now().isoformat(timespec="seconds")
        self._profiles.save(p)
        what = (", прогрев" if kw.get("warm") else f", скрипт {kw['script']}" if kw.get("script") else
                f", сценарий {kw['scenario']['name']}" if kw.get("scenario") else "")
        p.log_event("launch", "Запуск" + (" без окна" if kw.get("headless") else "") + what)
        return True

    # ------------------------------------------------------------ proxy rotation
    def _rotation_due(self, p: Profile) -> bool:
        if p.rotation == "launch":
            return True
        if p.rotation == "hours":
            if not p.rotated_at:
                return True
            try:
                age = (datetime.now() - datetime.fromisoformat(p.rotated_at)).total_seconds()
            except ValueError:
                return True
            return age >= p.rotation_hours * 3600
        return False

    def _rotation_pool(self, p: Profile) -> List[Dict[str, Any]]:
        items = [it for it in self._proxies.all() if it.get("status") != "error"]
        if p.rotation_pool.startswith("src:"):
            items = [it for it in items if it.get("source") == p.rotation_pool[4:]]
        if p.rotation_country:
            items = [it for it in items if (it.get("country") or "").upper() == p.rotation_country]
        return items

    def _rotate(self, p: Profile) -> str:
        """Give the profile the next proxy from its pool when rotation is due. Picks the proxy used
        longest ago, avoiding ones that running profiles use now and ones other profiles keep."""
        if not p.rotation or not self._rotation_due(p):
            return ""
        with self._lock:
            pool = [it for it in self._rotation_pool(p) if it["url"] != p.proxy]
            if not pool:
                p.log_event("proxy", "Ротация: в пуле нет другого рабочего прокси"
                            + (f" страны {p.rotation_country} (проверьте прокси, страна известна после проверки)"
                               if p.rotation_country else ""))
                return ""
            running = {q.proxy for q in self._profiles.all() if q.id != p.id and self._launcher.is_running(q.id)}
            kept = {q.proxy for q in self._profiles.all() if q.id != p.id and not q.rotation}
            pool.sort(key=lambda it: (it["url"] in running, it["url"] in kept, it.get("last_used") or ""))
            it = pool[0]
            self._proxies.update(it["id"], last_used=datetime.now().isoformat(timespec="seconds"))
            p.proxy = it["url"]
            p.rotated_at = datetime.now().isoformat(timespec="seconds")
            self._profiles.save(p)
            info = _proxy_info(it["url"])
            p.log_event("proxy", f"Ротация: новый прокси {info['host']}:{info['port']}"
                        + (f" ({it['country']})" if it.get("country") else ""))
            return it["url"]

    def rotation_pool_size(self, pool: str, country: str) -> Dict[str, Any]:
        probe = Profile(name="x", rotation_pool=str(pool or ""), rotation_country=str(country or "").strip().upper()[:2])
        items = self._rotation_pool(probe)
        return _ok(count=len(items), unchecked=sum(1 for it in self._proxies.all() if not it.get("country")))

    # ------------------------------------------------------------ Chromium engine
    def chromium_browsers(self) -> Dict[str, Any]:
        """Chrome/Edge found on this PC (the first one is used for Chromium profiles)."""
        from .. import chromium

        found = chromium.find_browsers(str(self._settings.get("chromium_path") or ""))
        return _ok(browsers=found, host_os=chromium.HOST_OS)

    def chromium_fingerprint(self, pid: str) -> Dict[str, Any]:
        """What a Chromium profile shows sites (generated on the first call, then kept)."""
        from .. import chromium

        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        fp = fpconfig.normalize(p.fp)
        data = chromium.fingerprint(p)
        found = chromium.find_browsers(str(self._settings.get("chromium_path") or ""))
        b = found[0] if found else {"kind": "chrome", "version": ""}
        ua, _ = chromium.user_agent(p.os, b["kind"], b.get("version", ""))
        screen = fp["screen_value"] if fp["screen"] == "manual" else "x".join(map(str, data["screen"]))
        return _ok(userAgent=ua, platform=chromium.NAV_PLATFORM.get(p.os, ""), screen=screen,
                   cores=fp["cpu_value"] if fp["cpu"] == "manual" else data["cores"], memory=data["memory"],
                   gpu="" if fp["webgl"] == "off" else data["gpu"][1])

    # ------------------------------------------------------------ thumbnails
    def profile_thumb(self, pid: str) -> Dict[str, Any]:
        """The last screenshot of the profile window as a data URL."""
        p = self._profiles.get(pid)
        if not p or not p.thumb_path.exists():
            return _ok(src="")
        try:
            data = p.thumb_path.read_bytes()
            at = datetime.fromtimestamp(p.thumb_path.stat().st_mtime).isoformat(timespec="seconds")
        except OSError:
            return _ok(src="")
        return _ok(src="data:image/jpeg;base64," + base64.b64encode(data).decode(), at=at,
                   url=(p.saved_tabs[-1] if p.saved_tabs else ""))

    # ------------------------------------------------------------ overview (dashboard)
    def dashboard(self, days: int = 14, rebuild: bool = False) -> Dict[str, Any]:
        """Overview page. Day counters come from stats.json (kept up to date as journal entries are
        written); rebuild=True counts them again from all journals, e.g. after a sync from another PC."""
        days = max(7, min(60, int(days or 14)))
        if rebuild:
            self._stats.rebuild(self._profiles.all())
        return self._dashboard(days)

    def _dashboard(self, days: int) -> Dict[str, Any]:
        today = datetime.now().date()
        keys = stats.day_keys(days, today)
        series = self._stats.series(keys)
        launches, errors, traffic, bans = (dict(zip(keys, series[c])) for c in stats.COUNTERS)
        statuses = self._settings.get("statuses") or []
        ban_names = stats.ban_names(statuses)
        profiles = self._profiles.all()
        names = {p.id: p for p in profiles}
        recent_errors = [{**e, "name": names[e["pid"]].name, "num": names[e["pid"]].num}
                         for e in self._stats.recent_errors(40) if e.get("pid") in names][:8]
        week_ago = (today - timedelta(days=7)).isoformat()
        by_status = [{"name": s["name"], "color": s["color"], "count": sum(1 for p in profiles if p.status == s["name"])}
                     for s in statuses]
        none = sum(1 for p in profiles if not p.status)
        if none:
            by_status.append({"name": "Без статуса", "color": "", "count": none})
        proxies = self._proxies.all()
        kinds: Dict[str, int] = {}
        countries: Dict[str, int] = {}
        for it in proxies:
            if it.get("kind"):
                kinds[it["kind"]] = kinds.get(it["kind"], 0) + 1
            if it.get("country"):
                countries[it["country"]] = countries.get(it["country"], 0) + 1
        running = [p for p in profiles if self._launcher.is_running(p.id)]
        top = sorted((p for p in profiles if p.traffic), key=lambda p: -p.traffic)[:5]
        return _ok(
            days=keys, launches=[launches[k] for k in keys], errors=[errors[k] for k in keys],
            traffic=[traffic[k] for k in keys], bans=[bans[k] for k in keys], ban_names=sorted(ban_names),
            totals={"profiles": len(profiles), "running": len(running),
                    "new_week": sum(1 for p in profiles if (p.created or "")[:10] > week_ago),
                    "launches_week": sum(launches[k] for k in keys[-7:]),
                    "errors_week": sum(errors[k] for k in keys[-7:]), "bans_week": sum(bans[k] for k in keys[-7:]),
                    "traffic_week": netinfo.fmt_bytes(sum(traffic[k] for k in keys[-7:])),
                    "traffic_total": netinfo.fmt_bytes(sum(p.traffic for p in profiles)),
                    "no_proxy": sum(1 for p in profiles if not p.proxy),
                    "rotating": sum(1 for p in profiles if p.rotation)},
            by_status=by_status,
            proxies={"total": len(proxies), "ok": sum(1 for it in proxies if it.get("status") == "ok"),
                     "error": sum(1 for it in proxies if it.get("status") == "error"),
                     "unchecked": sum(1 for it in proxies if it.get("status") not in ("ok", "error")),
                     "kinds": kinds, "countries": sorted(countries.items(), key=lambda x: -x[1])[:8]},
            top_traffic=[{"pid": p.id, "name": p.name, "num": p.num, "traffic": netinfo.fmt_bytes(p.traffic),
                          "bytes": p.traffic} for p in top],
            recent_errors=recent_errors[:8],
            live=[{"pid": p.id, "name": p.name, "num": p.num, "has_thumb": p.thumb_path.exists()} for p in running][:12],
            recent=[{"pid": p.id, "name": p.name, "num": p.num, "last_launch": p.last_launch}
                    for p in sorted((p for p in profiles if p.last_launch and p.thumb_path.exists()),
                                    key=lambda p: p.last_launch, reverse=True)[:8]])

    def _queue_loop(self) -> None:
        while True:
            time.sleep(1)
            if not self._queue:
                continue
            with self._lock:
                while self._queue and self._free_slots() > 0:
                    pid, kw = self._queue.pop(0)
                    try:
                        self._launch_one(pid, kw)
                    except Exception:  # noqa: BLE001
                        traceback.print_exc()

    def queue_info(self) -> Dict[str, Any]:
        return {"queued": [q for q, _ in self._queue], "limit": int(self._settings.get("max_running") or 0)}

    def stop(self, ids: List[str]) -> Dict[str, Any]:
        with self._lock:
            dropped = {q for q, _ in self._queue if q in ids}
            self._queue = [(q, kw) for q, kw in self._queue if q not in ids]
        for pid in dropped:
            self._status[pid] = ""
        for pid in ids:
            self._launcher.stop(pid)
        return _ok()

    def stop_all(self) -> Dict[str, Any]:
        with self._lock:
            for q, _ in self._queue:
                self._status[q] = ""
            self._queue = []
        self._launcher.stop_all()
        return _ok()

    def running_count(self) -> int:
        return len(self._launcher.running_ids())

    def shutdown(self) -> None:
        if self._localapi:
            try:
                self._localapi.stop()
            except Exception:  # noqa: BLE001
                pass
        self._bot.stop()
        self._launcher.stop_all()
        for s in list(self._launcher.sessions.values()):
            s.join(timeout=6)

    def _command_async(self, pid: str, name: str, /, **kw: Any) -> None:
        def work():
            s = self._launcher.session(pid)
            if not s:
                return
            try:
                s.command(name, timeout=None, **kw)
            except Exception as exc:  # noqa: BLE001
                if name != "script":  # script errors are already in the status
                    self._status[pid] = f"работает · ошибка: {exc}"[:200]

        self._pool.submit(work)

    # ------------------------------------------------------------ scripts & fingerprint check
    def list_scripts(self) -> List[Dict[str, Any]]:
        return scripts.list_scripts()

    def open_scripts_dir(self) -> Dict[str, Any]:
        scripts.ensure_example()
        return self._open_path(paths.SCRIPTS_DIR)

    def run_script(self, ids: List[str], name: str) -> Dict[str, Any]:
        """Running profiles run it now; stopped ones are launched and run it after start."""
        try:
            scripts._path(name)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        to_launch = []
        for pid in ids:
            self._log(pid, "script", f"Скрипт {name}")
            if self._launcher.is_running(pid):
                self._command_async(pid, "script", name=name)
            else:
                to_launch.append(pid)
        if to_launch:
            res = self.launch(to_launch, script=name)
            if not res.get("ok"):
                return res
        return _ok(count=len(ids))

    def _warmup_opts(self) -> Dict[str, Any]:
        return {"sites": self._settings.get("warmup_sites") or warmup.DEFAULT_SITES,
                "count": self._settings.get("warmup_count"), "per_site": self._settings.get("warmup_per_site")}

    def warmup_profiles(self, ids: List[str]) -> Dict[str, Any]:
        """Running profiles start warming up now; stopped ones are launched first."""
        to_launch = []
        for pid in ids:
            self._log(pid, "warmup", "Прогрев cookies")
            if self._launcher.is_running(pid):
                self._command_async(pid, "warmup", **self._warmup_opts())
            else:
                to_launch.append(pid)
        if to_launch:
            res = self.launch(to_launch, warm=True)
            if not res.get("ok"):
                return res
        return _ok(count=len(ids))

    def arrange_windows(self, mode: str = "grid") -> Dict[str, Any]:
        try:
            n = windows.arrange("cascade" if mode == "cascade" else "grid")
            return _ok(count=n) if n else _err("Нет открытых окон профилей")
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    # ------------------------------------------------------------ window groups
    def list_groups(self) -> List[Dict[str, Any]]:
        known = {p.id for p in self._profiles.all()}
        out = []
        for g in self._settings.get("window_groups") or []:
            ids = [i for i in g.get("ids") or [] if i in known]
            out.append({**g, "ids": ids, "running": sum(1 for i in ids if self._launcher.is_running(i)),
                        "has_rects": bool(g.get("rects"))})
        return out

    def save_group(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """A named set of profiles started together, with a window layout: grid, cascade, saved (the window
        positions remembered with remember=True) or none."""
        data = data or {}
        name = str(data.get("name") or "").strip()[:60]
        if not name:
            return _err("Введите название группы")
        ids = [i for i in dict.fromkeys(data.get("ids") or []) if self._profiles.get(i)]
        if not ids:
            return _err("Выберите хотя бы один профиль")
        layout = data.get("layout") if data.get("layout") in ("grid", "cascade", "saved", "none") else "grid"
        with self._lock:
            groups = list(self._settings.get("window_groups") or [])
            gid = str(data.get("id") or "")
            cur = next((g for g in groups if g["id"] == gid), None)
            if cur is None:
                cur = {"id": uuid_hex(), "created": datetime.now().isoformat(timespec="seconds")}
                groups.append(cur)
            cur.update(name=name, ids=ids, layout=layout)
            cur["rects"] = {k: v for k, v in (cur.get("rects") or {}).items() if k in ids}
            if data.get("remember"):
                rects = self._window_rects(ids)
                if not rects:
                    return _err("Нет открытых окон этих профилей: запустите их и расставьте окна как нужно")
                cur["rects"] = rects
                cur["layout"] = "saved"
            if cur["layout"] == "saved" and not cur["rects"]:
                cur["layout"] = "grid"
            self._settings.set("window_groups", groups)
        return _ok(group=cur)

    def delete_group(self, gid: str) -> Dict[str, Any]:
        with self._lock:
            self._settings.set("window_groups", [g for g in self._settings.get("window_groups") or [] if g["id"] != gid])
        return _ok()

    def _group(self, gid: str) -> Optional[Dict[str, Any]]:
        return next((g for g in self.list_groups() if g["id"] == gid), None)

    def _window_rects(self, ids: List[str]) -> Dict[str, List[int]]:
        out: Dict[str, List[int]] = {}
        for pid in ids:
            s = self._launcher.session(pid)
            hwnd = windows.main_window(s.driver_pid) if s and s.driver_pid else 0
            if hwnd:
                out[pid] = list(windows.get_rect(hwnd))
        return out

    def launch_group(self, gid: str) -> Dict[str, Any]:
        g = self._group(gid)
        if not g:
            return _err("Группа не найдена")
        if not g["ids"]:
            return _err("В группе не осталось профилей")
        res = self.launch(g["ids"])
        if res.get("ok") and g["layout"] != "none" and windows.SUPPORTED:
            threading.Thread(target=self._layout_when_ready, args=(gid,), daemon=True, name="group-layout").start()
        return res

    def _layout_when_ready(self, gid: str, wait: float = 180) -> None:
        """Place the windows once every profile of the group has opened (or the wait is over)."""
        deadline = time.time() + wait
        while time.time() < deadline:
            g = self._group(gid)
            if not g:
                return
            sessions = [self._launcher.sessions.get(i) for i in g["ids"]]
            pending = [s for s in sessions if s and s.is_alive() and not (s.ready.is_set() and windows.main_window(s.driver_pid))]
            queued = any(q in g["ids"] for q, _ in self._queue)
            if not pending and not queued:
                break
            time.sleep(1)
        time.sleep(1)  # let the windows finish their first paint
        try:
            self.arrange_group(gid)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    def arrange_group(self, gid: str) -> Dict[str, Any]:
        g = self._group(gid)
        if not g:
            return _err("Группа не найдена")
        try:
            wins = []
            for pid in g["ids"]:
                s = self._launcher.session(pid)
                hwnd = windows.main_window(s.driver_pid) if s and s.driver_pid else 0
                if hwnd:
                    wins.append((pid, hwnd))
            if not wins:
                return _err("Нет открытых окон профилей этой группы")
            if g["layout"] == "saved" and g.get("rects"):
                rest = []
                for pid, hwnd in wins:
                    if pid in g["rects"]:
                        windows.place(hwnd, g["rects"][pid])
                    else:
                        rest.append(hwnd)
                if rest:
                    windows.arrange_windows(rest, "cascade")
            else:
                windows.arrange_windows([h for _, h in wins], "cascade" if g["layout"] == "cascade" else "grid")
            return _ok(count=len(wins))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    # ------------------------------------------------------------ fingerprint self-check
    def fp_check(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        if (self._fpreports.get(pid) or {}).get("busy"):
            return _ok()
        self._fpreports[pid] = {"busy": True, "message": "запускаю профиль…" if not self._launcher.is_running(pid)
                                else "проверяю…"}
        was_running = self._launcher.is_running(pid)
        if not was_running:
            res = self.launch([pid])
            if not res.get("ok"):
                self._fpreports[pid] = {"busy": False, "error": res.get("error", "не удалось запустить")}
                return res
        self._pool.submit(self._fp_work, pid)
        return _ok()

    def _fp_work(self, pid: str) -> None:
        rep: Dict[str, Any] = {"busy": False}
        try:
            deadline = time.time() + 180
            s = None
            while time.time() < deadline:
                s = self._launcher.sessions.get(pid)
                if s and s.ready.wait(1):
                    break
                if pid not in self._launcher.sessions and not any(q == pid for q, _ in self._queue):
                    break
            s = self._launcher.session(pid)
            if not s or not s.ready.is_set():
                raise RuntimeError(self._status.get(pid) or "профиль не запустился")
            self._fpreports[pid] = {"busy": True, "message": "проверяю: IP, WebRTC, часовой пояс, отпечаток…"}
            fp = s.command("fpcheck", timeout=90)
            p = self._profiles.get(pid)
            ip = fp.get("ip") or ""
            g = netinfo.geo(ip) if ip else {"country": "", "timezone": ""}
            rows = netinfo.build_report(fp, p.os if p else "windows", p.last_ip if p and p.proxy else "",
                                        g["country"], g["timezone"],
                                        bool(p and (p.block_webrtc or fpconfig.normalize(p.fp).get("webrtc") == "off")))
            q = netinfo.ip_quality(ip) if ip else {}
            if q:
                kind = {"mobile": "мобильный", "residential": "резидентный", "datacenter": "серверный (хостинг)"}[q["kind"]]
                rows.insert(1, {"name": "Тип IP", "value": f"{kind} · {q.get('isp', '')}", "note":
                                "IP в базах прокси/VPN" if q.get("flagged") else
                                ("сайты часто строже к серверным IP" if q["kind"] == "datacenter" else ""),
                                "level": "warn" if q.get("flagged") or q["kind"] == "datacenter" else "ok"})
            sc = netinfo.score(rows)
            rep.update(rows=rows, score=sc, at=datetime.now().strftime("%d.%m %H:%M"), ua=fp.get("ua", ""))
            if p:
                bad = [r["name"] for r in rows if r["level"] == "fail"]
                p.log_event("check", f"Проверка отпечатка: {sc}/100" + (f", проблемы: {', '.join(bad)}" if bad else ""))
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            rep["error"] = str(exc)[:200]
        self._fpreports[pid] = rep

    def fp_report(self, pid: str) -> Dict[str, Any]:
        return dict(self._fpreports.get(pid) or {})

    def fp_fix(self, pid: str, fixes: List[str]) -> Dict[str, Any]:
        """Apply the fixes offered by the fingerprint check (row["fix"]). The profile is stopped first:
        the new settings take effect on the next launch, which the check then does by itself."""
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        fixes = [str(x) for x in fixes or [] if x]
        if not fixes:
            return _err("Нечего исправлять")
        if self._launcher.is_running(pid):
            self._launcher.stop(pid)
            deadline = time.time() + 20
            while self._launcher.is_running(pid) and time.time() < deadline:
                time.sleep(0.2)
            if self._launcher.is_running(pid):
                return _err("Профиль не закрылся: закройте окно и попробуйте снова")
        done: List[str] = []
        with self._lock:
            fp = fpconfig.normalize(p.fp)
            for fx in fixes:
                if fx == "timezone":
                    fp["timezone"] = "auto"
                    p.geoip = True
                    done.append("часовой пояс по IP")
                elif fx == "webrtc":
                    fp["webrtc"] = "off" if fp["webrtc"] == "auto" else "auto"
                    p.block_webrtc = fp["webrtc"] == "off"
                    done.append("WebRTC " + ("отключён" if fp["webrtc"] == "off" else "через прокси"))
                elif fx.startswith("locale:") and re.fullmatch(r"[a-z]{2,3}-[A-Z]{2}", fx[7:]):
                    p.locale = fx[7:]
                    done.append(f"язык {p.locale}")
                elif fx == "regenerate":
                    if "отпечаток заново" in done:
                        continue
                    if p.engine == "chromium":
                        (p.dir / "chromium.json").unlink(missing_ok=True)
                    else:
                        p.regenerate_fingerprint()
                    done.append("отпечаток заново")
            p.fp = fp
            self._profiles.save(p)
        if not done:
            return _err("Нечего исправлять")
        p.log_event("edit", "Исправлено по проверке отпечатка: " + ", ".join(done))
        return _ok(done=done)

    def profile_extra(self, pid: str) -> Dict[str, Any]:
        """IP history and traffic for the profile drawer."""
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        s = self._launcher.session(pid)
        return _ok(ip_history=p.ip_history, traffic=netinfo.fmt_bytes(p.traffic),
                   traffic_last=netinfo.fmt_bytes(p.traffic_last),
                   traffic_now=netinfo.fmt_bytes(s.traffic) if s else "")
