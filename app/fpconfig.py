"""Per-profile fingerprint settings (Dolphin-style "real / noise / manual / off" switches)
translated into Camoufox launch options.

Camoufox checks the whole identity for coherence, so only switches it can honour without
leaking are offered. Not offered on purpose (Firefox does not expose them to websites, or
Camoufox protects them itself): device memory, MAC address, device name, client rects,
audio noise, video stream spoofing. Do Not Track is left as real Firefox has it (off): setting
navigator.doNotTrack makes Camoufox skip its CPU-core and architecture fix-ups.
"""
from __future__ import annotations

import copy
import re
import shlex
from typing import Any, Dict, List, Optional

# Dolphin's default list: remote-desktop / VNC / TeamViewer / AnyDesk ports that sites scan on localhost
DEFAULT_PORTS = "3389,5900,5800,7070,6568,5938,63333,5901,5902,5903,5950,5931,5939,6039,5944,6040,5279,2112"

DEFAULTS: Dict[str, Any] = {
    "webrtc": "auto",          # auto (IP of the proxy) | manual | off
    "webrtc_ip": "",
    "canvas": "auto",          # auto | noise | real
    "webgl": "auto",           # auto | off
    "webgl_info": "auto",      # auto | manual
    "gpu": "",                 # "vendor|renderer" from list_gpus()
    "webgpu": "auto",          # auto | off
    "timezone": "auto",        # auto (by IP) | manual
    "timezone_value": "",
    "geolocation": "auto",     # auto (by IP) | ask | block | manual
    "lat": "", "lon": "", "accuracy": "",
    "cpu": "auto",             # auto (real, snapped) | fingerprint | manual
    "cpu_value": 8,
    "screen": "auto",          # auto | manual
    "screen_value": "1920x1080",
    "media": "auto",           # auto | manual | off
    "mics": 1, "cams": 1, "speakers": 1,
    "ports_protect": True,
    "ports": DEFAULT_PORTS,
    "humanize": False,         # human-like cursor moves for scripts
    "args": "",                # browser command line switches
    "prefs": "",               # about:config overrides, one "key = value" per line
}

_CHOICES = {
    "webrtc": {"auto", "manual", "off"}, "canvas": {"auto", "noise", "real"}, "webgl": {"auto", "off"},
    "webgl_info": {"auto", "manual"}, "webgpu": {"auto", "off"}, "timezone": {"auto", "manual"},
    "geolocation": {"auto", "ask", "block", "manual"}, "cpu": {"auto", "fingerprint", "manual"},
    "screen": {"auto", "manual"}, "media": {"auto", "manual", "off"},
}


def normalize(fp: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Fill defaults, validate. Raises ValueError with a message for the user."""
    out = dict(DEFAULTS)
    for k, v in (fp or {}).items():
        if k in DEFAULTS:
            out[k] = v
    for k, allowed in _CHOICES.items():
        if out[k] not in allowed:
            out[k] = DEFAULTS[k]
    for k in ("ports_protect", "humanize"):
        out[k] = bool(out[k])
    for k in ("mics", "cams", "speakers"):
        out[k] = _int(out[k], 0, 8, k)
    out["cpu_value"] = _int(out["cpu_value"], 1, 64, "Ядра CPU")
    if out["webrtc"] == "manual":
        import ipaddress

        try:
            ipaddress.ip_address(str(out["webrtc_ip"]).strip())
        except ValueError:
            raise ValueError("WebRTC: укажите корректный IP") from None
        out["webrtc_ip"] = str(out["webrtc_ip"]).strip()
    if out["timezone"] == "manual" and not re.fullmatch(r"[A-Za-z_]+(/[A-Za-z0-9_+\-]+){0,2}|UTC",
                                                         str(out["timezone_value"]).strip()):
        raise ValueError("Часовой пояс: укажите в формате Europe/Moscow")
    out["timezone_value"] = str(out["timezone_value"]).strip()
    if out["geolocation"] == "manual":
        try:
            lat, lon = float(out["lat"]), float(out["lon"])
        except (TypeError, ValueError):
            raise ValueError("Геолокация: укажите широту и долготу числами") from None
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Геолокация: широта от -90 до 90, долгота от -180 до 180")
        out["lat"], out["lon"] = lat, lon
        out["accuracy"] = float(out["accuracy"]) if str(out["accuracy"]).strip() else 50.0
    if out["screen"] == "manual":
        m = re.fullmatch(r"\s*(\d{3,5})\s*[xх×*]\s*(\d{3,5})\s*", str(out["screen_value"]))
        if not m:
            raise ValueError("Экран: укажите размер как 1920x1080")
        out["screen_value"] = f"{int(m.group(1))}x{int(m.group(2))}"
    if out["webgl_info"] == "manual" and "|" not in str(out["gpu"]):
        raise ValueError("WebGL: выберите видеокарту из списка")
    ports = [p.strip() for p in str(out["ports"]).replace(";", ",").split(",") if p.strip()]
    if any(not p.isdigit() or not 0 < int(p) < 65536 for p in ports):
        raise ValueError("Порты: числа от 1 до 65535 через запятую")
    out["ports"] = ",".join(ports)
    try:
        shlex.split(str(out["args"]))
    except ValueError as exc:
        raise ValueError(f"Параметры запуска: {exc}") from None
    parse_prefs(str(out["prefs"]))
    return out


def _int(v: Any, lo: int, hi: int, name: str) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise ValueError(f"{name}: нужно число") from None
    if not lo <= n <= hi:
        raise ValueError(f"{name}: от {lo} до {hi}")
    return n


def parse_prefs(text: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith(("#", "//")):
            continue
        key, sep, val = line.partition("=")
        key, val = key.strip(), val.strip()
        if not sep or not re.fullmatch(r"[\w.\-\[\]]+", key):
            raise ValueError(f"about:config, строка {n}: нужно key = value")
        low = val.lower()
        if low in ("true", "false"):
            out[key] = low == "true"
        elif re.fullmatch(r"-?\d+", val):
            out[key] = int(val)
        else:
            out[key] = val.strip('"').strip("'")
    return out


def needs_own_geo(fp: Dict[str, Any]) -> bool:
    """Manual geolocation or WebRTC IP: Camoufox's geoip would overwrite them, so the app
    looks the location up itself."""
    return fp["geolocation"] == "manual" or fp["webrtc"] == "manual"


def screen_constraint(fp: Dict[str, Any]):
    """camoufox Screen bound used when (re)generating the fingerprint."""
    if fp.get("screen") != "manual":
        return None
    from camoufox.fingerprints import Screen

    w, h = (int(x) for x in fp["screen_value"].split("x"))
    return Screen(min_width=w, max_width=w, min_height=h, max_height=h)


def apply(opts: Dict[str, Any], fp_raw: Optional[Dict[str, Any]], exit_ip: str, geoip_on: bool) -> None:
    """Modify Camoufox launch options in place."""
    fp = normalize(fp_raw)
    config: Dict[str, Any] = opts.setdefault("config", {})
    prefs: Dict[str, Any] = opts.setdefault("firefox_user_prefs", {})

    # --- WebRTC
    if fp["webrtc"] == "off":
        opts["block_webrtc"] = True

    # --- canvas / WebGL / WebGPU
    if fp["canvas"] == "noise":
        opts["canvas_noise"] = True
    elif fp["canvas"] == "real":
        opts["canvas_noise"] = False
    if fp["webgl"] == "off":
        opts["block_webgl"] = True
    elif fp["webgl_info"] == "manual":
        vendor, renderer = fp["gpu"].split("|", 1)
        opts["webgl_config"] = (vendor, renderer)
    if fp["webgpu"] == "off":
        prefs["dom.webgpu.enabled"] = False

    # --- timezone (Camoufox's geoip only fills it when not set: manual wins)
    if fp["timezone"] == "manual":
        config["timezone"] = fp["timezone_value"]

    # --- geolocation
    if fp["geolocation"] == "block":
        prefs["permissions.default.geo"] = 2
    elif fp["geolocation"] == "ask":
        prefs["permissions.default.geo"] = 0

    if needs_own_geo(fp) and geoip_on and exit_ip:
        from camoufox.geolocation import get_geolocation

        geo = get_geolocation(exit_ip).as_config()
        for k, v in geo.items():
            if k in ("timezone", "locale:language", "locale:region", "locale:script"):
                config.setdefault(k, v)
            else:
                config[k] = v
        opts["geoip"] = False
        if fp["webrtc"] == "auto":
            config["webrtc:ipv4" if ":" not in exit_ip else "webrtc:ipv6"] = exit_ip
    if fp["webrtc"] == "manual":
        ip = fp["webrtc_ip"]
        config["webrtc:ipv4" if ":" not in ip else "webrtc:ipv6"] = ip
    if fp["geolocation"] == "manual":
        config["geolocation:latitude"] = fp["lat"]
        config["geolocation:longitude"] = fp["lon"]
        config["geolocation:accuracy"] = fp["accuracy"]
    if fp["geolocation"] in ("block", "ask"):
        for k in ("geolocation:latitude", "geolocation:longitude", "geolocation:accuracy"):
            config.pop(k, None)

    # --- CPU cores: a reported count the page can't measure is a tell, so a kept or manual
    # value pins the browser to that many cores (Windows/Linux)
    if fp["cpu"] in ("fingerprint", "manual"):
        opts["pin_cpu_cores"] = True
        if fp["cpu"] == "manual" and isinstance(opts.get("fingerprint"), dict):
            fpd = copy.deepcopy(opts["fingerprint"])
            nav = fpd.get("navigator")
            if isinstance(nav, dict):
                nav["hardwareConcurrency"] = fp["cpu_value"]
            opts["fingerprint"] = fpd

    # --- media devices
    if fp["media"] == "off":
        config["mediaDevices:enabled"] = False
    elif fp["media"] == "manual":
        config.update({"mediaDevices:enabled": True, "mediaDevices:micros": fp["mics"],
                       "mediaDevices:webcams": fp["cams"], "mediaDevices:speakers": fp["speakers"]})

    # --- extra
    if fp["ports_protect"] and fp["ports"]:
        prefs["network.security.ports.banned"] = fp["ports"]
    if fp["humanize"]:
        opts["humanize"] = True
    if fp["args"].strip():
        opts["args"] = shlex.split(fp["args"], posix=False)
    prefs.update(parse_prefs(fp["prefs"]))


def list_gpus(os_name: str) -> List[Dict[str, str]]:
    from camoufox.webgl import firefox_gpus

    return [{"value": f"{v}|{r}", "vendor": v, "renderer": r}
            for v, r in sorted(firefox_gpus(os_name), key=lambda x: (x[0].lower(), x[1].lower()))]


def check_gpu(fp: Dict[str, Any], os_name: str) -> None:
    if fp.get("webgl_info") != "manual":
        return
    try:
        known = {g["value"] for g in list_gpus(os_name)}
    except Exception:  # noqa: BLE001  camoufox not ready: checked again at launch
        return
    if fp.get("gpu") not in known:
        raise ValueError("WebGL: эта видеокарта не встречается у выбранной ОС, выберите другую")
