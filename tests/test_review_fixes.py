"""Regressions found in the 1.4.1 review."""
import json

from app import chromium, launcher, storage


def test_real_url_keeps_sites_and_drops_blank_pages():
    assert launcher._real_url("https://example.com/")
    assert launcher._real_url("http://x.test/a?b=1")
    for u in ("", "about:blank", "chrome://newtab/", "chrome-extension://abc/p.html", "moz-extension://x", "edge://settings"):
        assert not launcher._real_url(u), u


def test_chromium_caches_and_locks_skipped():
    from pathlib import Path
    for rel in ("chromium/Default/Cache/data_0", "chromium/Default/Code Cache/js/x", "chromium/GrShaderCache/a",
                "chromium/SingletonLock", "chromium/Default/Local Storage/leveldb/LOCK"):
        assert storage.skip_in_archive(Path(rel)), rel
    for rel in ("chromium/Default/Cookies", "chromium/Default/Local Storage/leveldb/000003.log", "profile.json"):
        assert not storage.skip_in_archive(Path(rel)), rel


def test_journal_reads_tail_only(tmp_path, monkeypatch):
    monkeypatch.setattr(storage.Profile, "journal_path", property(lambda self: tmp_path / "journal.jsonl"))
    p = storage.Profile(id="j1", name="j")
    with open(tmp_path / "journal.jsonl", "w", encoding="utf-8") as f:
        for i in range(5000):
            f.write(json.dumps({"t": i, "kind": "x", "text": "й" * (i % 50)}, ensure_ascii=False) + "\n")
    j = p.journal(10)
    assert [e["t"] for e in j] == list(range(4999, 4989, -1))
    assert len(p.journal(100000)) == 5000


def test_chromium_keeps_sandbox():
    src = open(chromium.__file__, encoding="utf-8").read()
    assert "chromium_sandbox=" in src
