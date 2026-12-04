"""RRK Browser: profile manager window (pywebview: Edge WebView2 on Windows, WebKit on macOS, Qt on Linux)."""
import sys

from app import paths


def _clear_stale_webview_cache() -> None:
    """After an update WebView2 may keep serving the old index.html/app.js from its HTTP cache:
    drop the cache (not cookies or localStorage) once per new version."""
    import shutil

    from app import __version__

    root = paths.DATA_DIR / "webview"
    marker = root / "ui_version.txt"
    try:
        if marker.exists() and marker.read_text(encoding="utf-8").strip() == __version__:
            return
        for d in root.glob("**/Default"):
            for name in ("Cache", "Code Cache", "GPUCache", "Service Worker"):
                shutil.rmtree(d / name, ignore_errors=True)
        root.mkdir(parents=True, exist_ok=True)
        marker.write_text(__version__, encoding="utf-8")
    except OSError:
        pass


def _redirect_output() -> None:
    """A windowed .exe has no console: sys.stdout is None and any print() (e.g. download
    progress bars) would crash. Send everything to app.log instead."""
    if paths.FROZEN or sys.stdout is None:
        log = open(paths.LOG_FILE, "a", encoding="utf-8", buffering=1)  # noqa: SIM115
        sys.stdout = sys.stderr = log


def _single_instance() -> bool:
    if sys.platform != "win32":
        import fcntl

        _single_instance.fh = open(paths.DATA_DIR / ".instance.lock", "w")  # noqa: SIM115  held while running
        try:
            fcntl.flock(_single_instance.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("RRK Browser is already running")
            return False
        return True
    import ctypes

    kernel32 = ctypes.windll.kernel32
    _single_instance.handle = kernel32.CreateMutexW(None, False, "AntyDetectBrowser.SingleInstance")
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        ctypes.windll.user32.MessageBoxW(None, "RRK Browser уже запущен.", "RRK Browser", 0x40)
        return False
    return True


def selftest() -> int:
    """Used by CI on the built .exe: every runtime import must resolve."""
    import importlib

    for mod in ("webview", "camoufox.sync_api", "camoufox.fingerprints", "playwright.sync_api",
                "maxminddb", "socks", "app.api", "app.localapi", "app.backup", "app.updater",
                "app.scripts", "app.secure", "app.fpconfig", "app.warmup", "app.windows",
                "app.scheduler", "app.sync", "app.totp", "app.scenarios",
                "app.netinfo", "app.telegram", "app.cloudsync", "app.importer", "app.human", "app.chromium", "app.stats",
                "app.apimix.profiles", "app.apimix.browser", "app.apimix.team", "app.apimix.system",
                "cryptography.hazmat.primitives.ciphers.aead"):
        importlib.import_module(mod)
    from playwright._impl._driver import compute_driver_executable

    driver = compute_driver_executable()
    node = driver[0] if isinstance(driver, tuple) else driver
    from pathlib import Path

    assert Path(node).exists(), f"playwright driver missing: {node}"
    assert (paths.WEB_DIR / "index.html").exists(), "web assets missing"
    print("selftest ok")
    return 0


def _window_size(webview) -> tuple:
    """1320x820, but never bigger than the screen (a laptop with 125-150 % scaling has ~1100x620)."""
    width, height = 1320, 820
    try:
        screen = webview.screens[0]
        width = max(800, min(width, int(screen.width) - 40))
        height = max(520, min(height, int(screen.height) - 80))   # room for the taskbar and title bar
    except Exception:  # noqa: BLE001  screen size unknown: keep the default
        pass
    return width, height


def main() -> None:
    _redirect_output()
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if not _single_instance():
        return

    import webview

    from app.api import Api

    _clear_stale_webview_cache()
    api = Api()
    width, height = _window_size(webview)
    window = webview.create_window(
        "RRK Browser",
        url=str(paths.WEB_DIR / "index.html"),
        js_api=api,
        width=width,
        height=height,
        min_size=(800, 520),
        background_color="#0e1016",
        text_select=False,
    )
    api._window = window  # private: pywebview walks public js_api attributes

    def on_closing():
        if api._force_quit:  # quitting to install an update: already shut down
            return True
        n = api.running_count()
        if n and sys.platform == "win32":
            import ctypes  # native dialog: safe to call from the closing handler

            answer = ctypes.windll.user32.MessageBoxW(
                None, f"Запущено браузеров: {n}. Закрыть их и выйти?", "RRK Browser", 0x04 | 0x20)
            if answer != 6:  # IDYES
                return False
        api.shutdown()
        return True

    window.events.closing += on_closing
    webview.start(gui="edgechromium" if sys.platform == "win32" else None,
                  debug="--debug" in sys.argv, private_mode=False,
                  storage_path=str(paths.DATA_DIR / "webview"))


if __name__ == "__main__":
    main()
