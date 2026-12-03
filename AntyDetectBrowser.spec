# PyInstaller build: pyinstaller --noconfirm AntyDetectBrowser.spec  ->  dist/AntyDetectBrowser/
# Windows: a folder with AntyDetectBrowser.exe (packed into the installer by Inno Setup)
# macOS:   dist/RRK Browser.app        Linux: dist/AntyDetectBrowser/ (Qt window)
import re
import sys

from PyInstaller.utils.hooks import collect_all

WIN, MAC = sys.platform == "win32", sys.platform == "darwin"
VERSION = re.search(r'__version__ = "([^"]+)"', open("app/__init__.py", encoding="utf-8").read()).group(1)

datas = [("app/web", "app/web"), ("app/chromium_init.js", "app"), ("assets/icon.ico", "assets"), ("assets/icon.png", "assets")]
binaries, hiddenimports = [], ["app.api", "socks", "maxminddb", "cryptography.hazmat.primitives.ciphers.aead"]
# stdlib modules that user automation scripts (<data>/scripts/*.py) commonly import
hiddenimports += ["csv", "random", "string", "secrets", "statistics", "itertools", "collections",
                  "datetime", "zoneinfo", "calendar", "uuid", "hashlib", "base64", "urllib.request",
                  "urllib.parse", "http.cookies", "sqlite3", "logging", "logging.handlers",
                  "concurrent.futures", "asyncio", "textwrap", "pprint", "decimal", "fractions"]
# packages that ship data files / load modules dynamically
for pkg in ("camoufox", "playwright", "fpgen", "language_tags", "webview", "ua_parser", "screeninfo"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

# only the window backend of this OS: Edge WebView2 on Windows, Cocoa/WebKit on macOS, Qt on Linux
if WIN:
    skip = ("webview.platforms.qt", "webview.platforms.gtk", "webview.platforms.cocoa", "webview.platforms.android",
            "webview.platforms.cef")
elif MAC:
    skip = ("webview.platforms.qt", "webview.platforms.gtk", "webview.platforms.winforms",
            "webview.platforms.edgechromium", "webview.platforms.mshtml", "webview.platforms.android", "webview.platforms.cef")
else:
    skip = ("webview.platforms.gtk", "webview.platforms.cocoa", "webview.platforms.winforms",
            "webview.platforms.edgechromium", "webview.platforms.mshtml", "webview.platforms.android", "webview.platforms.cef")
    hiddenimports += ["qtpy", "PyQt6.QtWebEngineWidgets", "PyQt6.QtWebEngineCore", "PyQt6.QtWebChannel",
                      "PyQt6.QtNetwork", "PyQt6.QtPrintSupport"]
hiddenimports = [h for h in hiddenimports if not h.startswith(skip)]

excludes = ["tkinter", "matplotlib", "PIL", "IPython", "pytest", "PyQt5", "PySide2", "PySide6", "numpy.tests",
            "unittest", "pydoc_data"]
if WIN or MAC:
    excludes += ["PyQt6"]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AntyDetectBrowser",
    icon="assets/icon.ico" if WIN else "assets/icon.png" if MAC else None,
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="AntyDetectBrowser")
if MAC:
    app = BUNDLE(
        coll,
        name="RRK Browser.app",
        icon="assets/icon.png",
        bundle_identifier="com.rrk.browser",
        version=VERSION,
        info_plist={"NSHighResolutionCapable": True, "CFBundleShortVersionString": VERSION,
                    "CFBundleVersion": VERSION, "LSMinimumSystemVersion": "11.0"},
    )
