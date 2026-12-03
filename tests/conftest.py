import json
import os
import sys
import tempfile
from pathlib import Path

# app.paths reads the data dir at import time: point it at a temp folder before anything imports app
os.environ["ANTY_DATA_DIR"] = tempfile.mkdtemp(prefix="anty-tests-")
os.environ.setdefault("ANTY_KEY_FILE", os.path.join(tempfile.mkdtemp(prefix="anty-key-"), "secret.key"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

FAKE_FP = {"navigator": {"userAgent": "Mozilla/5.0 test", "platform": "Win32", "hardwareConcurrency": 8},
           "screen": {"width": 1920, "height": 1080}}


@pytest.fixture(autouse=True)
def no_fingerprint_generation(monkeypatch):
    """Generating a real fingerprint needs Camoufox data; tests use a fixed one."""
    from app import storage

    def fake(self):
        self.fingerprint_path.parent.mkdir(parents=True, exist_ok=True)
        self.fingerprint_path.write_text(json.dumps(FAKE_FP), encoding="utf-8")

    monkeypatch.setattr(storage.Profile, "regenerate_fingerprint", fake)


@pytest.fixture
def store(tmp_path):
    from app.storage import ProfileStore

    return ProfileStore(tmp_path / "profiles")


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
