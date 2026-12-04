"""Saved proxies, their rent and proxy sources (provider list URLs)."""
from __future__ import annotations

from .common import (
    Any,
    Dict,
    List,
    Profile,
    _days_left,
    _err,
    _hide_auth,
    _ok,
    _proxy_info,
    check_proxy,
    datetime,
    json,
    netinfo,
    parse_proxy,
    re,
    time,
    traceback,
    uuid_hex,
)


class ProxiesMixin:
    """Part of Api (see app/api.py): attributes that are not API methods start with \"_\"."""

    # ------------------------------------------------------------ proxies
    def test_proxy(self, text: str, default_type: str = "http") -> Dict[str, Any]:
        try:
            ip, cc, tz = check_proxy(parse_proxy(text, default_type))
            return _ok(ip=ip, country=cc, timezone=tz)
        except Exception as exc:  # noqa: BLE001
            return _err(str(exc))

    def check_profiles(self, ids: List[str]) -> Dict[str, Any]:
        for pid in ids:
            if p := self._profiles.get(pid):
                self._status[pid] = "проверка прокси…"
                self._pool.submit(self._check_profile, p.id)
        return _ok()

    def _check_profile(self, pid: str) -> None:
        p = self._profiles.get(pid)
        if not p:
            return
        try:
            q = netinfo.check_full(parse_proxy(p.proxy) if p.proxy else None)
            with self._lock:
                self._note_ip(p, q["ip"], q["country"])
            if not self._launcher.is_running(pid):
                kind = {"mobile": "мобильный", "residential": "резидентный", "datacenter": "серверный"}.get(q.get("kind", ""), "")
                extra = " · ".join(x for x in (f"{q['ms']} мс", kind, q.get("isp", ""),
                                               "в базах прокси" if q.get("flagged") else "") if x)
                self._status[pid] = f"прокси OK · {q['ip']} {q['country']} {q['timezone']} · {extra}".strip()
        except Exception as exc:  # noqa: BLE001
            if not self._launcher.is_running(pid):
                self._status[pid] = f"ошибка прокси: {exc}"[:160]

    def change_ip(self, pid: str) -> Dict[str, Any]:
        p = self._profiles.get(pid)
        if not p or not p.change_ip_url:
            return _err("У профиля не задана ссылка смены IP (вкладка «Прокси»)")
        old = p.last_ip
        self._status[pid] = "смена IP…"

        def work():
            import time

            import requests

            try:
                r = requests.get(p.change_ip_url, timeout=30)
                r.raise_for_status()
                time.sleep(3)  # mobile proxies need a moment to reconnect
                self._check_profile(pid)
                fresh = self._profiles.get(pid)
                if fresh and not self._launcher.is_running(pid):
                    changed = fresh.last_ip and fresh.last_ip != old
                    self._status[pid] = (f"IP сменён: {old or '?'} → {fresh.last_ip}" if changed
                                        else self._status.get(pid, ""))
            except Exception as exc:  # noqa: BLE001
                self._status[pid] = f"ошибка смены IP: {exc}"[:160]

        self._pool.submit(work)
        return _ok()

    def list_proxies(self) -> List[Dict[str, Any]]:
        used: Dict[str, int] = {}
        for p in self._profiles.all():
            if p.proxy:
                used[p.proxy] = used.get(p.proxy, 0) + 1
        hide = self._settings.get("operator_mode") and not getattr(self._trusted, "ok", False)
        return [{**it, **(_proxy_info(it["url"]) or {}), "profiles": used.get(it["url"], 0),
                 "days_left": _days_left(it.get("expires")),
                 **({"url": _hide_auth(it["url"])} if hide else {})}
                for it in self._proxies.all()]

    def set_proxy_rent(self, ids: List[str], data: Dict[str, Any]) -> Dict[str, Any]:
        """Price and paid-until date of saved proxies (one or many). Empty values clear them."""
        data = data or {}
        upd: Dict[str, Any] = {}
        if "price" in data:
            raw = str(data.get("price") or "").replace(",", ".").replace(" ", "")
            try:
                price = round(float(raw), 2) if raw else 0
            except ValueError:
                return _err("Цена: укажите число")
            if price < 0:
                return _err("Цена не может быть отрицательной")
            upd["price"] = price
        if "currency" in data:
            upd["currency"] = str(data.get("currency") or "").strip()[:5]
        if "expires" in data:
            exp = str(data.get("expires") or "").strip()
            if exp:
                try:
                    exp = datetime.strptime(exp[:10], "%Y-%m-%d").date().isoformat()
                except ValueError:
                    return _err("Дата окончания: формат ГГГГ-ММ-ДД")
            upd["expires"] = exp
        if not upd:
            return _err("Нечего сохранять")
        known = {it["id"] for it in self._proxies.all()}
        n = 0
        for pid in ids or []:
            if pid in known:
                self._proxies.update(pid, **upd)
                n += 1
        return _ok(count=n)

    def _rent_loop(self) -> None:
        """Hourly: a reminder (Telegram and the app) one day before a proxy's paid period ends."""
        while True:
            try:
                self._rent_check()
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            time.sleep(3600)

    def _rent_check(self) -> List[str]:
        due = []
        for it in self._proxies.all():
            left = _days_left(it.get("expires"))
            if left is None or left > 1 or it.get("rent_notified") == it["expires"]:
                continue
            info = _proxy_info(it["url"]) or {}
            name = it.get("name") or f"{info.get('host', '')}:{info.get('port', '')}"
            when = "истёк" if left < 0 else "истекает сегодня" if left == 0 else "истекает завтра"
            due.append(f"{name}: срок аренды {when} ({it['expires']})")
            self._proxies.update(it["id"], rent_notified=it["expires"])
        if due:
            text = "⏰ Продлите прокси:\n" + "\n".join(due[:20]) + (f"\nи ещё {len(due) - 20}" if len(due) > 20 else "")
            try:
                self._bot.notify("proxy", text)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
        return due

    def import_proxies(self, text: str, default_type: str = "http",
                       create_profiles: bool = False, prefix: str = "Профиль") -> Dict[str, Any]:
        lines = [l.strip() for l in (text or "").splitlines() if l.strip() and not l.startswith("#")]
        urls, bad = [], []
        for l in lines:
            try:
                urls.append(parse_proxy(l, default_type).url())
            except ValueError:
                bad.append(l)
        if bad:
            return _err("Не разобраны строки: " + "; ".join(bad[:5]))
        for u in urls:
            self._proxies.add(u)
        if create_profiles:
            start = len(self._profiles.all()) + 1
            for i, u in enumerate(urls):
                self._profiles.create(Profile(name=f"{prefix or 'Профиль'} {start + i}", proxy=u))
        return _ok(count=len(urls))

    def check_proxies(self, ids: List[str]) -> Dict[str, Any]:
        items = {it["id"]: it for it in self._proxies.all()}
        for pid in ids:
            if pid in items:
                self._proxies.update(pid, status="checking")
                self._pool.submit(self._check_saved, items[pid])
        return _ok()

    def _check_saved(self, it: Dict[str, Any]) -> None:
        now = datetime.now().strftime("%H:%M")
        try:
            q = netinfo.check_full(parse_proxy(it["url"]))
            hist = ([q["ip"]] + [x for x in it.get("ips") or [] if x != q["ip"]])[:10]
            self._proxies.update(it["id"], ip=q["ip"], country=q["country"], timezone=q["timezone"], status="ok",
                                 checked=now, error="", ms=q["ms"], isp=q.get("isp", ""), kind=q.get("kind", ""),
                                 flagged=q.get("flagged", False), ips=hist, ok_count=int(it.get("ok_count") or 0) + 1)
        except Exception as exc:  # noqa: BLE001
            self._proxies.update(it["id"], status="error", error=str(exc)[:160], checked=now,
                                 fail_count=int(it.get("fail_count") or 0) + 1)

    def update_proxy(self, pid: str, text: str, default_type: str = "http") -> Dict[str, Any]:
        """Change a saved proxy; profiles that use it get the new one too."""
        try:
            info = parse_proxy(text, default_type if default_type in ("http", "socks5", "socks4") else "http")
        except ValueError as exc:
            return _err(str(exc))
        if not info:
            return _err("Введите прокси")
        new = info.url()
        with self._lock:
            items = self._proxies.all()
            cur = next((it for it in items if it["id"] == pid), None)
            if not cur:
                return _err("Прокси не найден")
            if any(it["url"] == new and it["id"] != pid for it in items):
                return _err("Такой прокси уже есть в списке")
            old = cur["url"]
            self._proxies.update(pid, url=new, status="", ip="", country="", timezone="", error="", checked="",
                                 ms=0, isp="", kind="", flagged=False)
            n = 0
            for p in self._profiles.all():
                if p.proxy == old:
                    p.proxy = new
                    self._profiles.save(p)
                    p.log_event("proxy", f"Прокси изменён на {info.host}:{info.port}")
                    n += 1
        return _ok(profiles=n)

    def delete_proxies(self, ids: List[str]) -> Dict[str, Any]:
        self._proxies.delete(ids)
        return _ok()

    # ------------------------------------------------------------ proxy sources (provider list URLs)
    def list_proxy_sources(self) -> List[Dict[str, Any]]:
        counts: Dict[str, int] = {}
        for it in self._proxies.all():
            if it.get("source"):
                counts[it["source"]] = counts.get(it["source"], 0) + 1
        return [{**s, "count": counts.get(s["id"], 0)} for s in self._settings.get("proxy_sources") or []]

    def save_proxy_source(self, data: Dict[str, Any]) -> Dict[str, Any]:
        url = str(data.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            return _err("Ссылка должна начинаться с http:// или https://")
        try:
            every = max(0, min(10080, int(data.get("every") or 0)))
        except (TypeError, ValueError):
            every = 0
        kind = data.get("type") if data.get("type") in ("http", "socks5", "socks4") else "http"
        with self._lock:
            items = list(self._settings.get("proxy_sources") or [])
            sid = str(data.get("id") or "")
            cur = next((s for s in items if s["id"] == sid), None)
            if cur is None:
                cur = {"id": uuid_hex(), "fetched": "", "error": ""}
                items.append(cur)
            cur.update(name=str(data.get("name") or "").strip()[:60] or url.split("/")[2], url=url, type=kind, every=every)
            self._settings.set("proxy_sources", items)
        return self.fetch_proxy_source(cur["id"])

    def delete_proxy_source(self, sid: str, remove_proxies: bool = False) -> Dict[str, Any]:
        with self._lock:
            self._settings.set("proxy_sources", [s for s in self._settings.get("proxy_sources") or [] if s["id"] != sid])
            if remove_proxies:
                used = {p.proxy for p in self._profiles.all()}
                self._proxies.delete([it["id"] for it in self._proxies.all()
                                      if it.get("source") == sid and it["url"] not in used])
        return _ok()

    def fetch_proxy_source(self, sid: str) -> Dict[str, Any]:
        src = next((s for s in self._settings.get("proxy_sources") or [] if s["id"] == sid), None)
        if not src:
            return _err("Источник не найден")
        import requests

        now = datetime.now().isoformat(timespec="minutes")
        try:
            r = requests.get(src["url"], timeout=25)
            r.raise_for_status()
            text = r.text
            if text.lstrip().startswith(("[", "{")):  # JSON list of strings or {"proxies": [...]}
                d = json.loads(text)
                d = (d.get("proxies") or d.get("data") or []) if isinstance(d, dict) else d
                text = "\n".join(x if isinstance(x, str) else str(x.get("proxy") or x.get("url") or "") for x in d)
            urls, bad = [], 0
            for line in re.split(r"[\r\n,]+", text):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                try:
                    urls.append(parse_proxy(line, src["type"]).url())
                except ValueError:
                    bad += 1
            if not urls:
                raise ValueError("в ответе нет ни одного прокси" + (f" (не разобрано строк: {bad})" if bad else ""))
            urls = urls[:5000]
            with self._lock:
                used = {p.proxy for p in self._profiles.all()}
                fresh = set(urls)
                self._proxies.delete([it["id"] for it in self._proxies.all()
                                      if it.get("source") == sid and it["url"] not in fresh and it["url"] not in used])
                for u in urls:
                    self._proxies.add(u, source=sid)
            self._update_source(sid, fetched=now, error="")
            return _ok(count=len(urls), bad=bad)
        except Exception as exc:  # noqa: BLE001
            self._update_source(sid, fetched=now, error=str(exc)[:160])
            return _err(f"Источник «{src['name']}»: {exc}"[:200])

    def _update_source(self, sid: str, **values: Any) -> None:
        with self._lock:
            items = list(self._settings.get("proxy_sources") or [])
            for s in items:
                if s["id"] == sid:
                    s.update(values)
            self._settings.set("proxy_sources", items)

    def _sources_loop(self) -> None:
        while True:
            time.sleep(60)
            for s in self._settings.get("proxy_sources") or []:
                if not s.get("every"):
                    continue
                try:
                    last = datetime.fromisoformat(s["fetched"]) if s.get("fetched") else None
                except ValueError:
                    last = None
                if last is None or (datetime.now() - last).total_seconds() >= s["every"] * 60:
                    try:
                        self.fetch_proxy_source(s["id"])
                    except Exception:  # noqa: BLE001
                        traceback.print_exc()
