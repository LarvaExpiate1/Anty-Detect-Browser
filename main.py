"""Anty Detect Browser: profile manager window (pywebview + Edge WebView2 on Windows)."""
import sys
from pathlib import Path

import webview

from app.api import Api

WEB = Path(__file__).resolve().parent / "app" / "web" / "index.html"


def main() -> None:
    api = Api()
    window = webview.create_window(
        "Anty Detect Browser",
        url=str(WEB),
        js_api=api,
        width=1320,
        height=820,
        min_size=(1060, 640),
        background_color="#0e1016",
        text_select=False,
    )

    def on_closing():
        n = api.running_count()
        if n and sys.platform == "win32":
            import ctypes  # native dialog: safe to call from the closing handler
            MB_YESNO, MB_ICONQUESTION, IDYES = 0x04, 0x20, 6
            answer = ctypes.windll.user32.MessageBoxW(
                None, f"Запущено браузеров: {n}. Закрыть их и выйти?", "Anty Detect Browser",
                MB_YESNO | MB_ICONQUESTION)
            if answer != IDYES:
                return False  # cancel closing
        api.shutdown()
        return True

    window.events.closing += on_closing
    gui = "edgechromium" if sys.platform == "win32" else None
    webview.start(gui=gui, debug="--debug" in sys.argv, private_mode=False)


if __name__ == "__main__":
    main()
