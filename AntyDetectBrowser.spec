# PyInstaller build: pyinstaller --noconfirm AntyDetectBrowser.spec  ->  dist/AntyDetectBrowser/
import sys

from PyInstaller.utils.hooks import collect_all

datas = [("app/web", "app/web"), ("app/chromium_init.js", "app"), ("assets/icon.ico", "assets")]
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

# drop GUI backends we never use on Windows (smaller build, fewer warnings)
skip = ("webview.platforms.qt", "webview.platforms.gtk", "webview.platforms.cocoa",
        "webview.platforms.android", "webview.platforms.cef")
if sys.platform == "win32":
    hiddenimports = [h for h in hiddenimports if not h.startswith(skip)]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "matplotlib", "PIL", "IPython", "pytest", "PyQt5", "PyQt6", "PySide2", "PySide6",
              "numpy.tests", "unittest", "pydoc_data"],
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
    icon="assets/icon.ico",
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="AntyDetectBrowser")
