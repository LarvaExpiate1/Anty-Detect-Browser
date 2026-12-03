import json
import zipfile

from app import secure
from app.storage import Profile, ProxyStore, Settings, read_profile_json


def test_password_hash():
    h = secure.hash_password("секрет")
    assert secure.check_password("секрет", h) and not secure.check_password("other", h)
    assert not secure.check_password("x", "")


def test_protect_roundtrip():
    assert secure.unprotect(secure.protect("http://u:p@h:1")) == "http://u:p@h:1"
    assert secure.unprotect("plain") == "plain"


def test_profile_crud_and_secret_on_disk(store):
    p = store.create(Profile(name="A", proxy="http://u:secret@h:1", folder="F", fp={"canvas": "noise"}))
    raw = (p.dir / "profile.json").read_text(encoding="utf-8")
    if secure.AVAILABLE:
        assert "secret" not in raw
    assert store.get(p.id).proxy == "http://u:secret@h:1"
    assert store.folders() == ["F"]
    c = store.clone(p)
    assert c.id != p.id and c.fp == p.fp and len(store.all()) == 2
    store.delete(c)
    assert len(store.all()) == 1


def test_export_import_zip(store, tmp_path):
    p = store.create(Profile(name="Z", proxy="http://u:pw@h:2"))
    (p.browser_dir / "cache2").mkdir(parents=True)
    (p.browser_dir / "cookies.sqlite").write_bytes(b"x")
    dest = tmp_path / "out.zip"
    store.export_zip(p, dest)
    with zipfile.ZipFile(dest) as z:
        data = json.loads(z.read("profile.json"))
    assert data["proxy"] == "http://u:pw@h:2"  # exported in plain text, portable to another PC
    q = store.import_zip(dest)
    assert q.id != p.id and q.proxy == p.proxy and (q.browser_dir / "cookies.sqlite").exists()
    assert read_profile_json(q.dir / "profile.json").name.startswith("Z")


def test_proxy_store_and_settings(tmp_path):
    ps = ProxyStore(tmp_path / "proxies.json")
    it = ps.add("http://u:p@h:1", "x")
    assert ProxyStore(tmp_path / "proxies.json").all()[0]["url"] == "http://u:p@h:1"
    ps.update(it["id"], status="ok")
    ps.delete([it["id"]])
    assert ps.all() == []
    s = Settings(tmp_path / "settings.json")
    assert s.get("api_port") == 35555 and s.get("schedule") == []
    s.update(api_port=4000, warmup_count=3)
    assert Settings(tmp_path / "settings.json").get("api_port") == 4000
