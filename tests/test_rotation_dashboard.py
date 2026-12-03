import base64
from datetime import datetime, timedelta

import pytest

from app.storage import Profile


@pytest.fixture(autouse=True)
def _clean(api):
    api._proxies.delete([x["id"] for x in api._proxies.all()])
    yield


def _px(api, url, **kw):
    it = api._proxies.add(url)
    if kw:
        api._proxies.update(it["id"], **kw)
    return it


def test_rotation_on_every_launch(api, monkeypatch):
    a = _px(api, "http://1.1.1.1:80", status="ok", country="DE")
    b = _px(api, "http://2.2.2.2:80", status="ok", country="DE", last_used="2026-01-01T00:00:00")
    _px(api, "http://3.3.3.3:80", status="error", country="DE")
    _px(api, "http://4.4.4.4:80", status="ok", country="US")
    p = api._profiles.create(Profile(name="R", proxy=a["url"], rotation="launch", rotation_country="de"))
    assert api.update_profile(p.id, {"rotation_country": "de"})["ok"]
    p = api._profiles.get(p.id)
    assert p.rotation_country == "DE"
    assert api._rotate(p) == b["url"]                      # not the current one, not dead, not US
    assert api._profiles.get(p.id).proxy == b["url"] and p.rotated_at
    assert api._rotate(p) == a["url"]                      # and back
    assert any("Ротация" in e["text"] for e in p.journal())


def test_rotation_by_hours_and_busy(api, monkeypatch):
    a = _px(api, "http://1.1.1.1:80", status="ok")
    b = _px(api, "http://2.2.2.2:80", status="ok")
    c = _px(api, "http://3.3.3.3:80", status="ok")
    other = api._profiles.create(Profile(name="O", proxy=b["url"]))           # keeps b
    p = api._profiles.create(Profile(name="H", proxy=a["url"], rotation="hours", rotation_hours=5,
                                     rotated_at=datetime.now().isoformat(timespec="seconds")))
    assert api._rotate(p) == ""                                               # not yet
    p.rotated_at = (datetime.now() - timedelta(hours=6)).isoformat(timespec="seconds")
    assert api._rotate(p) == c["url"]                                         # b is taken by another profile
    assert other.proxy == b["url"]
    assert not api.update_profile(p.id, {"rotation": "sometimes"})["ok"]
    p2 = api._profiles.create(Profile(name="N", proxy=a["url"], rotation=""))
    assert api._rotate(p2) == ""


def test_pool_size_and_bulk(api):
    _px(api, "http://1.1.1.1:80", status="ok", country="DE")
    _px(api, "http://2.2.2.2:80", status="error", country="DE")
    assert api.rotation_pool_size("", "de")["count"] == 1
    p = api._profiles.create(Profile(name="B"))
    assert api.bulk_update([p.id], {"rotation": "hours", "rotation_hours": 12})["ok"]
    assert (api._profiles.get(p.id).rotation, api._profiles.get(p.id).rotation_hours) == ("hours", 12)


def test_thumb_and_dashboard(api):
    p = api._profiles.create(Profile(name="D", status="Бан", traffic=5000))
    assert api.profile_thumb(p.id)["src"] == ""
    p.dir.mkdir(parents=True, exist_ok=True)
    p.thumb_path.write_bytes(b"\xff\xd8jpeg")
    src = api.profile_thumb(p.id)["src"]
    assert src.startswith("data:image/jpeg;base64,") and base64.b64decode(src.split(",")[1]) == b"\xff\xd8jpeg"

    p.log_event("launch", "Запуск")
    p.log_event("error", "Упал")
    p.log_event("stop", "Закрыт", bytes=2048)
    p.log_event("status", "Статус: Бан")
    d = api.dashboard()
    assert d["ok"] and len(d["days"]) == 14 and d["days"][-1] == datetime.now().date().isoformat()
    assert d["launches"][-1] >= 1 and d["errors"][-1] >= 1 and d["traffic"][-1] >= 2048
    assert d["bans"][-1] >= 1 and d["totals"]["profiles"] >= 1
    assert any(s["name"] == "Бан" and s["count"] >= 1 for s in d["by_status"])
    assert any(e["pid"] == p.id for e in d["recent_errors"])
    assert d["top_traffic"][0]["bytes"] >= 5000
