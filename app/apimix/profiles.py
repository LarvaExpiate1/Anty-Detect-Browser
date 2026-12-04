"""Profiles: list, create, edit, trash, journal, bulk edit, export/import, cookies, folders,
custom fields, templates, bulk create and import from tables or other antidetect browsers."""
from __future__ import annotations

from .common import (
    COLORS,
    EDITABLE,
    FIELD_NAMES,
    FIELD_TYPES,
    LIVE_EDIT,
    OS_CHOICES,
    TEMPLATE_KEYS,
    Any,
    Dict,
    List,
    Optional,
    Path,
    Profile,
    ProfileStore,
    _err,
    _hide_auth,
    _ok,
    _proxy_info,
    asdict,
    base64,
    cookies,
    copy,
    datetime,
    fpconfig,
    importer,
    json,
    parse_proxy,
    re,
    tempfile,
    threading,
    totp,
    traceback,
    uuid_hex,
)


class ProfilesMixin:
    """Part of Api (see app/api.py): attributes that are not API methods start with \"_\"."""

    # ------------------------------------------------------------ profiles: queries
    def _profile_json(self, p: Profile) -> Dict[str, Any]:
        d = asdict(p)
        running = self._launcher.is_running(p.id)
        st = self._status.get(p.id, "")
        queued = not running and any(q == p.id for q, _ in self._queue)
        s = self._launcher.sessions.get(p.id) if running else None
        d.update(proxy_info=_proxy_info(p.proxy), running=running, tabs=len(p.saved_tabs),
                 has_totp=bool(p.totp), traffic_now=s.traffic if s else 0,
                 state=self._state_of(running, st, queued), status_text=st)
        d.pop("saved_tabs")
        if self._settings.get("operator_mode") and not getattr(self._trusted, "ok", False):
            d.update(password="", totp="", proxy=_hide_auth(d["proxy"]), change_ip_url="•" if d["change_ip_url"] else "")
        return d

    @staticmethod
    def _state_of(running: bool, st: str, queued: bool) -> str:
        return ("queued" if queued else
                "running" if running and st.startswith("работает") else
                "starting" if running else
                "error" if st.startswith("ошибка") else
                "checking" if st.startswith(("проверка", "смена IP")) else "idle")

    def list_profiles(self) -> List[Dict[str, Any]]:
        return [self._profile_json(p) for p in self._profiles.all()]

    def get_state(self) -> Dict[str, Any]:
        """Cheap 1-second poll: everything comes from memory, no disk access."""
        if not self._unlocked:
            return {"locked": True, "profiles": {}, "setup": self._setup.status()}
        out = {}
        queued = {q for q, _ in self._queue}
        for p in self._profiles.all():
            running = self._launcher.is_running(p.id)
            st = self._status.get(p.id, "")
            out[p.id] = {"state": self._state_of(running, st, not running and p.id in queued), "status_text": st,
                         "running": running, "last_ip": p.last_ip, "last_country": p.last_country,
                         "launches": p.launches, "last_launch": p.last_launch}
        return {"profiles": out, "setup": self._setup.status(), "update": self._updater.status(),
                "backup": dict(self._backup_state), "bulk": dict(self._bulk_state),
                "sync": self._sync_state(), "record": self.record_state(),
                "cloud": {"busy": self._cloud["busy"], "message": self._cloud["message"], "error": self._cloud["error"]}}

    def fp_defaults(self) -> Dict[str, Any]:
        return dict(fpconfig.DEFAULTS)

    def list_gpus(self, os_name: str) -> List[Dict[str, str]]:
        try:
            return fpconfig.list_gpus(os_name)
        except Exception:  # noqa: BLE001  camoufox not ready yet
            return []

    def fingerprint(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        return p.fingerprint_info() if p else {"error": "профиль не найден"}

    # ------------------------------------------------------------ profiles: changes
    def _clean(self, data: Dict[str, Any]) -> Dict[str, Any]:
        d = {k: v for k, v in (data or {}).items() if k in EDITABLE}
        if "name" in d:
            d["name"] = str(d["name"]).strip()
        if "tags" in d:
            tags = d["tags"].split(",") if isinstance(d["tags"], str) else d["tags"]
            d["tags"] = list(dict.fromkeys(t.strip() for t in tags if str(t).strip()))
        if d.get("proxy"):
            d["proxy"] = parse_proxy(d["proxy"], data.get("proxy_type") or "http").url()
        if "fp" in d:
            d["fp"] = fpconfig.normalize(d["fp"] if isinstance(d["fp"], dict) else {})
        if d.get("os") and d["os"] not in OS_CHOICES:
            raise ValueError("Неизвестная ОС")
        for k in ("login", "password", "totp", "status"):
            if k in d:
                d[k] = str(d[k] or "").strip() if k != "password" else str(d[k] or "")
        if d.get("totp") and not totp.valid(d["totp"]):
            raise ValueError("Ключ 2FA: нужен base32 (буквы A-Z и цифры 2-7) или ссылка otpauth://")
        if "fields" in d:
            d["fields"] = self._clean_fields(d["fields"])
        if "engine" in d and d["engine"] not in ("camoufox", "chromium"):
            raise ValueError("Движок: camoufox или chromium")
        if "rotation" in d and d["rotation"] not in ("", "launch", "hours"):
            raise ValueError("Ротация прокси: неизвестный режим")
        if "rotation_hours" in d:
            try:
                d["rotation_hours"] = max(1, min(24 * 30, int(d["rotation_hours"])))
            except (TypeError, ValueError):
                raise ValueError("Ротация прокси: часы — это число") from None
        if "rotation_country" in d:
            d["rotation_country"] = str(d["rotation_country"] or "").strip().upper()[:2]
        if "rotation_pool" in d:
            d["rotation_pool"] = str(d["rotation_pool"] or "")
        if d.get("status") and d["status"] not in {s["name"] for s in self._settings.get("statuses")}:
            d["status"] = ""
        if "color" in d and d["color"] not in COLORS:
            d["color"] = ""
        for k in ("start_url", "change_ip_url"):
            v = str(d.get(k) or "").strip()
            if v and "://" not in v:
                v = "https://" + v
            if k in d:
                d[k] = v
        return d

    def create_profile(self, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            d = self._clean(data)
            if data.get("template"):
                tpl = self._find_template(str(data["template"]))
                if not tpl:
                    return _err(f"Шаблон «{data['template']}» не найден")
                d = {**self._clean(copy.deepcopy(tpl["data"])), **d}
            if not d.get("name"):
                return _err("Введите название профиля")
            fpconfig.check_gpu(fpconfig.normalize(d.get("fp")), d.get("os") or "windows")
            jar = self._parse_cookie_field(data)
            p = self._profiles.create(Profile(**d))
            if p.proxy:
                self._proxies.add(p.proxy)
            if jar:
                cookies.queue_import(p.cookies_import_path, jar)
                p.log_event("cookies", f"Импорт cookies при создании: {len(jar)}")
            return _ok(profile=self._profile_json(p), cookies=len(jar))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    @staticmethod
    def _parse_cookie_field(data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Cookies pasted in the profile editor or sent to the REST API (JSON, Netscape or header text)."""
        raw = data.get("cookies") if isinstance(data, dict) else None
        if not raw:
            return []
        text = raw if isinstance(raw, str) else json.dumps(raw)
        if not text.strip():
            return []
        try:
            jar = cookies.parse_cookies(text)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Не удалось разобрать cookies: {exc}") from None
        if not jar:
            raise ValueError("Cookies: в тексте не найдено ни одной cookie")
        return jar

    def update_profile(self, pid: str, data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            jar = self._parse_cookie_field(data)
            data = {k: v for k, v in (data or {}).items() if k != "cookies"}
            with self._lock:
                p = self._profiles.get(pid)
                if not p:
                    return _err("Профиль не найден")
                d = self._clean(data)
                running = self._launcher.is_running(pid)
                if running and set(d) - LIVE_EDIT:
                    if any((fpconfig.normalize(p.fp) if k == "fp" else getattr(p, k)) != v for k, v in d.items()
                           if k not in LIVE_EDIT):
                        return _err("Профиль запущен: остановите его, чтобы менять прокси и отпечаток")
                if "name" in d and not d["name"]:
                    return _err("Введите название профиля")
                old_os, old_screen = p.os, fpconfig.normalize(p.fp)
                old_screen = (old_screen["screen"], old_screen["screen_value"])
                fpconfig.check_gpu(fpconfig.normalize(d.get("fp", p.fp)), d.get("os") or p.os)
                backup_fp = {k: getattr(p, k) for k in d}
                for k, v in d.items():
                    setattr(p, k, v)
                new_screen = fpconfig.normalize(p.fp)
                if p.os != old_os or (new_screen["screen"], new_screen["screen_value"]) != old_screen:
                    try:
                        p.regenerate_fingerprint()
                    except Exception:
                        for k, v in backup_fp.items():  # keep the old settings if no fingerprint fits
                            setattr(p, k, v)
                        raise
                self._profiles.save(p)
                if p.proxy:
                    self._proxies.add(p.proxy)
                changed = [FIELD_NAMES.get(k, k) for k, v in backup_fp.items() if k != "pinned" and
                           (fpconfig.normalize(v) if k == "fp" else v) != getattr(p, k)]
                if changed:
                    p.log_event("edit", "Изменено: " + ", ".join(changed))
                if jar:  # only once the profile was saved: a rejected edit must not leave cookies queued
                    cookies.queue_import(p.cookies_import_path, jar)
                    p.log_event("cookies", f"Импорт cookies: {len(jar)}")
                    self._push_cookies(pid)
            return _ok(profile=self._profile_json(p), cookies=len(jar), live=bool(jar) and running)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def toggle_pin(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        p.pinned = not p.pinned
        self._profiles.save(p)
        return _ok(pinned=p.pinned)

    def delete_profiles(self, ids: List[str]) -> Dict[str, Any]:
        n = 0
        for pid in ids:
            p = self._profiles.get(pid)
            if p and not self._launcher.is_running(pid):
                if p.sync_rev:  # delete it in the sync storage too
                    self._settings.set("sync_deleted", list(self._settings.get("sync_deleted") or []) + [pid])
                self._profiles.trash(p)
                self._status.pop(pid, None)
                n += 1
        return _ok(count=n)

    # ------------------------------------------------------------ trash
    def list_trash(self) -> List[Dict[str, Any]]:
        return ProfileStore.list_trash()

    def restore_trash(self, keys: List[str]) -> Dict[str, Any]:
        n, errors = 0, []
        for key in keys:
            try:
                p = self._profiles.restore_trash(key)
                if p.sync_rev:  # deleted in the storage: it comes back as a new synced profile
                    p.sync_rev, p.sync_at = 0, ""
                    self._profiles.save(p)
                    self._settings.set("sync_deleted", [x for x in self._settings.get("sync_deleted") or [] if x != p.id])
                n += 1
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
        return _ok(count=n) if not errors else _err("; ".join(errors[:3]))

    def purge_trash(self, keys: Optional[List[str]] = None) -> Dict[str, Any]:
        """Delete for good: the given trash entries, or everything."""
        return _ok(count=ProfileStore.purge_trash(0, keys=list(keys) if keys else None))

    # ------------------------------------------------------------ statuses, account data, journal
    def save_statuses(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        out, seen = [], set()
        for it in items or []:
            name = str(it.get("name") or "").strip()[:30]
            color = it.get("color") if it.get("color") in COLORS[1:] else COLORS[1]
            if name and name.lower() not in seen:
                seen.add(name.lower())
                out.append({"name": name, "color": color})
        renames = {str(it.get("old")): str(it.get("name")).strip() for it in items or []
                   if it.get("old") and it.get("name") and it.get("old") != it.get("name")}
        with self._lock:
            self._settings.set("statuses", out[:20])
            names = {s["name"] for s in out}
            for p in self._profiles.all():
                new = renames.get(p.status, p.status)
                if new not in names:
                    new = ""
                if new != p.status:
                    p.status = new
                    self._profiles.save(p)
        return _ok(statuses=out)

    def set_status(self, ids: List[str], name: str) -> Dict[str, Any]:
        return self._apply_status(ids, name)

    def _apply_status(self, ids: List[str], name: str) -> Dict[str, Any]:
        if name and name not in {s["name"] for s in self._settings.get("statuses")}:
            return _err("Нет такого статуса")
        with self._lock:
            for pid in ids:
                if (p := self._profiles.get(pid)) and p.status != name:
                    p.status = name
                    self._profiles.save(p)
                    p.log_event("status", f"Статус: {name or 'без статуса'}")
        return _ok(count=len(ids))

    def totp_code(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p or not p.totp:
            return _err("У профиля нет ключа 2FA")
        try:
            code, left = totp.code(p.totp)
            return _ok(code=code, left=left)
        except ValueError as exc:
            return _err(str(exc))

    def preview_totp(self, secret: str) -> Dict[str, Any]:
        try:
            code, left = totp.code(secret)
            return _ok(code=code, left=left)
        except ValueError as exc:
            return _err(str(exc))

    def journal(self, pid: str) -> List[Dict[str, Any]]:
        p = self._profiles.get(pid)
        return p.journal() if p else []

    # ------------------------------------------------------------ bulk edit
    def bulk_update(self, ids: List[str], data: Dict[str, Any]) -> Dict[str, Any]:
        """Change only the fields present in `data` on many profiles.
        tags_mode: add | remove | replace; proxies: list spread round-robin ("proxy" = one for all);
        fp: only the given fingerprint switches change."""
        data = dict(data or {})
        try:
            proxies: List[str] = []
            if data.get("proxies"):
                for line in data["proxies"] if isinstance(data["proxies"], list) else str(data["proxies"]).splitlines():
                    if line.strip():
                        proxies.append(parse_proxy(line, data.get("proxy_type") or "http").url())
            elif "proxy" in data:
                proxies = [parse_proxy(data["proxy"], data.get("proxy_type") or "http").url() if data["proxy"] else ""]
            simple = self._clean({k: data[k] for k in ("folder", "status", "color", "os", "start_url", "notes",
                                                       "locale", "geoip", "block_webrtc", "block_images",
                                                       "restore_tabs", "use_extensions", "economy", "rotation",
                                                       "rotation_hours", "rotation_pool", "rotation_country")
                                   if k in data})
            tags = self._clean({"tags": data["tags"]})["tags"] if "tags" in data else None
            fp_patch = {k: v for k, v in (data.get("fp") or {}).items() if k in fpconfig.DEFAULTS}
            raw_fields = data.get("fields") or {}
            fields_patch = self._clean_fields({k: v for k, v in raw_fields.items() if str(v or "").strip()})
            fields_patch.update({k: "" for k, v in raw_fields.items() if not str(v or "").strip()
                                 and k in self._field_map()})
            if fp_patch:
                fpconfig.normalize(fp_patch)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        mode = data.get("tags_mode") or "add"
        changed, skipped = 0, []
        with self._lock:
            for i, pid in enumerate(ids):
                p = self._profiles.get(pid)
                if not p:
                    continue
                running = self._launcher.is_running(pid)
                upd: Dict[str, Any] = dict(simple)
                if proxies:
                    upd["proxy"] = proxies[i % len(proxies)]
                if tags is not None:
                    upd["tags"] = (list(dict.fromkeys(p.tags + tags)) if mode == "add" else
                                   [t for t in p.tags if t not in tags] if mode == "remove" else tags)
                if fp_patch:
                    upd["fp"] = {**fpconfig.normalize(p.fp), **fp_patch}
                if fields_patch:
                    merged = {**p.fields, **fields_patch}
                    upd["fields"] = {k: v for k, v in merged.items() if v}
                if running and set(upd) - LIVE_EDIT:
                    skipped.append(p.name)
                    continue
                if not upd:
                    continue
                res = self.update_profile(pid, upd)
                if not res.get("ok"):
                    skipped.append(f"{p.name}: {res['error']}")
                    continue
                changed += 1
        msg = f"Изменено профилей: {changed}"
        if skipped:
            msg += f". Пропущено {len(skipped)} (запущены или ошибка): " + "; ".join(skipped[:3])
        return _ok(count=changed, message=msg, skipped=len(skipped))

    def clone_profiles(self, ids: List[str]) -> Dict[str, Any]:
        for pid in ids:
            if p := self._profiles.get(pid):
                self._profiles.clone(p)
        return _ok()

    def regenerate_fingerprints(self, ids: List[str]) -> Dict[str, Any]:
        n = 0
        for pid in ids:
            p = self._profiles.get(pid)
            if p and not self._launcher.is_running(pid):
                p.regenerate_fingerprint()
                n += 1
        return _ok(count=n)

    def clear_tabs(self, pid: str) -> Dict[str, Any]:
        if p := self._profiles.get(pid):
            p.saved_tabs = []
            self._profiles.save(p)
        return _ok()

    def open_folder(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        return self._open_path(p.dir) if p else _err("Профиль не найден")

    # ------------------------------------------------------------ export / import
    def export_profile(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        try:
            safe = "".join(c if c.isalnum() or c in " -_" else "_" for c in p.name).strip() or p.id
            dest = self._dialog("save", save_filename=f"{safe}.antyprofile.zip",
                                file_types=("Профиль (*.zip)",))
            if not dest:
                return _ok(cancelled=True)
            self._profiles.export_zip(p, Path(dest))
            return _ok(path=dest)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def pick_import_profiles(self) -> Dict[str, Any]:
        """Native file dialog: the file is read from disk, nothing big passes through the UI bridge."""
        try:
            files = self._dialog_many(file_types=("Профиль (*.zip)", "Все файлы (*.*)"))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        if not files:
            return _ok(cancelled=True)
        done, errors = [], []
        for f in files:
            try:
                done.append(self._profiles.import_zip(Path(f)).name)
            except KeyError:
                errors.append(f"{Path(f).name}: это не экспорт профиля")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{Path(f).name}: {exc}")
        return {"ok": not errors or bool(done), "names": done, "errors": errors,
                "error": "; ".join(errors)}

    def import_profile_data(self, filename: str, b64: str) -> Dict[str, Any]:
        """Import from a file picked in the page (<input type=file>)."""
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / "p.zip"
                f.write_bytes(base64.b64decode(b64))
                p = self._profiles.import_zip(f)
            return _ok(profile=self._profile_json(p))
        except KeyError:
            return _err("В архиве нет profile.json: это не экспорт профиля")
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    # ------------------------------------------------------------ cookies
    def import_cookies(self, ids: List[str], text: str) -> Dict[str, Any]:
        try:
            parsed = cookies.parse_cookies(text)
        except Exception as exc:  # noqa: BLE001
            return _err(f"Не удалось разобрать cookies: {exc}")
        live = 0
        for pid in ids:
            if p := self._profiles.get(pid):
                cookies.queue_import(p.cookies_import_path, parsed)
                live += self._push_cookies(pid)
                p.log_event("cookies", f"Импорт cookies: {len(parsed)}")
        return _ok(count=len(parsed), live=live)

    def _push_cookies(self, pid: str) -> bool:
        """A running profile takes queued cookies at once (its session thread applies them)."""
        s = self._launcher.session(pid)
        if s:
            s.post("apply_cookies")
        return bool(s)

    def export_cookies(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        if self._launcher.is_running(pid):
            r = self._api_command(pid, "cookies")
            if r.get("ok"):
                data = r.get("result") or []
                return _ok(count=len(data), text=json.dumps(data, ensure_ascii=False, indent=2))
        if p.engine == "chromium":
            return _err("Cookies профиля Chromium выгружаются из открытого окна: запустите профиль")
        try:
            data = cookies.export_cookies(p.browser_dir)
            return _ok(count=len(data), text=json.dumps(data, ensure_ascii=False, indent=2))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def save_text(self, filename: str, text: str) -> Dict[str, Any]:
        try:
            dest = self._dialog("save", save_filename=filename)
            if not dest:
                return _ok(cancelled=True)
            Path(dest).write_text(text, encoding="utf-8")
            return _ok(path=dest)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    # ------------------------------------------------------------ bulk create from a template
    def bulk_create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if self._bulk_state["busy"]:
            return _err("Профили уже создаются")
        try:
            count = int(data.get("count") or 0)
        except (TypeError, ValueError):
            return _err("Количество: нужно число")
        if not 1 <= count <= 500:
            return _err("Количество: от 1 до 500")
        os_choice = data.get("os") or "windows"
        if os_choice not in OS_CHOICES + ["mix"]:
            return _err("Неизвестная ОС")
        base = self._template_base(data.get("template_id") or "")
        try:
            extra = self._clean({k: data[k] for k in ("folder", "tags", "start_url", "color") if data.get(k)})
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        base.update(extra)
        mode = data.get("proxies_mode") or "none"
        proxies: List[str] = []
        if mode == "saved":
            proxies = [it["url"] for it in self._proxies.all() if it.get("status") != "error"]
            if not proxies:
                return _err("В списке прокси нет рабочих прокси")
        elif mode == "list":
            bad = []
            for line in str(data.get("proxies_text") or "").splitlines():
                if line.strip() and not line.strip().startswith("#"):
                    try:
                        proxies.append(parse_proxy(line, data.get("proxy_type") or "http").url())
                    except ValueError:
                        bad.append(line.strip())
            if bad:
                return _err("Не разобраны строки: " + "; ".join(bad[:5]))
            if not proxies:
                return _err("Вставьте прокси, по одному на строку")
        prefix = str(data.get("prefix") or "Профиль").strip()
        try:
            start = int(data.get("start") or len(self._profiles.all()) + 1)
        except (TypeError, ValueError):
            start = len(self._profiles.all()) + 1
        rows = [{"name": f"{prefix} {start + i}", **({"proxy": proxies[i % len(proxies)]} if proxies else {})}
                for i in range(count)]
        self._bulk_make(base, rows, os_choice, bool(data.get("os")))
        return _ok()

    def _bulk_make(self, base: Dict[str, Any], rows: List[Dict[str, Any]], os_choice: str, os_given: bool) -> None:
        """Create one profile per row (row values override the template) in a background thread."""
        count = len(rows)
        self._bulk_state.update(busy=True, done=0, total=count, message=f"Создаю профили: 0/{count}")

        def work():
            import random

            made = 0
            try:
                for row in rows:
                    d = copy.deepcopy(base)
                    cookie_text = row.pop("cookies", "")
                    d.update(row)
                    d["os"] = random.choice(OS_CHOICES) if os_choice == "mix" else (
                        os_choice if os_given else d.get("os", "windows"))
                    fp = fpconfig.normalize(d.get("fp"))
                    if fp["webgl_info"] == "manual":
                        try:
                            fpconfig.check_gpu(fp, d["os"])
                        except ValueError:
                            fp["webgl_info"] = "auto"  # the template's GPU does not exist on this OS
                    d["fp"] = fp
                    p = self._profiles.create(Profile(**d))
                    if p.proxy:
                        self._proxies.add(p.proxy)
                    if cookie_text:
                        try:
                            cookies.queue_import(p.cookies_import_path, cookies.parse_cookies(cookie_text))
                        except Exception as exc:  # noqa: BLE001  the profile is still useful without cookies
                            p.log_event("error", f"cookies не разобраны: {exc}")
                    made += 1
                    self._bulk_state.update(done=made, message=f"Создаю профили: {made}/{count}")
                self._bulk_state["message"] = f"Создано профилей: {made}"
            except Exception as exc:  # noqa: BLE001
                traceback.print_exc()
                self._bulk_state["message"] = f"Ошибка после {made} профилей: {exc}"[:200]
            finally:
                self._bulk_state["busy"] = False

        threading.Thread(target=work, daemon=True, name="bulk-create").start()

    # ------------------------------------------------------------ accounts import
    _ACCOUNT_FIELDS = ("login", "password", "totp", "proxy", "cookies", "name", "notes", "skip")

    def parse_accounts(self, text: str, template: str, sep: str = ":") -> Dict[str, Any]:
        """Lines like "login:password:totp:proxy" -> rows. The last field takes the rest of the line,
        so a proxy "host:port:user:pass" or a JSON cookie array can come last with ":" as separator."""
        fields = [f.strip().lower() for f in re.split(r"[;:|,\s]+", template or "") if f.strip()]
        bad = [f for f in fields if f not in self._ACCOUNT_FIELDS]
        if not fields or bad:
            return _err("Шаблон: поля " + ", ".join(self._ACCOUNT_FIELDS[:-1]) + " и skip, например login:password:proxy")
        sep = {"tab": "\t", "space": " "}.get(sep, sep) or ":"
        rows, errors = [], []
        for n, line in enumerate((text or "").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(sep, len(fields) - 1)
            row: Dict[str, Any] = {}
            for f, v in zip(fields, parts):
                if f != "skip" and v.strip():
                    row[f] = v.strip()
            try:
                if row.get("proxy"):
                    row["proxy"] = parse_proxy(row["proxy"]).url()
                if row.get("totp") and not totp.valid(row["totp"]):
                    raise ValueError("ключ 2FA не base32")
                if row.get("cookies"):
                    raw = row["cookies"]
                    if not raw.lstrip().startswith(("[", "{")):
                        raw = base64.b64decode(raw).decode("utf-8")  # base64 cookies, as some shops sell them
                    cookies.parse_cookies(raw)
                    row["cookies"] = raw
            except Exception as exc:  # noqa: BLE001
                errors.append(f"строка {n}: {exc}")
                continue
            rows.append(row)
        return _ok(rows=rows, errors=errors[:20], bad=len(errors))

    def import_accounts(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if self._bulk_state["busy"]:
            return _err("Профили уже создаются")
        res = self.parse_accounts(data.get("text", ""), data.get("template", ""), data.get("sep", ":"))
        if not res["ok"]:
            return res
        if not res["rows"]:
            return _err("Нет ни одной подходящей строки" + (f": {res['errors'][0]}" if res["errors"] else ""))
        if len(res["rows"]) > 1000:
            return _err("Не больше 1000 аккаунтов за раз")
        base = self._template_base(data.get("template_id") or "")
        base.pop("notes", None)
        try:
            base.update(self._clean({k: data[k] for k in ("folder", "tags", "status", "start_url") if data.get(k)}))
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        prefix = str(data.get("prefix") or "Аккаунт").strip()
        rows = []
        for i, row in enumerate(res["rows"], 1):
            row = dict(row)
            row["name"] = (row.get("name") or row.get("login") or f"{prefix} {i}")[:80]
            rows.append(row)
        os_choice = data.get("os") or ""
        self._bulk_make(base, rows, os_choice or "windows", bool(os_choice))
        return _ok(count=len(rows), bad=res["bad"])

    # ------------------------------------------------------------ custom fields
    def _field_map(self) -> Dict[str, Dict[str, Any]]:
        return {f["id"]: f for f in self._settings.get("custom_fields") or []}

    def _clean_fields(self, values: Any) -> Dict[str, str]:
        """{field id: value} -> only known fields, values checked by the field type, empty ones dropped."""
        known = self._field_map()
        out: Dict[str, str] = {}
        for fid, v in (values or {}).items() if isinstance(values, dict) else []:
            f = known.get(fid)
            v = str(v if v is not None else "").strip()[:500]
            if not f or not v:
                continue
            if f["type"] == "number":
                n = v.replace(" ", "").replace("\u00a0", "").replace(",", ".")
                try:
                    float(n)
                except ValueError:
                    raise ValueError(f"Поле «{f['name']}»: нужно число") from None
                v = n
            elif f["type"] == "date":
                m = re.fullmatch(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", v)
                if m:
                    v = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v[:10]):
                    raise ValueError(f"Поле «{f['name']}»: нужна дата, например 2026-12-31")
                v = v[:10]
            elif f["type"] == "url" and "://" not in v:
                v = "https://" + v
            out[fid] = v
        return out

    def list_custom_fields(self) -> List[Dict[str, Any]]:
        return list(self._settings.get("custom_fields") or [])

    def save_custom_fields(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        out: List[Dict[str, Any]] = []
        names = set()
        for it in items or []:
            name = str(it.get("name") or "").strip()[:40]
            if not name:
                continue
            if name.lower() in names:
                return _err(f"Поле «{name}» указано дважды")
            names.add(name.lower())
            fid = str(it.get("id") or "")
            out.append({"id": fid if re.fullmatch(r"[0-9a-f]{6,12}", fid) else uuid_hex()[:8], "name": name,
                        "type": it.get("type") if it.get("type") in FIELD_TYPES else "text",
                        "table": bool(it.get("table", True))})
        if len(out) > 30:
            return _err("Не больше 30 полей")
        self._settings.set("custom_fields", out)
        return _ok(fields=out)

    def _fields_by_name(self, names: List[str]) -> Dict[str, str]:
        """Field ids for names (case-insensitive); missing text fields are created (import)."""
        fields = self.list_custom_fields()
        by = {f["name"].lower(): f["id"] for f in fields}
        new = [n for n in dict.fromkeys(names) if n.strip() and n.strip().lower()[:40] not in by]
        if new:
            res = self.save_custom_fields(fields + [{"name": n.strip(), "type": "text", "table": True} for n in new])
            if not res["ok"]:
                raise ValueError(res["error"])
            by = {f["name"].lower(): f["id"] for f in res["fields"]}
        return {n: by[n.strip().lower()[:40]] for n in names if n.strip()}

    # ------------------------------------------------------------ profile templates
    def list_templates(self) -> List[Dict[str, Any]]:
        return list(self._settings.get("templates") or [])

    def _find_template(self, key: str) -> Optional[Dict[str, Any]]:
        key = (key or "").removeprefix("tpl:")
        return next((t for t in self.list_templates() if t["id"] == key or t["name"].lower() == key.lower()), None)

    def save_template(self, name: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Save profile settings (the editor form, without the account and the proxy) as a template.
        A template with the same name is replaced."""
        name = str(name or "").strip()[:60]
        if not name:
            return _err("Введите название шаблона")
        try:
            d = self._clean({k: v for k, v in (data or {}).items() if k in TEMPLATE_KEYS})
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        tpls = self.list_templates()
        old = next((t for t in tpls if t["name"].lower() == name.lower()), None)
        if not old and len(tpls) >= 100:
            return _err("Не больше 100 шаблонов")
        tpl = {"id": old["id"] if old else uuid_hex(), "name": name, "data": d,
               "created": datetime.now().isoformat(timespec="seconds")}
        self._settings.set("templates", [t for t in tpls if t is not old] + [tpl])
        return _ok(template=tpl, replaced=bool(old))

    def template_from_profile(self, pid: str, name: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p:
            return _err("Профиль не найден")
        return self.save_template(name, {k: copy.deepcopy(getattr(p, k)) for k in TEMPLATE_KEYS})

    def delete_template(self, tid: str) -> Dict[str, Any]:
        self._settings.set("templates", [t for t in self.list_templates() if t["id"] != tid])
        return _ok()

    def _template_base(self, key: str) -> Dict[str, Any]:
        """Settings to start new profiles from: a saved template ("tpl:<id>") or an existing profile's id."""
        if not key:
            return {}
        if key.startswith("tpl:"):
            tpl = self._find_template(key)
            return copy.deepcopy(tpl["data"]) if tpl else {}
        p = self._profiles.get(key)
        if not p:
            return {}
        base = {k: copy.deepcopy(getattr(p, k)) for k in TEMPLATE_KEYS}
        base.pop("status", None)  # an account's own state
        return base

    # ------------------------------------------------------------ import from tables / other antidetects
    def table_load(self, filename: str, b64: str) -> Dict[str, Any]:
        try:
            rows = importer.read_table(filename, base64.b64decode(b64))
        except Exception as exc:  # noqa: BLE001
            return _err(f"Не удалось прочитать файл: {str(exc)[:200]}")
        heads = importer.headers_of(rows)
        mapping = importer.guess_mapping(heads)
        fields = {f["name"].lower(): f["name"] for f in self.list_custom_fields()}
        for h in heads:  # columns named like an existing custom field go there
            if not mapping[h] and h.strip().lower() in fields:
                mapping[h] = "field:" + fields[h.strip().lower()]
        self._table = {"name": filename, "rows": rows}
        samples = {h: next((str(r.get(h)) for r in rows if r.get(h)), "")[:80] for h in heads}
        return _ok(name=filename, count=len(rows), headers=heads, mapping=mapping, samples=samples,
                   targets=importer.TARGETS)

    def table_preview(self, mapping: Dict[str, str], default_type: str = "http") -> Dict[str, Any]:
        if not self._table:
            return _err("Сначала выберите файл")
        good, errors = importer.convert(self._table["rows"], mapping or {}, default_type)
        keys = ("name", "login", "proxy", "os", "folder", "status")
        return _ok(count=len(good), bad=len(errors), errors=errors[:10],
                   unnamed=sum(1 for r in good if not r.get("name")),
                   sample=[{k: r.get(k, "") for k in keys} | {"cookies": bool(r.get("cookies")),
                                                               "fields": len(r.get("fields") or {})}
                           for r in good[:5]])

    def table_import(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if self._bulk_state["busy"]:
            return _err("Профили уже создаются")
        if not self._table:
            return _err("Сначала выберите файл")
        good, errors = importer.convert(self._table["rows"], data.get("mapping") or {},
                                        data.get("proxy_type") or "http")
        if not good:
            return _err("Нет ни одной подходящей строки" + (f": {errors[0]}" if errors else ""))
        try:
            ids = self._fields_by_name([n for r in good for n in (r.get("fields") or {})])
            base = self._template_base(data.get("template_id") or "")
            base.update(self._clean({k: data[k] for k in ("folder", "status", "tags") if data.get(k)}))
            # unknown statuses from the other browser become statuses here
            statuses = list(self._settings.get("statuses") or [])
            have = {s["name"].lower() for s in statuses}
            for r in good:
                st = str(r.get("status") or "").strip()[:30]
                if st and st.lower() not in have and len(statuses) < 30:
                    statuses.append({"name": st, "color": "#8b93a7"})
                    have.add(st.lower())
            self._settings.set("statuses", statuses)
            prefix = str(data.get("prefix") or "Профиль").strip()
            rows = []
            for i, r in enumerate(good, 1):
                cookie_text = r.pop("cookies", "")
                if r.get("fields"):
                    r["fields"] = {ids[n]: v for n, v in r["fields"].items() if n in ids}
                try:
                    row = self._clean(r)
                except ValueError as exc:
                    errors.append(f"«{r.get('name') or i}»: {exc}")
                    continue
                for k in ("status", "folder"):
                    if not row.get(k):
                        row.pop(k, None)  # keep the default from the dialog
                if base.get("tags") and row.get("tags"):
                    row["tags"] = list(dict.fromkeys(base["tags"] + row["tags"]))
                row["name"] = row.get("name") or f"{prefix} {i}"
                if cookie_text:
                    row["cookies"] = cookie_text
                rows.append(row)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))
        if not rows:
            return _err("Нет ни одной подходящей строки" + (f": {errors[0]}" if errors else ""))
        os_choice = data.get("os") or ""
        self._bulk_make(base, rows, os_choice or "windows", bool(os_choice))
        self._table = None
        return _ok(count=len(rows), bad=len(errors), errors=errors[:10])

    # ------------------------------------------------------------ folders
    def set_folder(self, ids: List[str], folder: str) -> Dict[str, Any]:
        folder = str(folder or "").strip()[:60]
        with self._lock:
            for pid in ids:
                if p := self._profiles.get(pid):
                    p.folder = folder
                    self._profiles.save(p)
        return _ok(count=len(ids))

    def rename_folder(self, old: str, new: str) -> Dict[str, Any]:
        new = str(new or "").strip()[:60]
        with self._lock:
            for p in self._profiles.all():
                if p.folder == old:
                    p.folder = new
                    self._profiles.save(p)
        return _ok()
