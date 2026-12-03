import base64

import pytest

from app import sync, totp
from app.storage import Profile


@pytest.fixture
def api(monkeypatch):
    """A real Api without the background threads that go to the network."""
    import app.api as A

    monkeypatch.setattr(A.BrowserSetup, "start", lambda self: None)
    monkeypatch.setattr(A.Updater, "check_async", lambda self: None)
    monkeypatch.setattr(A.backup.AutoBackup, "start", lambda self: None)
    monkeypatch.setattr(A.scheduler.Scheduler, "start", lambda self: None)
    a = A.Api()
    for p in a._profiles.all():
        a._profiles.delete(p)
    from app.storage import DEFAULT_STATUSES

    a._settings.update(max_running=0, statuses=DEFAULT_STATUSES)
    yield a


def test_totp_rfc_vectors():
    secret = base64.b32encode(b"12345678901234567890").decode()
    assert totp.code(f"otpauth://totp/x?secret={secret}&digits=8", 59)[0] == "94287082"
    assert totp.code(secret.lower(), 1111111109) == ("081804", 1)
    assert not totp.valid("not base32 !!!") and totp.valid("JBSW Y3DP EHPK 3PXP")


def test_spintax_is_stable_per_follower():
    t = "{Привет|Здравствуйте|Хай}, {друг|коллега}!"
    a = sync.spin(t, "seed1")
    assert a == sync.spin(t, "seed1") and "{" not in a
    assert sync.spin(t + " ещё", "seed1").startswith(a)  # typing on keeps the earlier choice
    assert len({sync.spin(t, f"s{i}") for i in range(30)}) > 1
    assert sync.spin_open("{Прив") and not sync.spin_open("{a|b} x")


def test_status_account_and_journal(api):
    r = api.create_profile({"name": "A", "status": "Прогрет", "login": "me", "password": "pw", "totp": "JBSWY3DPEHPK3PXP"})
    pid = r["profile"]["id"]
    assert r["profile"]["status"] == "Прогрет" and r["profile"]["has_totp"]
    assert api.totp_code(pid)["code"].isdigit()
    assert not api.create_profile({"name": "B", "totp": "???"})["ok"]
    assert api._api_profile(pid).get("password") is None  # never over the local REST API
    api.set_status([pid], "Бан")
    api.update_profile(pid, {"notes": "x"})
    texts = [e["text"] for e in api.journal(pid)]
    assert texts[0] == "Изменено: заметка" and "Статус: Бан" in texts
    # renaming a status renames it on profiles, removing it clears it
    api.save_statuses([{"name": "Заблокирован", "old": "Бан", "color": "#ff5d6c"}])
    assert api._profiles.get(pid).status == "Заблокирован"
    api.save_statuses([{"name": "Новый", "color": "#40beff"}])
    assert api._profiles.get(pid).status == ""


def test_trash_restore_and_purge(api):
    pid = api.create_profile({"name": "T"})["profile"]["id"]
    api.delete_profiles([pid])
    assert api._profiles.get(pid) is None
    items = api.list_trash()
    assert items[0]["name"] == "T"
    assert api.restore_trash([items[0]["key"]])["ok"] and api._profiles.get(pid)
    api.delete_profiles([pid])
    assert api.purge_trash(None)["count"] >= 1 and api.list_trash() == []


def test_bulk_update(api):
    ids = [api.create_profile({"name": f"P{i}", "tags": "old"})["profile"]["id"] for i in range(3)]
    r = api.bulk_update(ids, {"folder": "F", "tags": "new", "tags_mode": "add", "proxies": "h1:1\nh2:2",
                              "fp": {"canvas": "noise"}, "status": "Новый"})
    assert r["ok"] and r["count"] == 3
    ps = [api._profiles.get(i) for i in ids]
    assert [p.proxy for p in ps] == ["http://h1:1", "http://h2:2", "http://h1:1"]
    assert all(p.folder == "F" and p.tags == ["old", "new"] and p.fp["canvas"] == "noise" and p.status == "Новый" for p in ps)
    api.bulk_update(ids, {"tags": "old", "tags_mode": "remove", "proxy": ""})
    assert all(api._profiles.get(i).tags == ["new"] and not api._profiles.get(i).proxy for i in ids)
    assert not api.bulk_update(ids, {"proxies": "garbage"})["ok"]


def test_launch_queue(api, monkeypatch):
    monkeypatch.setattr(type(api._setup), "ready", property(lambda self: True))
    started = []

    class FakeLauncher:
        def __init__(self):
            self.running = set()

        def launch(self, p, addons, **kw):
            started.append(p.id)
            self.running.add(p.id)
            return True

        def is_running(self, pid):
            return pid in self.running

        def running_ids(self):
            return list(self.running)

        def stop(self, pid):
            self.running.discard(pid)

    api._launcher = FakeLauncher()
    api._settings.set("max_running", 2)
    ids = [api.create_profile({"name": f"Q{i}"})["profile"]["id"] for i in range(4)]
    r = api.launch(ids)
    assert r["queued"] == 2 and started == ids[:2]
    assert api._profile_json(api._profiles.get(ids[2]))["state"] == "queued"
    api.stop([ids[3]])                       # cancel one waiting launch
    api._launcher.stop(ids[0])               # a slot frees up
    with api._lock:
        while api._queue and api._free_slots() > 0:
            pid, kw = api._queue.pop(0)
            api._launch_one(pid, kw)
    assert started == ids[:3] and not api._queue
