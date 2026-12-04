"""Work in a team: sync between PCs, profile locks, operator mode and the Telegram bot."""
from __future__ import annotations

from .common import (
    Any,
    Dict,
    Path,
    Profile,
    _err,
    _ok,
    cloudsync,
    datetime,
    re,
    scenarios,
    secure,
    storage_mod,
    telegram,
    time,
    traceback,
    uuid_hex,
)


class TeamMixin:
    """Part of Api (see app/api.py): attributes that are not API methods start with \"_\"."""

    # ------------------------------------------------------------ sync between PCs
    def cloud_settings(self) -> Dict[str, Any]:
        g = self._settings.get
        return {"kind": g("sync_kind") or "", "path": g("sync_path") or "", "user": g("sync_user") or "",
                "pass_set": bool(g("sync_pass")), "secret_set": bool(g("sync_secret")), "every": g("sync_every") or 0,
                "on_close": bool(g("sync_on_close")), "device": g("sync_device") or "", "last": g("sync_last") or "",
                **self._cloud}

    def cloud_save(self, data: Dict[str, Any]) -> Dict[str, Any]:
        kind = data.get("kind") or ""
        if kind not in ("", "folder", "webdav"):
            return _err("Неизвестный тип хранилища")
        upd: Dict[str, Any] = {"sync_kind": kind, "sync_path": str(data.get("path") or "").strip(),
                               "sync_user": str(data.get("user") or "").strip(),
                               "sync_on_close": bool(data.get("on_close", True))}
        try:
            upd["sync_every"] = max(0, min(1440, int(data.get("every") or 0)))
        except (TypeError, ValueError):
            upd["sync_every"] = 0
        if data.get("pass"):
            upd["sync_pass"] = str(data["pass"])
        if data.get("secret"):
            if len(str(data["secret"])) < 8:
                return _err("Ключ синхронизации: не короче 8 символов")
            upd["sync_secret"] = str(data["secret"])
        if data.get("device"):
            upd["sync_device"] = str(data["device"]).strip()[:40]
        if kind and not upd["sync_path"]:
            return _err("Укажите папку или адрес WebDAV")
        if kind == "folder" and not Path(upd["sync_path"]).expanduser().exists():
            return _err("Такой папки нет")
        if kind == "webdav" and not upd["sync_path"].startswith(("http://", "https://")):
            return _err("Адрес WebDAV должен начинаться с https://")
        if kind and not (upd.get("sync_secret") or self._settings.get("sync_secret")):
            return _err("Задайте ключ синхронизации: он шифрует профили в хранилище, на всех ПК одинаковый")
        self._settings.update(**upd)
        return _ok(cloud=self.cloud_settings())

    def cloud_sync_now(self) -> Dict[str, Any]:
        if not self._settings.get("sync_kind"):
            return _err("Сначала настройте синхронизацию")
        if self._cloud["busy"]:
            return _ok()
        self._cloud.update(busy=True, message="Подключаюсь к хранилищу…", error="")
        self._pool.submit(self._cloud_run)
        return _ok()

    def _cloud_syncer(self) -> "cloudsync.Syncer":
        return cloudsync.Syncer(self._settings, self._profiles, self._launcher.running_ids,
                                self._log, lambda m: self._cloud.update(message=m))

    def _cloud_run(self) -> None:
        with self._cloud_lock:
            self._cloud.update(busy=True, error="")
            try:
                st = self._cloud_syncer().run()
                self._cloud.update(stats=st, message=(f"Готово: отправлено {st['sent']}, получено {st['got']}"
                                                      + (f", удалено {st['deleted']}" if st["deleted"] else "")
                                                      + (f", запущенных пропущено {st['skipped']}" if st["skipped"] else "")))
                self._settings.set("sync_last", datetime.now().isoformat(timespec="seconds"))
            except Exception as exc:  # noqa: BLE001
                traceback.print_exc()
                self._cloud.update(error=str(exc)[:200], message="")
            finally:
                self._cloud["busy"] = False

    def _cloud_push_one(self, pid: str) -> None:
        if self._sealed():
            return
        with self._cloud_lock:
            try:
                self._cloud_syncer().push_one(pid)
            except Exception as exc:  # noqa: BLE001
                self._log(pid, "sync", f"Не удалось отправить в хранилище: {exc}"[:200])

    def _cloud_loop(self) -> None:
        while True:
            time.sleep(60)
            every = int(self._settings.get("sync_every") or 0)
            if not every or not self._settings.get("sync_kind") or self._sealed() or self._cloud["busy"]:
                continue
            last = self._settings.get("sync_last") or ""
            try:
                due = not last or (datetime.now() - datetime.fromisoformat(last)).total_seconds() >= every * 60
            except ValueError:
                due = True
            if due:
                self._cloud.update(busy=True, message="Синхронизация по расписанию…", error="")
                self._cloud_run()

    # ------------------------------------------------------------ team work
    def _team_on(self) -> bool:
        g = self._settings.get
        return bool(g("team_lock") and g("sync_kind") and g("sync_secret"))

    def _actor(self) -> str:
        user = (self._settings.get("team_user") or "").strip()
        device = (self._settings.get("sync_device") or "") if self._settings.get("sync_kind") else ""
        return " · ".join(x for x in (user, device) if x)

    def _team_acquire(self, pid: str) -> str:
        """Runs in the profile's thread before the browser starts: "" = go, else why not."""
        try:
            lock = self._locks.acquire(pid, self._settings.get("team_user") or "")
        except Exception as exc:  # noqa: BLE001  storage unreachable: work goes on, but say so
            self._log(pid, "sync", f"Не удалось отметить профиль как занятый в хранилище: {exc}"[:200])
            return ""
        if lock:
            who = lock.get("device", "?") + (f" ({lock['user']})" if lock.get("user") else "")
            since = (lock.get("since") or "")[11:16]
            return f"профиль уже открыт на {who}" + (f" с {since}" if since else "")
        self._held.add(pid)
        return ""

    def _team_release(self, pid: str) -> None:
        try:
            self._locks.release(pid)
        except Exception:  # noqa: BLE001  the mark goes stale by itself
            traceback.print_exc()

    def _team_loop(self) -> None:
        while True:
            time.sleep(60)
            held = [pid for pid in list(self._held) if self._launcher.is_running(pid)]
            if not held or not self._team_on():
                continue
            try:
                self._locks.refresh(held, self._settings.get("team_user") or "")
            except Exception:  # noqa: BLE001
                traceback.print_exc()

    def team_state(self) -> Dict[str, Any]:
        g = self._settings.get
        return _ok(sync=bool(g("sync_kind")), lock=bool(g("team_lock")), active=self._team_on(),
                   user=g("team_user") or "", device=g("sync_device") or "", held=len(self._held),
                   operator=bool(g("operator_mode")), operator_password=bool(g("operator_hash")))

    def team_save(self, data: Dict[str, Any]) -> Dict[str, Any]:
        upd: Dict[str, Any] = {}
        if "user" in data:
            upd["team_user"] = str(data["user"] or "").strip()[:40]
        if "lock" in data:
            upd["team_lock"] = bool(data["lock"])
        self._settings.update(**upd)
        storage_mod.ACTOR = self._actor()
        return self.team_state()

    def operator_state(self) -> Dict[str, Any]:
        return _ok(on=bool(self._settings.get("operator_mode")), password=bool(self._settings.get("operator_hash")))

    def operator_enter(self, password: str = "") -> Dict[str, Any]:
        """Switch to operator mode. The first time, the password given becomes the admin password."""
        stored = self._settings.get("operator_hash") or ""
        if not stored:
            if len(password or "") < 4:
                return _err("Задайте пароль администратора: не короче 4 символов")
            self._settings.set("operator_hash", secure.hash_password(password))
        self._settings.set("operator_mode", True)
        return self.operator_state()

    def operator_exit(self, password: str) -> Dict[str, Any]:
        stored = self._settings.get("operator_hash") or ""
        if stored and not secure.check_password(password or "", stored):
            return _err("Неверный пароль администратора")
        self._settings.set("operator_mode", False)
        return self.operator_state()

    def operator_password(self, old: str, new: str) -> Dict[str, Any]:
        stored = self._settings.get("operator_hash") or ""
        if stored and not secure.check_password(old or "", stored):
            return _err("Неверный текущий пароль администратора")
        if new and len(new) < 4:
            return _err("Пароль администратора: не короче 4 символов")
        self._settings.set("operator_hash", secure.hash_password(new) if new else "")
        return self.operator_state()

    # ------------------------------------------------------------ telegram
    def tg_status(self) -> Dict[str, Any]:
        st = self._bot.status()
        tok = self._settings.get("tg_token") or ""
        return {**st, "enabled": bool(self._settings.get("tg_enabled")), "token_set": bool(tok),
                "token_hint": (tok[:6] + "…" + tok[-4:]) if len(tok) > 12 else "",
                "code": self._settings.get("tg_code") or "", "notify": self._settings.get("tg_notify") or []}

    def tg_save(self, data: Dict[str, Any]) -> Dict[str, Any]:
        upd: Dict[str, Any] = {}
        if "token" in data and str(data["token"]).strip():
            tok = str(data["token"]).strip()
            if not re.fullmatch(r"\d{5,}:[\w-]{30,}", tok):
                return _err("Это не похоже на токен бота: его выдаёт @BotFather, вид 123456:ABC…")
            if tok != self._settings.get("tg_token"):
                upd.update(tg_token=tok, tg_chat="")
        if "enabled" in data:
            upd["tg_enabled"] = bool(data["enabled"])
        if "notify" in data:
            upd["tg_notify"] = [k for k in data["notify"] if k in ("error", "proxy", "task", "scenario")]
        if upd.get("tg_enabled") and not (upd.get("tg_token") or self._settings.get("tg_token")):
            return _err("Сначала вставьте токен бота")
        if not self._settings.get("tg_chat") and not self._settings.get("tg_code"):
            upd["tg_code"] = uuid_hex()[:6].upper()
        self._settings.update(**upd)
        self._bot.restart()
        return _ok(telegram=self.tg_status())

    def tg_unbind(self) -> Dict[str, Any]:
        self._settings.update(tg_chat="", tg_code=uuid_hex()[:6].upper())
        return _ok(telegram=self.tg_status())

    def tg_test(self) -> Dict[str, Any]:
        if not self._settings.get("tg_chat"):
            return _err("Чат ещё не привязан: отправьте боту /start с кодом")
        ok = self._bot.send("✅ RRK Browser: проверка связи")
        return _ok() if ok else _err(self._bot.error or "Не отправилось")

    def _tg_command(self, cmd: str, arg: str) -> Any:
        """Runs in the bot thread, also while the app is locked with a password."""
        if self._sealed():
            return "Данные зашифрованы мастер-паролем: откройте приложение и введите пароль"
        prev = getattr(self._trusted, "ok", False)
        self._trusted.ok = True
        try:
            return self._tg_do(cmd, arg)
        finally:
            self._trusted.ok = prev

    def _tg_do(self, cmd: str, arg: str) -> Any:
        allp = self._profiles.all()
        allp = sorted(allp, key=lambda p: p.num)

        def line(p: Profile) -> str:
            st = self._status.get(p.id, "")
            ip = f" · {p.last_ip} {p.last_country}".rstrip() if p.last_ip else ""
            return f"#{p.num} {p.name}{ip}" + (f"\n   {st}" if st and self._launcher.is_running(p.id) else "")

        def one() -> Profile:
            if not arg and len(allp) == 1:
                return allp[0]  # the only profile: no need to name it
            found = telegram.pick(allp, arg)
            if not found:
                head = f"Профиль «{arg}» не найден." if arg else f"Укажите профиль: /{cmd} {allp[0].num if allp else 1} или /{cmd} {allp[0].name if allp else 'имя'}"
                return_list = "\n".join(line(p) for p in allp[:40])
                raise ValueError(head + ("\n\n" + return_list if return_list else "\n\nПрофилей пока нет"))
            if len(found) > 1:
                raise ValueError("Подходит несколько:\n" + "\n".join(line(p) for p in found[:15]))
            return found[0]

        if cmd == "list":
            run = [p for p in allp if self._launcher.is_running(p.id)]
            head = f"Запущено {len(run)} из {len(allp)}"
            q = len(self._queue)
            return head + (f", в очереди {q}" if q else "") + ("\n\n" + "\n".join(line(p) for p in run) if run else "")
        if cmd == "find":
            found = telegram.pick(allp, arg) if arg else allp
            return "\n".join(line(p) for p in found[:40]) or "Ничего не найдено"
        if cmd == "run":
            p = one()
            res = self.launch([p.id])
            return f"▶️ {p.name}: " + ("в очереди" if res.get("queued") else "запускаю") if res.get("ok") else res.get("error")
        if cmd == "stop":
            p = one()
            self.stop([p.id])
            return f"⏹ {p.name}: останавливаю"
        if cmd == "stopall":
            n = len(self._launcher.running_ids())
            self.stop_all()
            return f"⏹ Останавливаю все: {n}"
        if cmd == "shot":
            p = one()
            s = self._launcher.session(p.id)
            if not s or not s.ready.is_set():
                return f"{p.name} не запущен"
            data, url = s.command("shot", timeout=40)
            return data, f"{p.name} · {url}"
        if cmd == "ip":
            p = one()
            self._check_profile(p.id)
            return f"{p.name}: {self._status.get(p.id, '')}"
        if cmd == "scn":
            sname, _, parg = arg.partition("|")
            scn = next((s for s in scenarios.list_all() if s["name"].lower() == sname.strip().lower()), None)
            if not scn:
                return "Сценарий не найден. Есть: " + ", ".join(s["name"] for s in scenarios.list_all())
            arg = parg.strip()
            p = one()
            res = self.run_scenario([p.id], scn["id"])
            return f"▶️ {p.name}: сценарий «{scn['name']}»" if res.get("ok") else res.get("error")
        return "Неизвестная команда. /help"
