"""Anty Detect Browser: profile manager window (pywebview + Edge WebView2 on Windows)."""
import sys

from app import paths


def _redirect_output() -> None:
    """A windowed .exe has no console: sys.stdout is None and any print() (e.g. download
    progress bars) would crash. Send everything to app.log instead."""
    if paths.FROZEN or sys.stdout is None:
        log = open(paths.LOG_FILE, "a", encoding="utf-8", buffering=1)  # noqa: SIM115
        sys.stdout = sys.stderr = log


def _single_instance() -> bool:
    if sys.platform != "win32":
        return True
    import ctypes

    kernel32 = ctypes.windll.kernel32
    _single_instance.handle = kernel32.CreateMutexW(None, False, "AntyDetectBrowser.SingleInstance")
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        ctypes.windll.user32.MessageBoxW(None, "Anty Detect Browser уже запущен.", "Anty Detect Browser", 0x40)
        return False
    return True


def selftest() -> int:
    """Used by CI on the built .exe: every runtime import must resolve."""
    import importlib

    for mod in ("webview", "camoufox.sync_api", "camoufox.fingerprints", "playwright.sync_api",
                "maxminddb", "socks", "app.api", "app.localapi", "app.backup", "app.updater",
                "app.scripts", "app.secure", "app.fpconfig", "app.warmup", "app.windows",
                "app.scheduler", "app.sync", "app.totp", "app.scenarios",
                "app.netinfo", "app.telegram", "app.cloudsync",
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


def main() -> None:
    _redirect_output()
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if not _single_instance():
        return

    import webview

    from app.api import Api

    api = Api()
    window = webview.create_window(
        "Anty Detect Browser",
        url=str(paths.WEB_DIR / "index.html"),
        js_api=api,
        width=1320,
        height=820,
        min_size=(1060, 640),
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
                None, f"Запущено браузеров: {n}. Закрыть их и выйти?", "Anty Detect Browser", 0x04 | 0x20)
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
