"""1.5.0: daily counters, proxy rent, window groups, fixes from the fingerprint check, live cookies."""
from datetime import datetime, timedelta

from app import netinfo, stats
from app.storage import Profile


def test_daily_stats_record_and_rebuild(tmp_path):
    st = stats.DailyStats(tmp_path / "stats.json", statuses=lambda: [{"name": "Бан", "color": ""}])
    p = Profile(name="s")
    today = datetime.now().date().isoformat()
    for e in ({"t": today + "T10:00:00", "kind": "launch", "text": "Запуск"},
              {"t": today + "T10:01:00", "kind": "error", "text": "Упал"},
              {"t": today + "T10:02:00", "kind": "stop", "text": "Закрыт", "bytes": 1000},
              {"t": today + "T10:03:00", "kind": "status", "text": "Статус: Бан"},
              {"t": today + "T10:04:00", "kind": "edit", "text": "не считается"}):
        st.record(p.id, e)
    row = st.series([today])
    assert row == {"launches": [1], "errors": [1], "traffic": [1000], "bans": [1]}
    assert st.recent_errors()[0]["text"] == "Упал"
    # survives a restart
    again = stats.DailyStats(tmp_path / "stats.json")
    assert again.series([today])["launches"] == [1]
    # rebuild counts from the journal of each profile
    p.log_event("launch", "Запуск")
    p.log_event("launch", "Запуск")
    again.rebuild([p])
    assert again.built and again.series([today])["launches"] == [2] and again.series([today])["errors"] == [0]


def test_journal_feeds_dashboard_counters(api):
    p = api._profiles.create(Profile(name="D"))
    before = api.dashboard()["launches"][-1]
    p.log_event("launch", "Запуск")
    assert api.dashboard()["launches"][-1] == before + 1
    assert api.dashboard(14, True)["ok"]  # a full recount works too


def test_proxy_rent_and_reminder(api, monkeypatch):
    api.import_proxies("1.2.3.4:8080\n5.6.7.8:3128")
    a, b = (it["id"] for it in api.list_proxies())
    tomorrow = (datetime.now().date() + timedelta(days=1)).isoformat()
    assert api.set_proxy_rent([a], {"price": "150,5", "currency": "$", "expires": tomorrow}) == {"ok": True, "count": 1}
    assert not api.set_proxy_rent([a], {"price": "abc"})["ok"]
    assert not api.set_proxy_rent([a], {"expires": "31.12.2026"})["ok"]
    items = {it["id"]: it for it in api.list_proxies()}
    assert items[a]["price"] == 150.5 and items[a]["currency"] == "$" and items[a]["days_left"] == 1
    assert items[b]["days_left"] is None
    sent = []
    monkeypatch.setattr(api._bot, "notify", lambda kind, text: sent.append((kind, text)))
    assert len(api._rent_check()) == 1 and sent and sent[0][0] == "proxy" and "завтра" in sent[0][1]
    assert api._rent_check() == []          # reminded once per paid-until date
    later = (datetime.now().date() + timedelta(days=30)).isoformat()
    api.set_proxy_rent([a], {"expires": later})
    assert api._rent_check() == []          # far away: no reminder


def test_window_groups(api):
    p1 = api._profiles.create(Profile(name="G1"))
    p2 = api._profiles.create(Profile(name="G2"))
    assert not api.save_group({"name": "", "ids": [p1.id]})["ok"]
    assert not api.save_group({"name": "X", "ids": ["nope"]})["ok"]
    r = api.save_group({"name": "Утро", "ids": [p1.id, p2.id, p1.id], "layout": "saved"})
    assert r["ok"] and r["group"]["ids"] == [p1.id, p2.id]
    assert r["group"]["layout"] == "grid"   # nothing remembered yet: falls back to a grid
    g = api.list_groups()[0]
    assert g["name"] == "Утро" and g["running"] == 0
    assert not api.save_group({"id": g["id"], "name": "Утро", "ids": [p1.id], "remember": True})["ok"]
    api.save_group({"id": g["id"], "name": "Утро 2", "ids": [p1.id], "layout": "cascade"})
    assert [x["name"] for x in api.list_groups()] == ["Утро 2"]
    assert not api.arrange_group(g["id"])["ok"]   # no windows open
    api._profiles.delete(api._profiles.get(p1.id))
    assert api.list_groups()[0]["ids"] == []      # deleted profiles drop out
    assert not api.launch_group(g["id"])["ok"]
    api.delete_group(g["id"])
    assert api.list_groups() == []


def test_fp_report_offers_fixes():
    fp = {"ip": "1.1.1.1", "webrtc": ["8.8.8.8"], "tz": "Europe/Moscow", "languages": ["ru-RU"],
          "ua": "Mozilla/5.0 (Macintosh)", "platform": "MacIntel"}
    rows = {r["name"]: r for r in netinfo.build_report(fp, "windows", "1.1.1.1", "DE", "Europe/Berlin", False)}
    assert rows["Часовой пояс"]["fix"] == "timezone" and rows["WebRTC"]["fix"] == "webrtc"
    assert rows["Язык"]["fix"] == "locale:de-DE" and rows["User-Agent"]["fix"] == "regenerate"
    assert rows["IP в браузере"]["fix"] == "" and rows["IP в браузере"]["how"] == ""
    assert all(r["how"] for r in rows.values() if r["level"] != "ok" and r["name"] != "Canvas")


def test_fp_fix_applies_settings(api):
    p = api._profiles.create(Profile(name="F", geoip=False, fp={"timezone": "manual", "timezone_value": "UTC"}))
    r = api.fp_fix(p.id, ["timezone", "locale:de-DE", "webrtc", "regenerate", "regenerate", "locale:bad"])
    assert r["ok"] and len(r["done"]) == 4
    q = api._profiles.get(p.id)
    assert q.geoip and q.fp["timezone"] == "auto" and q.locale == "de-DE" and q.fp["webrtc"] == "off" and q.block_webrtc
    assert not api.fp_fix(p.id, [])["ok"]


def test_cookies_go_to_running_window(api, monkeypatch):
    p = api._profiles.create(Profile(name="C"))
    posted = []

    class FakeSession:
        def post(self, cmd, **kw):
            posted.append(cmd)

    monkeypatch.setattr(api._launcher, "session", lambda pid: FakeSession() if pid == p.id else None)
    r = api.import_cookies([p.id], '[{"name": "a", "value": "1", "domain": ".x.com", "path": "/"}]')
    assert r["ok"] and r["live"] == 1 and posted == ["apply_cookies"]
