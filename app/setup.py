"""First-run preparation: Camoufox browser build, GeoIP database, fingerprint model."""
from __future__ import annotations

import threading
import traceback
from typing import Any, Dict

# camoufox's package imports are not safe to run from two threads at once (Python raises
# _DeadlockError: setup thread vs. "create profile" / proxy check). Import it under one lock.
_IMPORT_LOCK = threading.RLock()


def import_camoufox() -> None:
    with _IMPORT_LOCK:
        import camoufox  # noqa: F401
        import camoufox.fingerprints  # noqa: F401
        import camoufox.geolocation  # noqa: F401
        import camoufox.pkgman  # noqa: F401
        import camoufox.sync_api  # noqa: F401


class BrowserSetup:
    def __init__(self) -> None:
        self.state = "checking"     # checking | downloading | ready | error
        self.message = "Проверяю браузер…"
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

    def status(self) -> Dict[str, Any]:
        return {"state": self.state, "message": self.message}

    @property
    def ready(self) -> bool:
        return self.state == "ready"

    def start(self) -> None:
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            self.state, self.message = "checking", "Проверяю браузер…"
            self._thread = threading.Thread(target=self._run, daemon=True, name="setup")
            self._thread.start()

    def _set(self, state: str, message: str) -> None:
        self.state, self.message = state, message

    def _run(self) -> None:
        try:
            import_camoufox()
            from camoufox.pkgman import camoufox_path

            try:
                camoufox_path(download_if_missing=False)
            except Exception:  # noqa: BLE001  not installed / outdated
                self._set("downloading", "Скачиваю браузер Camoufox (~200 МБ, только при первом запуске)…")
                camoufox_path(download_if_missing=True)

            from camoufox.geolocation import download_mmdb, get_mmdb_path

            if not get_mmdb_path().exists():
                self._set("downloading", "Скачиваю базу GeoIP…")
                download_mmdb()

            self._set("downloading" if self.state == "downloading" else "checking",
                      "Готовлю генератор отпечатков…")
            from camoufox.fpgen_model import ensure_fpgen_model

            ensure_fpgen_model()
            from camoufox.fingerprints import _generator

            _generator()  # warm up: the first profile is then created instantly
            self._set("ready", "Браузер готов")
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self._set("error", f"Не удалось подготовить браузер: {str(exc).splitlines()[0][:220]}")
