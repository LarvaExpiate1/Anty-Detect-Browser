import base64
import json

import pytest

from app import scenarios
from app.storage import Profile



def test_build_blocks_and_errors():
    steps = [{"type": "if_exists", "selector": "#a"}, {"type": "click", "selector": "#a"}, {"type": "else"},
             {"type": "repeat", "times": 2}, {"type": "log", "text": "x"}, {"type": "end"}, {"type": "end"},
             {"type": "close"}]
    tree = scenarios.build(steps)
    assert [n["type"] for n in tree] == ["if_exists", "close"]
    assert tree[0]["body"][0]["type"] == "click" and tree[0]["else_body"][0]["type"] == "repeat"
    assert tree[0]["else_body"][0]["body"][0]["n"] == 5
    with pytest.raises(ValueError, match="не закрыт"):
        scenarios.build([{"type": "repeat", "times": 2}])
    with pytest.raises(ValueError, match="лишний"):
        scenarios.build([{"type": "end"}])
    with pytest.raises(ValueError, match="иначе"):
        scenarios.build([{"type": "else"}])


def test_normalize_save_list_delete():
    s = scenarios.save({"name": "  Вход ", "on_error": "weird", "steps": [
        {"type": "wait", "min": "x", "max": 3}, {"type": "type", "selector": "#l", "text": "{login}", "junk": 1}]})
    assert s["name"] == "Вход" and s["on_error"] == "stop"
    assert s["steps"][0] == {"type": "wait", "min": 1.0, "max": 3.0}
    assert s["steps"][1]["clear"] is True and "junk" not in s["steps"][1]
    assert scenarios.get(s["id"])["name"] == "Вход" and len(scenarios.list_all()) >= 1
    assert scenarios.get("../etc") is None
    scenarios.delete(s["id"])
    assert scenarios.get(s["id"]) is None
    with pytest.raises(ValueError):
        scenarios.normalize({"steps": [{"type": "rm -rf"}]})


def test_events_to_steps():
    ev = [{"t": "click", "sel": "#q", "ts": 0}, {"t": "input", "sel": "#q", "value": "h", "ts": 0.2},
          {"t": "input", "sel": "#q", "value": "hello", "ts": 0.5}, {"t": "key", "key": "Enter", "ts": 0.6},
          {"t": "nav", "url": "https://x/r", "from": "https://x/", "ts": 0.7},
          {"t": "scroll", "y": 0.3, "ts": 5}, {"t": "scroll", "y": 0.5, "ts": 5.5},
          {"t": "newtab", "url": "https://y/", "ts": 6}, {"t": "click", "sel": "a", "i": 1, "ts": 6.5}]
    st = scenarios.events_to_steps(ev)
    assert [s["type"] for s in st] == ["type", "press", "wait", "scroll", "new_tab", "click"]
    assert st[0]["text"] == "hello" and st[3]["percent"] == 50


def test_parse_and_import_accounts(api):
    cookies = json.dumps([{"name": "a", "value": "b", "domain": ".x.com", "path": "/"}])
    text = "\n".join([
        "# comment",
        "bob@mail.com:pw:JBSWY3DPEHPK3PXP:1.2.3.4:8080:u:p",
        "bad:pw:not base32!!:1.2.3.4:8080",
        "",
    ])
    r = api.parse_accounts(text, "login:password:totp:proxy")
    assert r["ok"] and len(r["rows"]) == 1 and r["bad"] == 1
    assert r["rows"][0]["proxy"] == "http://u:p@1.2.3.4:8080" and r["rows"][0]["password"] == "pw"
    r2 = api.parse_accounts("al|pw|" + base64.b64encode(cookies.encode()).decode(), "login|password|cookies", "|")
    assert r2["ok"] and json.loads(r2["rows"][0]["cookies"])[0]["name"] == "a"
    assert not api.parse_accounts("x", "login:bogus")["ok"]
    assert api.import_accounts({"text": text, "template": "login:password:totp:proxy", "status": "Новый"})["ok"]
    import time
    for _ in range(100):
        if not api._bulk_state["busy"]:
            break
        time.sleep(0.05)
    ps = api._profiles.all()
    assert len(ps) == 1 and ps[0].login == "bob@mail.com" and ps[0].totp == "JBSWY3DPEHPK3PXP"


def test_scenario_api(api):
    r = api.save_scenario({"name": "t", "steps": [{"type": "log", "text": "hi"}]})
    assert r["ok"]
    sid = r["scenario"]["id"] if "scenario" in r else scenarios.list_all()[0]["id"]
    assert any(s["id"] == sid for s in api.list_scenarios())
    assert not api.save_scenario({"steps": [{"type": "end"}]})["ok"]
    assert api.delete_scenario(sid)["ok"]


# ---------------------------------------------------------------- proxy quality, report, sources, telegram
def test_fp_report_levels():
    from app import netinfo

    fp = {"ip": "5.6.7.8", "webrtc": ["192.168.1.5", "8.8.4.4"], "tz": "UTC", "languages": ["en-US", "en"],
          "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:135.0) Gecko/20100101 Firefox/135.0",
          "platform": "Win32", "webdriver": False, "screen": [1920, 1080, 1920, 1040, 24],
          "window": [1280, 800, 1300, 900], "dpr": 1, "cores": 8, "gl": ["Intel", "Intel(R) UHD"],
          "canvas": "abc", "fonts": ["Arial", "Segoe UI"]}
    rows = {r["name"]: r for r in netinfo.build_report(fp, "windows", "5.6.7.8", "DE", "Europe/Berlin", False)}
    assert rows["IP в браузере"]["level"] == "ok"
    assert rows["WebRTC"]["level"] == "fail" and "8.8.4.4" in rows["WebRTC"]["value"]
    assert rows["Часовой пояс"]["level"] == "fail" and rows["Язык"]["level"] == "warn"
    assert rows["User-Agent"]["level"] == "ok" and rows["webdriver"]["level"] == "ok"
    good = dict(fp, webrtc=["192.168.1.5"], tz="Europe/Berlin", languages=["de-DE", "de"])
    rs = netinfo.build_report(good, "windows", "5.6.7.8", "DE", "Europe/Berlin", False)
    assert all(r["level"] == "ok" for r in rs) and netinfo.score(rs) == 100
    mac = netinfo.build_report(good, "macos", "9.9.9.9", "DE", "Europe/Berlin", False)
    assert {r["name"] for r in mac if r["level"] == "fail"} == {"IP в браузере", "User-Agent"}
    assert netinfo.fmt_bytes(1536) == "2 КБ" and netinfo.fmt_bytes(5 * 1024 ** 3) == "5.0 ГБ"


def test_ip_history_and_duplicates(api):
    a = api._profiles.create(Profile(name="a"))
    b = api._profiles.create(Profile(name="b"))
    api._on_ip(a.id, "1.1.1.1", "US")
    api._on_ip(a.id, "1.1.1.1", "US")
    api._on_ip(a.id, "2.2.2.2", "DE")
    p = api._profiles.get(a.id)
    assert [h["ip"] for h in p.ip_history] == ["2.2.2.2", "1.1.1.1"] and p.last_country == "DE"
    api._on_ip(b.id, "2.2.2.2", "DE")
    assert any("недавно был у профилей: a" in e["text"] for e in api._profiles.get(b.id).journal(10))
    assert api.profile_extra(a.id)["ok"]
    clone = api._profiles.clone(api._profiles.get(a.id))
    assert clone.ip_history == [] and clone.traffic == 0


def test_proxy_source_fetch(api, monkeypatch):
    import requests

    class R:
        status_code = 200

        def __init__(self, text):
            self.text = text

        def raise_for_status(self):
            pass

    api._proxies.delete([x["id"] for x in api._proxies.all()])
    body = {"t": "1.1.1.1:80\n2.2.2.2:81:u:p\n# x\nnope\n"}
    monkeypatch.setattr(requests, "get", lambda url, timeout=0: R(body["t"]))
    r = api.save_proxy_source({"url": "https://prov.example/list", "type": "socks5", "every": 60})
    assert r["ok"] and r["count"] == 2 and r["bad"] == 1
    src = api.list_proxy_sources()[0]
    assert src["count"] == 2 and src["name"] == "prov.example" and src["every"] == 60
    assert {x["url"] for x in api._proxies.all()} == {"socks5://1.1.1.1:80", "socks5://u:p@2.2.2.2:81"}
    api._profiles.create(Profile(name="uses", proxy="socks5://1.1.1.1:80"))
    body["t"] = '{"proxies": ["3.3.3.3:82"]}'
    assert api.fetch_proxy_source(src["id"])["count"] == 1
    # gone from the list: removed unless a profile uses it
    assert {x["url"] for x in api._proxies.all()} == {"socks5://1.1.1.1:80", "socks5://3.3.3.3:82"}
    assert not api.save_proxy_source({"url": "ftp://x"})["ok"]
    api.delete_proxy_source(src["id"], True)
    assert api.list_proxy_sources() == [] and [x["url"] for x in api._proxies.all()] == ["socks5://1.1.1.1:80"]


def test_telegram_bind_and_commands(api, monkeypatch):
    from app import telegram

    sent = []
    bot = api._bot
    monkeypatch.setattr(bot, "_call", lambda method, http_timeout=15, files=None, **kw: sent.append((method, kw)) or {})
    assert not api.tg_save({"token": "nope"})["ok"]
    r = api.tg_save({"token": "123456789:" + "A" * 35, "enabled": False, "notify": ["error", "bogus"]})
    code = r["telegram"]["code"]
    assert code and r["telegram"]["notify"] == ["error"]

    def msg(chat, text):
        bot._handle({"message": {"chat": {"id": chat}, "text": text}})

    msg(111, "/start WRONG")
    assert not api._settings.get("tg_chat")
    msg(222, f"/start {code}")
    assert api._settings.get("tg_chat") == "222" and sent[-1][1]["chat_id"] == "222"
    p = api._profiles.create(Profile(name="Рабочий"))
    api._profiles.create(Profile(name="Рабочий 2"))
    n = len(sent)
    msg(111, "/list")  # someone else's chat: ignored
    assert len(sent) == n
    msg(222, "/list")
    assert "Запущено 0 из 2" in sent[-1][1]["text"]
    msg(222, "/stop Рабоч")
    assert "Подходит несколько" in sent[-1][1]["text"]
    msg(222, "/stop Рабочий")
    assert "останавливаю" in sent[-1][1]["text"]
    msg(222, "/shot 1")
    assert "не запущен" in sent[-1][1]["text"]
    two = api._profiles.all()[1]
    assert telegram.pick(api._profiles.all(), f"#{two.num}") == [two]
    msg(222, "/ip")
    assert "Укажите профиль" in sent[-1][1]["text"] and f"#{two.num} " in sent[-1][1]["text"]
    assert not sent[-1][1]["text"].startswith("Ошибка")
    # notifications respect the switch list
    api._settings.update(tg_enabled=True)
    n = len(sent)
    bot.notify("task", "x")
    bot.notify("error", "boom")
    import time
    time.sleep(0.2)
    assert [s[1]["text"] for s in sent[n:]] == ["boom"]
    assert bot._clean(RuntimeError("bad url /bot" + bot.token + "/x")) == "bad url /bot***/x"
    api._settings.update(tg_enabled=False)
    bot.stop()
    del p
