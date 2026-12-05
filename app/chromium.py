"""Chromium engine: a profile opens in the Chrome or Edge installed on this PC (via Playwright).

Masking is done at the JS/CDP level (user agent and client hints, screen, CPU, memory, WebGL
vendor, canvas and audio noise, timezone, language, geolocation, WebRTC). That is weaker than
Camoufox, which changes these values inside the browser engine itself: a careful site can still
see the real fonts, GPU rendering and, if the OS is spoofed, OS-specific APIs. The UI says so.
"""
from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

from . import fpconfig
from .proxy import ProxyInfo
from .storage import Profile

_VERSION_CACHE: Dict[str, str] = {}


# ------------------------------------------------------------------ finding the browser
def _candidates() -> List[Tuple[str, str]]:
    """(kind, path) of usual install locations for this OS. kind: chrome | msedge | chromium."""
    out: List[Tuple[str, str]] = []
    if sys.platform.startswith("win"):
        roots = [os.environ.get(k, "") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        for root in filter(None, roots):
            out.append(("chrome", os.path.join(root, "Google", "Chrome", "Application", "chrome.exe")))
            out.append(("msedge", os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe")))
    elif sys.platform == "darwin":
        for base in ("/Applications", os.path.expanduser("~/Applications")):
            out.append(("chrome", f"{base}/Google Chrome.app/Contents/MacOS/Google Chrome"))
            out.append(("msedge", f"{base}/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"))
            out.append(("chromium", f"{base}/Chromium.app/Contents/MacOS/Chromium"))
    else:
        for kind, names in (("chrome", ("google-chrome", "google-chrome-stable")),
                            ("msedge", ("microsoft-edge", "microsoft-edge-stable")),
                            ("chromium", ("chromium", "chromium-browser"))):
            for n in names:
                if p := shutil.which(n):
                    out.append((kind, p))
    return out


def _kind_of(path: str) -> str:
    low = path.lower()
    return "msedge" if "edge" in low else "chrome" if "chrome" in Path(low).name and "chromium" not in low else "chromium"


def browser_version(path: str) -> str:
    """Full version like 131.0.6778.86, or "" if unknown."""
    if path in _VERSION_CACHE:
        return _VERSION_CACHE[path]
    ver = ""
    try:
        # Windows: Application\<version>\ next to the exe; no console output from --version there
        for d in Path(path).parent.iterdir():
            if d.is_dir() and re.fullmatch(r"\d+\.\d+\.\d+\.\d+", d.name) and d.name > ver:
                ver = d.name
    except OSError:
        pass
    if not ver and not sys.platform.startswith("win"):
        try:
            out = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=15).stdout
            if m := re.search(r"(\d+\.\d+\.\d+\.\d+)", out):
                ver = m.group(1)
        except (OSError, subprocess.SubprocessError):
            pass
    _VERSION_CACHE[path] = ver
    return ver


NAMES = {"chrome": "Google Chrome", "msedge": "Microsoft Edge", "chromium": "Chromium"}


def find_browsers(custom: str = "") -> List[Dict[str, str]]:
    """Installed Chromium-based browsers: [{kind, name, path, version}], the preferred one first."""
    seen, out = set(), []
    items = []
    if custom.strip():
        items.append((_kind_of(custom.strip()), custom.strip()))
    if env := os.environ.get("ANTY_CHROMIUM"):
        items.append((_kind_of(env), env))
    items += _candidates()
    for kind, path in items:
        key = os.path.normcase(os.path.realpath(path))
        if key in seen or not os.path.isfile(path):
            continue
        seen.add(key)
        out.append({"kind": kind, "name": NAMES[kind], "path": path, "version": browser_version(path)})
    return out


# ------------------------------------------------------------------ fingerprint
HOST_OS = "windows" if sys.platform.startswith("win") else "macos" if sys.platform == "darwin" else "linux"

SCREENS = {
    "windows": [(1920, 1080)] * 4 + [(1366, 768), (1536, 864), (2560, 1440), (1600, 900), (1440, 900)],
    "macos": [(1440, 900), (1512, 982), (1728, 1117), (1920, 1080), (2560, 1440), (1680, 1050)],
    "linux": [(1920, 1080)] * 3 + [(2560, 1440), (1366, 768), (1600, 900)],
}
TASKBAR = {"windows": 40, "macos": 25, "linux": 27}
GPUS = {
    "windows": [
        ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 (0x00002504) Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce GTX 1650 (0x00001F82) Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (NVIDIA)", "ANGLE (NVIDIA, NVIDIA GeForce RTX 4060 (0x00002882) Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) UHD Graphics 620 (0x00005917) Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (Intel)", "ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x00009A49) Direct3D11 vs_5_0 ps_5_0, D3D11)"),
        ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon RX 6600 (0x000073FF) Direct3D11 vs_5_0 ps_5_0, D3D11)"),
    ],
    "macos": [
        ("Google Inc. (Apple)", "ANGLE (Apple, ANGLE Metal Renderer: Apple M1, Unspecified Version)"),
        ("Google Inc. (Apple)", "ANGLE (Apple, ANGLE Metal Renderer: Apple M2, Unspecified Version)"),
        ("Google Inc. (Apple)", "ANGLE (Apple, ANGLE Metal Renderer: Apple M1 Pro, Unspecified Version)"),
        ("Google Inc. (Intel Inc.)", "ANGLE (Intel Inc., Intel(R) Iris(TM) Plus Graphics 655, OpenGL 4.1)"),
    ],
    "linux": [
        ("Google Inc. (Intel)", "ANGLE (Intel, Mesa Intel(R) UHD Graphics 620 (KBL GT2), OpenGL 4.6)"),
        ("Google Inc. (NVIDIA Corporation)", "ANGLE (NVIDIA Corporation, NVIDIA GeForce GTX 1660/PCIe/SSE2, OpenGL 4.5.0)"),
        ("Google Inc. (AMD)", "ANGLE (AMD, AMD Radeon RX 580 Series (radeonsi, polaris10, LLVM 15.0.7), OpenGL 4.6)"),
    ],
}
UA_OS = {"windows": "Windows NT 10.0; Win64; x64", "macos": "Macintosh; Intel Mac OS X 10_15_7", "linux": "X11; Linux x86_64"}
NAV_PLATFORM = {"windows": "Win32", "macos": "MacIntel", "linux": "Linux x86_64"}
CH_PLATFORM = {"windows": ("Windows", "15.0.0"), "macos": ("macOS", "14.6.1"), "linux": ("Linux", "6.8.0")}


def fingerprint(profile: Profile) -> Dict[str, Any]:
    """Stable per-profile values, kept in chromium.json; regenerated when the OS changes."""
    path = profile.dir / "chromium.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("os") == profile.os:
            return data
    except (OSError, ValueError):
        pass
    rng = random.Random()
    os_name = profile.os if profile.os in SCREENS else "windows"
    data = {
        "os": profile.os,
        "screen": list(rng.choice(SCREENS[os_name])),
        "cores": rng.choice([4, 8, 8, 12, 16]),
        "memory": rng.choice([4, 8, 8, 8]),
        "gpu": list(rng.choice(GPUS[os_name])),
        "seed": rng.randrange(1, 2 ** 31),
    }
    profile.dir.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return data


def user_agent(os_name: str, kind: str, version: str) -> Tuple[str, Dict[str, Any]]:
    """Reduced UA string (as Chrome sends it now) and the matching client hints metadata."""
    major = (version or "131").split(".")[0]
    full = version or f"{major}.0.0.0"
    ua = (f"Mozilla/5.0 ({UA_OS.get(os_name, UA_OS['windows'])}) AppleWebKit/537.36 (KHTML, like Gecko) "
          f"Chrome/{major}.0.0.0 Safari/537.36" + (f" Edg/{major}.0.0.0" if kind == "msedge" else ""))
    brand = {"chrome": "Google Chrome", "msedge": "Microsoft Edge", "chromium": "Chromium"}[kind]
    brands = [{"brand": "Not)A;Brand", "version": "99"}, {"brand": "Chromium", "version": major}]
    full_list = [{"brand": "Not)A;Brand", "version": "99.0.0.0"}, {"brand": "Chromium", "version": full}]
    if kind != "chromium":
        brands.append({"brand": brand, "version": major})
        full_list.append({"brand": brand, "version": full})
    plat, plat_ver = CH_PLATFORM.get(os_name, CH_PLATFORM["windows"])
    meta = {"brands": brands, "fullVersionList": full_list, "fullVersion": full, "platform": plat,
            "platformVersion": plat_ver, "architecture": "arm" if os_name == "macos" else "x86",
            "bitness": "64", "model": "", "mobile": False, "wow64": False}
    return ua, meta


def geo_for(ip: str) -> Dict[str, Any]:
    """Timezone, locale and coordinates of an IP from the local GeoIP base (empty if unknown)."""
    if not ip:
        return {}
    try:
        from .setup import import_camoufox

        import_camoufox()
        from camoufox.geolocation import get_geolocation

        g = get_geolocation(ip)
        loc = g.locale
        lang = getattr(loc, "language", "") or ""
        region = getattr(loc, "region", "") or ""
        return {"timezone": g.timezone or "", "locale": f"{lang}-{region}" if lang and region else lang,
                "lat": g.latitude, "lon": g.longitude, "accuracy": getattr(g, "accuracy", 50) or 50}
    except Exception:  # noqa: BLE001  geo is a bonus
        return {}


# Playwright's own switches that a normal Chrome does not have. Some of them make the installed Chrome show
# "You are using an unsupported command-line flag ... Stability and security will suffer" or
# "Chrome is being controlled by automated test software" under the address bar; others turn off the
# popup blocker, back/forward cache or component updates, which a real user always has.
# Our own args must not add such flags either: --disable-blink-features=AutomationControlled shows
# the same "unsupported command-line flag" bar in real Chrome; navigator.webdriver is hidden by
# chromium_init.js instead.
IGNORED_DEFAULT_ARGS = [
    "--enable-automation",                               # "controlled by automated test software" bar
    "--enable-unsafe-swiftshader",                       # "unsupported command-line flag" bar
    "--unsafely-disable-devtools-self-xss-warnings",     # same bar
    "--disable-infobars",                                # only works in Chrome for Testing anyway
    "--disable-extensions",
    "--disable-popup-blocking",
    "--disable-back-forward-cache",
    "--disable-component-update",
    "--disable-default-apps",
    "--disable-field-trial-config",
    "--force-color-profile=srgb",
]


def mark_clean_exit(user_data_dir: Path) -> None:
    """A window closed by the app or a killed process leaves exit_type "Crashed" in Preferences, and Chrome
    then shows a "Restore pages?" bubble on the next start. Tabs are restored by the app itself."""
    f = user_data_dir / "Default" / "Preferences"
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        prof = data.setdefault("profile", {})
        if prof.get("exit_type") == "Normal" and prof.get("exited_cleanly") is True:
            return
        prof.update(exit_type="Normal", exited_cleanly=True)
        f.write_text(json.dumps(data), encoding="utf-8")
    except (OSError, ValueError, AttributeError):
        pass


INIT_JS = (Path(__file__).with_name("chromium_init.js")).read_text(encoding="utf-8")


def build(profile: Profile, browser: Dict[str, str], proxy: Optional[ProxyInfo], bridge_port: int,
          headless: bool, exit_ip: str) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """(launch_persistent_context kwargs, init script config, CDP user agent override)."""
    fp = fpconfig.normalize(profile.fp)
    data = fingerprint(profile)
    geo = geo_for(exit_ip) if profile.geoip else {}

    screen = data["screen"]
    if fp["screen"] == "manual":
        screen = [int(x) for x in fp["screen_value"].split("x")]
    cores = fp["cpu_value"] if fp["cpu"] == "manual" else data["cores"]

    locale = ""
    if profile.locale.strip():
        locale = profile.locale.split(",")[0].strip()
    elif geo.get("locale"):
        locale = geo["locale"]
    languages = [locale, locale.split("-")[0]] if "-" in locale else [locale] if locale else []
    if locale and "en" not in [l.split("-")[0] for l in languages]:
        languages += ["en-US", "en"]
    timezone = fp["timezone_value"] if fp["timezone"] == "manual" else geo.get("timezone", "")

    ua, meta = user_agent(profile.os, browser["kind"], browser.get("version", ""))
    win_w, win_h = min(screen[0], 1440), min(screen[1] - TASKBAR.get(profile.os, 40), 900)
    args = [f"--user-agent={ua}", "--no-first-run",
            "--no-default-browser-check", f"--window-size={win_w},{win_h}"]
    if languages:
        args.append(f"--lang={languages[0]}")
    no_rtc = fp["webrtc"] == "off" or profile.block_webrtc
    if proxy and not no_rtc:
        # WebRTC only through the proxy: the page never sees the real IP
        args.append("--force-webrtc-ip-handling-policy=disable_non_proxied_udp")
    if profile.block_images:
        args.append("--blink-settings=imagesEnabled=false")
    if fp["args"].strip():
        import shlex

        args += shlex.split(fp["args"], posix=False)

    kw: Dict[str, Any] = dict(
        user_data_dir=str(profile.dir / "chromium"),
        executable_path=browser["path"],
        headless=headless,
        args=args,
        ignore_default_args=IGNORED_DEFAULT_ARGS,
        # Playwright adds --no-sandbox unless asked: Chrome then shows a yellow warning bar and runs less safely.
        # Only root on Linux cannot use the sandbox.
        chromium_sandbox=not (sys.platform.startswith("linux") and hasattr(os, "geteuid") and os.geteuid() == 0),
        no_viewport=not headless,
        accept_downloads=True,
        user_agent=ua,
    )
    if headless:
        kw["viewport"] = {"width": win_w, "height": win_h}
        kw["screen"] = {"width": screen[0], "height": screen[1]}
    if locale:
        kw["locale"] = locale
    if timezone:
        kw["timezone_id"] = timezone
    if fp["geolocation"] == "manual":
        kw["geolocation"] = {"latitude": fp["lat"], "longitude": fp["lon"], "accuracy": fp["accuracy"]}
    elif fp["geolocation"] == "auto" and geo.get("lat") is not None:
        kw["geolocation"] = {"latitude": geo["lat"], "longitude": geo["lon"], "accuracy": float(geo.get("accuracy") or 50)}
    if "geolocation" in kw:
        kw["permissions"] = ["geolocation"]
    if proxy:
        if bridge_port:
            kw["proxy"] = {"server": f"http://127.0.0.1:{bridge_port}"}
        else:
            p = {"server": f"{proxy.scheme}://{proxy.host}:{proxy.port}"}
            if proxy.username:
                p.update(username=proxy.username, password=proxy.password)
            kw["proxy"] = p

    cfg = {
        "cores": cores, "memory": data["memory"], "platform": NAV_PLATFORM.get(profile.os, "Win32"),
        "screen": screen, "taskbar": TASKBAR.get(profile.os, 40), "gpu": data["gpu"],
        "noWebgl": fp["webgl"] == "off", "noise": fp["canvas"] != "real", "seed": data["seed"],
        "noRtc": no_rtc, "languages": languages,
    }
    override = {"userAgent": ua, "platform": NAV_PLATFORM.get(profile.os, "Win32"), "userAgentMetadata": meta}
    if languages:
        override["acceptLanguage"] = ",".join(languages)
    return kw, cfg, override


@contextmanager
def launch(profile: Profile, proxy: Optional[ProxyInfo], bridge_port: int = 0, headless: bool = False,
           exit_ip: str = "", custom_path: str = "") -> Iterator[Any]:
    """Context manager like Camoufox(...): yields a persistent BrowserContext."""
    browsers = find_browsers(custom_path)
    if not browsers:
        raise RuntimeError("Не найден Chrome или Edge: установите один из них или укажите путь в Настройках")
    kw, cfg, override = build(profile, browsers[0], proxy, bridge_port, headless, exit_ip)
    mark_clean_exit(Path(kw["user_data_dir"]))
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(**kw)
        from .launcher import driver_pid

        ctx._anty_driver_pid = driver_pid(pw)
        try:
            ctx.add_init_script(INIT_JS.replace("__CFG__", json.dumps(cfg)))

            def emulate(page) -> None:
                try:
                    s = ctx.new_cdp_session(page)
                    s.send("Network.setUserAgentOverride", override)
                    s.send("Emulation.setUserAgentOverride", override)
                except Exception:  # noqa: BLE001  page closed meanwhile
                    pass

            for page in ctx.pages:
                emulate(page)
            ctx.on("page", emulate)
            yield ctx
        finally:
            try:
                ctx.close()
            except Exception:  # noqa: BLE001
                pass
