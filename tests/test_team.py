import json
from datetime import datetime, timedelta

import pytest

from app import cloudsync, storage
from app.storage import Profile


@pytest.fixture
def shared(api, tmp_path):
    api._settings.update(sync_kind="folder", sync_path=str(tmp_path), sync_secret="teamkey123", sync_device="PC-A",
                         team_lock=True, team_user="Анна")
    yield tmp_path
    api._settings.update(sync_kind="", sync_path="", sync_secret="", sync_device="", team_user="",
                         operator_mode=False, operator_hash="")
    storage.ACTOR = ""


class OtherPC:
    """Settings of a second PC sharing the same storage."""
    def __init__(self, path, device="PC-B"):
        self.d = {"sync_kind": "folder", "sync_path": str(path), "sync_secret": "teamkey123", "sync_device": device}

    def get(self, k):
        return self.d.get(k)

    def set(self, k, v):
        self.d[k] = v


def test_locks_between_pcs(api, shared):
    a = cloudsync.Locks(api._settings)
    b = cloudsync.Locks(OtherPC(shared))
    assert a.acquire("p1", "Анна") is None
    held = b.acquire("p1", "Иван")
    assert held and held["device"] == "PC-A" and held["user"] == "Анна"
    assert b.holder("p1")["device"] == "PC-A" and a.holder("p1") is None
    raw = (shared / "anty-sync" / "lock-p1.bin").read_bytes()
    assert b"PC-A" not in raw                                  # encrypted in the storage
    a.release("p1")
    assert b.acquire("p1", "Иван") is None                     # free now
    # a stale mark (PC went offline) does not block
    lock = {"device": "PC-B", "user": "", "since": "2020-01-01T00:00:00", "seen": (datetime.now() - timedelta(minutes=10)).isoformat()}
    b._write(cloudsync.backend(b.settings), b._key(cloudsync.backend(b.settings)), "p2", lock)
    assert a.acquire("p2") is None


def test_pre_launch_refuses_busy_profile(api, shared):
    p = api._profiles.create(Profile(name="Team"))
    cloudsync.Locks(OtherPC(shared)).acquire(p.id, "Иван")
    err = api._team_acquire(p.id)
    assert "PC-B" in err and "Иван" in err
    assert api.team_state()["active"] is True


def test_journal_author(api, shared):
    api.team_save({"user": "Анна"})
    p = api._profiles.create(Profile(name="J"))
    p.log_event("edit", "x")
    assert p.journal()[0]["by"] == "Анна · PC-A"


def test_operator_mode(api, shared):
    p = api._profiles.create(Profile(name="Op", password="secret", totp="JBSWY3DPEHPK3PXP", proxy="socks5://u:pw@1.2.3.4:1080"))
    assert not api.operator_enter("12")["ok"]                  # too short admin password
    assert api.operator_enter("admin1")["on"]
    j = next(x for x in api.list_profiles() if x["id"] == p.id)
    assert j["password"] == "" and j["totp"] == "" and j["proxy"] == "socks5://1.2.3.4:1080" and j["has_totp"]
    assert all("pw@" not in x["url"] for x in api.list_proxies())
    with pytest.raises(PermissionError):
        api.delete_profiles([p.id])
    with pytest.raises(PermissionError):
        api.update_profile(p.id, {"proxy": ""})
    assert api.update_profile(p.id, {"status": "Бан", "notes": "ok"})["ok"]
    with pytest.raises(PermissionError):
        api.set_settings({"api_enabled": True})
    assert api.get_settings()["api_token"] == ""
    assert not api.operator_exit("wrong")["ok"]
    assert api.operator_exit("admin1")["on"] is False
    assert api._profiles.get(p.id).password == "secret"
    assert api.delete_profiles([p.id])["ok"]


COOKIES = json.dumps([{"name": "sid", "value": "1", "domain": ".example.com", "path": "/"}])


def test_cookies_on_create_and_edit(api):
    r = api.create_profile({"name": "Ck", "cookies": COOKIES})
    assert r["ok"] and r["cookies"] == 1, r
    p = api._profiles.get(r["profile"]["id"])
    assert p.cookies_import_path.exists()
    assert not api.create_profile({"name": "Bad", "cookies": "это не cookies"})["ok"]
    assert not any(x.name == "Bad" for x in api._profiles.all())
    assert api.update_profile(p.id, {"cookies": COOKIES, "notes": "n"})["ok"]
    assert api._profiles.get(p.id).notes == "n" and any(e["kind"] == "cookies" for e in p.journal())
