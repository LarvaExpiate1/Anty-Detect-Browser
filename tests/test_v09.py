import json

import pytest

from app import secure
from app.storage import Profile

from .test_v07 import api  # noqa: F401  (fixture)


@pytest.fixture(autouse=True)
def _no_master_key(api):  # noqa: F811
    secure.set_master(None)
    api._settings.update(password_hash="", master_encrypt=False, master_salt="", sync_kind="", sync_deleted=[])
    api._unlocked = True
    api._proxies.delete([x["id"] for x in api._proxies.all()])
    yield
    secure.set_master(None)
    api._settings.update(password_hash="", master_encrypt=False, master_salt="", sync_kind="")


def test_master_encrypt_roundtrip(api):  # noqa: F811
    p = api._profiles.create(Profile(name="acc", login="me", password="s3cret", totp="JBSWY3DPEHPK3PXP",
                                     proxy="http://u:p@1.2.3.4:8080"))
    api._proxies.add("http://u:p@1.2.3.4:8080")
    api._settings.update(tg_token="123:abc")
    assert not api.set_master_encrypt(True, "x")["ok"]  # no app password yet
    assert api.set_password("", "pass1234")["ok"]
    assert not api.set_master_encrypt(True, "wrong")["ok"]
    assert api.set_master_encrypt(True, "pass1234")["ok"]

    disk = json.loads((p.dir / "profile.json").read_text(encoding="utf-8"))
    assert all(disk[k].startswith("mk1:") for k in ("password", "totp", "proxy"))
    assert "s3cret" not in (p.dir / "profile.json").read_text(encoding="utf-8")
    assert "1.2.3.4" not in api._proxies.path.read_text(encoding="utf-8")
    assert "123:abc" not in api._settings.path.read_text(encoding="utf-8")

    # restart: secrets stay sealed until the password is entered, and are not lost on save
    secure.set_master(None)
    api._profiles.reload(); api._proxies.reload(); api._settings.reload_secrets()
    api._unlocked = False
    q = api._profiles.get(p.id)
    assert q.password.startswith("mk1:") and api._sealed()
    api._profiles.save(q)
    assert api._run_task({"action": "start", "ids": [p.id]}).startswith("пропущено")
    assert not api.unlock("nope")["ok"]
    assert api.unlock("pass1234")["ok"] and not api._sealed()
    q = api._profiles.get(p.id)
    assert (q.password, q.totp, q.proxy) == ("s3cret", "JBSWY3DPEHPK3PXP", "http://u:p@1.2.3.4:8080")
    assert api._proxies.all()[0]["url"] == "http://u:p@1.2.3.4:8080" and api._settings.get("tg_token") == "123:abc"

    # changing the password re-encrypts with the new key
    assert api.set_password("pass1234", "newpass99")["ok"]
    secure.set_master(None); api._profiles.reload()
    assert api._profiles.get(p.id).password.startswith("mk1:")
    api._unseal("newpass99")
    assert api._profiles.get(p.id).password == "s3cret"

    # turning it off writes plain (or DPAPI) values again
    assert api.set_master_encrypt(False, "newpass99")["ok"]
    assert "mk1:" not in (p.dir / "profile.json").read_text(encoding="utf-8")
    assert api._profiles.get(p.id).password == "s3cret"


def test_cloud_sync_between_two_pcs(api, tmp_path, monkeypatch):  # noqa: F811
    from app import cloudsync
    from app.storage import ProfileStore, Settings

    shared = tmp_path / "shared"
    shared.mkdir()
    assert not api.cloud_save({"kind": "folder", "path": str(shared / "nope"), "secret": "longsecret"})["ok"]
    assert not api.cloud_save({"kind": "folder", "path": str(shared), "secret": "short"})["ok"]
    assert api.cloud_save({"kind": "folder", "path": str(shared), "secret": "longsecret", "device": "PC-A"})["ok"]

    a = api._profiles.create(Profile(name="Акк", login="me", password="pw", proxy="http://1.1.1.1:80"))
    (a.browser_dir).mkdir(parents=True, exist_ok=True)
    (a.browser_dir / "cookies.sqlite").write_bytes(b"cookie-db-v1")
    logs = []
    sa = cloudsync.Syncer(api._settings, api._profiles, lambda: [], lambda *x: logs.append(x), lambda m: None)
    st = sa.run()
    assert st["sent"] == 1 and (shared / "anty-sync" / f"{a.id}.bin").exists()
    blob = (shared / "anty-sync" / f"{a.id}.bin").read_bytes()
    assert b"cookie-db-v1" not in blob  # encrypted
    assert sa.run() == {"sent": 0, "got": 0, "deleted": 0, "skipped": 0}  # nothing changed

    # "PC B": its own data folder and settings, same storage and key
    root_b = tmp_path / "pcb"
    store_b = ProfileStore(root_b / "profiles")
    set_b = Settings(root_b / "settings.json")
    set_b.update(sync_kind="folder", sync_path=str(shared), sync_secret="longsecret", sync_device="PC-B")
    sb = cloudsync.Syncer(set_b, store_b, lambda: [], lambda *x: None, lambda m: None)
    assert sb.run()["got"] == 1
    b = store_b.get(a.id)
    assert (b.name, b.password, b.proxy) == ("Акк", "pw", "http://1.1.1.1:80")
    assert (b.browser_dir / "cookies.sqlite").read_bytes() == b"cookie-db-v1"

    # change on B -> A receives it
    (b.browser_dir / "cookies.sqlite").write_bytes(b"cookie-db-v2")
    b.notes = "from B"
    store_b.save(b)
    assert sb.run()["sent"] == 1
    assert sa.run()["got"] == 1
    a2 = api._profiles.get(a.id)
    assert a2.notes == "from B" and (a2.browser_dir / "cookies.sqlite").read_bytes() == b"cookie-db-v2"

    # a running profile is not touched
    b.notes = "again"; store_b.save(b); sb.run()
    sa_running = cloudsync.Syncer(api._settings, api._profiles, lambda: [a.id], lambda *x: None, lambda m: None)
    assert sa_running.run()["skipped"] == 1 and api._profiles.get(a.id).notes == "from B"

    # wrong key on a third PC
    set_c = Settings(tmp_path / "c.json")
    set_c.update(sync_kind="folder", sync_path=str(shared), sync_secret="otherkey!")
    with pytest.raises(cloudsync.SyncError, match="не совпадает"):
        cloudsync.Syncer(set_c, ProfileStore(tmp_path / "c"), lambda: [], lambda *x: None, lambda m: None).run()

    # delete on A -> trashed on B
    sa.run()
    assert api.delete_profiles([a.id])["ok"]
    assert sa.run()["deleted"] == 1
    assert sb.run()["deleted"] == 1 and store_b.get(a.id) is None


def test_settings_keep_api_token_and_language(tmp_path):
    from app.storage import Settings

    s = Settings(tmp_path / "s.json")
    tok = s.get("api_token")
    assert len(tok) == 32 and Settings(tmp_path / "s.json").get("api_token") == tok
    s.update(tg_token="1:x")
    assert Settings(tmp_path / "s.json").get("tg_token") == "1:x"


def test_language_setting(api):  # noqa: F811
    assert api.set_settings({"language": "en"})["ok"] and api.app_info()["language"] == "en"
    assert api.set_settings({"language": "xx"})["ok"] and api.app_info()["language"] == "ru"
