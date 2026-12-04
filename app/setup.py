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


SEARCH_ENGINES = {
    "DuckDuckGo": "https://duckduckgo.com/?q={searchTerms}",
    "Google": "https://www.google.com/search?q={searchTerms}",
    "Bing": "https://www.bing.com/search?q={searchTerms}",
    "Yandex": "https://yandex.ru/search/?text={searchTerms}",
    "Startpage": "https://www.startpage.com/do/search?query={searchTerms}",
}


def apply_search_engine(default: str) -> bool:
    """Camoufox ships a placeholder engine "None" that sends searches to http://127.0.0.1, so
    typing words in the address bar ends on "Unable to connect". Put real engines into the
    browser's policies.json (read at every browser start). Returns True if the file changed."""
    import json

    from camoufox.pkgman import camoufox_path

    if default not in SEARCH_ENGINES:
        default = "DuckDuckGo"
    changed = False
    root = camoufox_path(download_if_missing=False)
    for f in root.rglob("policies.json"):
        if f.parent.name != "distribution":
            continue
        data = json.loads(f.read_text(encoding="utf-8"))
        se = data.setdefault("policies", {}).setdefault("SearchEngines", {})
        new = dict(se)
        new["Remove"] = [n for n in se.get("Remove", []) if n not in SEARCH_ENGINES]
        new["Add"] = [{"Name": name, "Description": name, "Alias": "", "Method": "GET", "URLTemplate": url}
                      for name, url in SEARCH_ENGINES.items()]
        new["Default"] = default
        if new != se:
            data["policies"]["SearchEngines"] = new
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(f)
            changed = True
    return changed


RETRY_SECONDS = 600  # retry a failed download after a network error


class BrowserSetup:
    def __init__(self) -> None:
        self.search_engine = "DuckDuckGo"
        self.state = "checking"     # checking | downloading | ready | error
        self.message = "Проверяю браузер…"
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._retries = 0           # automatic retries after a network error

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
            try:
                apply_search_engine(self.search_engine)
            except Exception:  # noqa: BLE001  not fatal: only the address-bar search is affected
                traceback.print_exc()
            self._set("ready", "Браузер готов")
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self._set("error", self._explain(exc))
            # network trouble passes by itself (GitHub's limit resets within an hour): try again later
            if self._network_error(exc) and self._retries < 6:
                self._retries += 1
                t = threading.Timer(RETRY_SECONDS, lambda: self.state == "error" and self.start())
                t.daemon = True
                t.start()
        else:
            self._retries = 0

    @staticmethod
    def _network_error(exc: BaseException) -> bool:
        import requests

        return isinstance(exc, (requests.RequestException, OSError, TimeoutError))

    @staticmethod
    def _explain(exc: BaseException) -> str:
        """A message the user can act on instead of a raw HTTP error."""
        import requests

        text = str(exc).splitlines()[0][:220] if str(exc) else type(exc).__name__
        code = getattr(getattr(exc, "response", None), "status_code", 0)
        tail = f" Повторю сам через {RETRY_SECONDS // 60} мин. Профили на Chrome/Edge работают и без него."
        if code in (403, 429) or "rate limit" in text.lower():
            return ("Не удалось скачать браузер Camoufox: GitHub временно ограничил запросы с вашего IP "
                    "(лимит 60 в час, часто бывает с VPN или общим IP). Подождите или смените VPN и нажмите «Повторить»."
                    + tail)
        if isinstance(exc, (requests.ConnectionError, requests.Timeout)):
            return "Не удалось скачать браузер Camoufox: нет связи с GitHub. Проверьте интернет или VPN." + tail
        return f"Не удалось подготовить браузер: {text}"
