"""Proxy quality: latency, ISP and IP type (mobile / residential / datacenter), and the
fingerprint self-check that runs inside a profile and compares what sites see with the proxy."""
from __future__ import annotations

import threading
import time
from typing import Any, Dict, List, Optional

import requests

from .proxy import ProxyInfo, check_proxy

_cache: Dict[str, Dict[str, Any]] = {}
_lock = threading.Lock()
QUALITY_URL = "http://ip-api.com/json/{ip}?fields=status,message,countryCode,city,isp,org,as,mobile,proxy,hosting"


def ip_quality(ip: str, timeout: float = 8) -> Dict[str, Any]:
    """ISP and type of an IP from ip-api.com (free, no key). Empty dict when unavailable."""
    with _lock:
        if ip in _cache:
            return dict(_cache[ip])
    try:
        d = requests.get(QUALITY_URL.format(ip=ip), timeout=timeout).json()
        if d.get("status") != "success":
            return {}
    except Exception:  # noqa: BLE001  (quality is a bonus, never an error)
        return {}
    kind = "mobile" if d.get("mobile") else "datacenter" if d.get("hosting") else "residential"
    out = {"isp": (d.get("isp") or d.get("org") or "")[:60], "asn": (d.get("as") or "").split(" ")[0],
           "city": d.get("city") or "", "kind": kind, "flagged": bool(d.get("proxy"))}
    with _lock:
        if len(_cache) > 2000:
            _cache.clear()
        _cache[ip] = out
    return dict(out)


def check_full(proxy: Optional[ProxyInfo], timeout: float = 12) -> Dict[str, Any]:
    """check_proxy plus latency (ms) and IP quality."""
    t0 = time.monotonic()
    ip, cc, tz = check_proxy(proxy, timeout)
    ms = int((time.monotonic() - t0) * 1000)
    return {"ip": ip, "country": cc, "timezone": tz, "ms": ms, **ip_quality(ip)}


def geo(ip: str) -> Dict[str, str]:
    """Country and timezone of an IP from the local GeoIP database (empty when unknown)."""
    try:
        from .setup import import_camoufox

        import_camoufox()
        from camoufox.geolocation import get_geolocation

        g = get_geolocation(ip)
        return {"country": getattr(g.locale, "region", "") or "", "timezone": g.timezone or ""}
    except Exception:  # noqa: BLE001
        return {"country": "", "timezone": ""}


def fmt_bytes(n: int) -> str:
    n = float(n or 0)
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if n < 1024 or unit == "ГБ":
            return f"{n:.0f} {unit}" if unit in ("Б", "КБ") else f"{n:.1f} {unit}"
        n /= 1024
    return ""


# ------------------------------------------------------------------ fingerprint self-check
# Runs in the profile's page. Camoufox spoofs these values in C++, so they match what sites read.
FP_JS = r"""async () => {
  const out = {};
  const n = navigator;
  out.ua = n.userAgent; out.platform = n.platform; out.webdriver = n.webdriver === true;
  out.languages = Array.from(n.languages || []); out.language = n.language;
  out.cores = n.hardwareConcurrency; out.memory = n.deviceMemory || null;
  out.tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
  out.tzOffset = new Date().getTimezoneOffset();
  out.screen = [screen.width, screen.height, screen.availWidth, screen.availHeight, screen.colorDepth];
  out.window = [innerWidth, innerHeight, outerWidth, outerHeight];
  out.dpr = devicePixelRatio;
  out.dnt = n.doNotTrack;
  out.cookies = n.cookieEnabled;
  out.plugins = (n.plugins || []).length;
  out.touch = n.maxTouchPoints || 0;
  try {
    const c = document.createElement('canvas').getContext('webgl');
    const e = c && c.getExtension('WEBGL_debug_renderer_info');
    out.gl = c ? [e ? c.getParameter(e.UNMASKED_VENDOR_WEBGL) : c.getParameter(c.VENDOR),
                  e ? c.getParameter(e.UNMASKED_RENDERER_WEBGL) : c.getParameter(c.RENDERER)] : null;
  } catch (e) { out.gl = null; }
  try {
    const cv = document.createElement('canvas'); cv.width = 220; cv.height = 30;
    const x = cv.getContext('2d'); x.textBaseline = 'top'; x.font = '14px Arial';
    x.fillStyle = '#f60'; x.fillRect(100, 1, 62, 20); x.fillStyle = '#069'; x.fillText('Anty check ✓ 123', 2, 15);
    const s = cv.toDataURL(); let h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0;
    out.canvas = (h >>> 0).toString(16);
  } catch (e) { out.canvas = ''; }
  try {
    const fonts = ['Arial','Segoe UI','Calibri','Helvetica Neue','Menlo','San Francisco','Ubuntu','DejaVu Sans','Tahoma','Courier New'];
    out.fonts = fonts.filter(f => document.fonts.check('12px "' + f + '"'));
  } catch (e) { out.fonts = []; }
  out.webrtc = [];
  try {
    if (window.RTCPeerConnection) {
      const pc = new RTCPeerConnection({iceServers: [{urls: 'stun:stun.l.google.com:19302'}]});
      pc.createDataChannel('x');
      const ips = new Set();
      pc.onicecandidate = ev => {
        const m = ev.candidate && ev.candidate.candidate.match(/(\d{1,3}(\.\d{1,3}){3}|[0-9a-f]{1,4}(:[0-9a-f]{0,4}){2,7})/i);
        if (m) ips.add(m[1]);
      };
      await pc.setLocalDescription(await pc.createOffer());
      await new Promise(r => setTimeout(r, 2500));
      pc.close(); out.webrtc = Array.from(ips);
    } else { out.webrtc_off = true; }
  } catch (e) { out.webrtc_off = true; }
  try {
    const r = await fetch('https://api.ipify.org?format=json', {cache: 'no-store'});
    out.ip = (await r.json()).ip;
  } catch (e) { out.ip = ''; }
  return out;
}"""

_OS_UA = {"windows": "Windows", "macos": "Mac OS X", "linux": "Linux"}
# main language of a country (for the "language matches the IP" check)
_COUNTRY_LANG = {"RU": "ru", "UA": "uk", "BY": "ru", "KZ": "ru", "US": "en", "GB": "en", "CA": "en", "AU": "en",
                 "DE": "de", "AT": "de", "FR": "fr", "ES": "es", "IT": "it", "PL": "pl", "NL": "nl", "BR": "pt",
                 "PT": "pt", "TR": "tr", "JP": "ja", "CN": "zh", "KR": "ko", "CZ": "cs", "SE": "sv", "FI": "fi",
                 "MX": "es", "AR": "es", "IN": "en", "IE": "en", "NZ": "en", "RO": "ro", "HU": "hu", "GR": "el"}


def _private(ip: str) -> bool:
    import ipaddress

    try:
        a = ipaddress.ip_address(ip)
        return a.is_private or a.is_loopback or a.is_link_local
    except ValueError:
        return True


def build_report(fp: Dict[str, Any], os_name: str, proxy_ip: str, country: str, tz: str,
                 webrtc_blocked: bool) -> List[Dict[str, str]]:
    """Checks: list of {name, value, level (ok|warn|fail), note}."""
    rows: List[Dict[str, str]] = []

    def add(name: str, value: Any, level: str, note: str = "", fix: str = "", how: str = "") -> None:
        """fix: an action fp_fix() can apply; how: what the user can do about it."""
        rows.append({"name": name, "value": str(value if value is not None else "—")[:160], "level": level, "note": note,
                     "fix": fix if level != "ok" else "", "how": how if level != "ok" else ""})

    ip = fp.get("ip") or ""
    if not ip:
        add("IP в браузере", "не удалось узнать", "warn", "сайт проверки IP не ответил")
    elif proxy_ip and ip != proxy_ip:
        add("IP в браузере", ip, "fail", f"не совпадает с IP прокси {proxy_ip}",
            how="Прокси сменил IP после проверки (ротация) или трафик идёт мимо него. Проверьте прокси и запустите проверку ещё раз")
    else:
        add("IP в браузере", ip + (f" ({country})" if country else ""), "ok")

    leaks = [x for x in fp.get("webrtc") or [] if not _private(x) and x != ip]
    if fp.get("webrtc_off") or webrtc_blocked:
        add("WebRTC", "отключён", "ok", "некоторые сайты считают отключённый WebRTC подозрительным")
    elif leaks:
        add("WebRTC", ", ".join(leaks), "fail", "утечка: сайт видит другой IP", fix="webrtc",
            how="Подменять WebRTC адресом прокси, а если утечка останется, отключить WebRTC")
    else:
        add("WebRTC", ", ".join(fp.get("webrtc") or []) or "без внешних адресов", "ok")

    btz = fp.get("tz") or ""
    if tz and btz and btz != tz:
        add("Часовой пояс", btz, "fail", f"у IP прокси пояс {tz}", fix="timezone",
            how="Брать часовой пояс по IP прокси")
    else:
        add("Часовой пояс", btz, "ok" if btz else "warn")

    langs = fp.get("languages") or []
    want = _COUNTRY_LANG.get((country or "").upper())
    primary = (langs[0] if langs else fp.get("language") or "").split("-")[0].lower()
    if want and primary and primary != want and want not in [l.split("-")[0].lower() for l in langs[:3]]:
        add("Язык", ", ".join(langs), "warn", f"для страны {country} обычно {want}",
            fix=f"locale:{want}-{country.upper()}", how=f"Поставить язык {want}-{country.upper()}")
    else:
        add("Язык", ", ".join(langs) or fp.get("language"), "ok")

    ua = fp.get("ua") or ""
    need = _OS_UA.get(os_name, "")
    add("User-Agent", ua, "ok" if (not need or need in ua) else "fail",
        "" if (not need or need in ua) else f"ОС профиля {os_name}, а в UA другая", fix="regenerate",
        how="Создать отпечаток заново под ОС профиля")
    plat = fp.get("platform") or ""
    plat_ok = {"windows": "Win", "macos": "Mac", "linux": "Linux"}.get(os_name, "") in plat
    add("Платформа", plat, "ok" if plat_ok else "warn", fix="regenerate", how="Создать отпечаток заново под ОС профиля")

    add("webdriver", "true" if fp.get("webdriver") else "false", "fail" if fp.get("webdriver") else "ok",
        "сайт видит автоматизацию" if fp.get("webdriver") else "",
        how="Обновите приложение; если не помогло, напишите нам: признак автоматизации должен быть скрыт")

    sc = fp.get("screen") or [0, 0, 0, 0, 0]
    win = fp.get("window") or [0, 0, 0, 0]
    bad_screen = sc[0] and win[2] and (win[2] > sc[0] + 16 or win[3] > sc[1] + 16)
    add("Экран", f"{sc[0]}×{sc[1]}, окно {win[2]}×{win[3]}, DPR {fp.get('dpr')}", "warn" if bad_screen else "ok",
        "окно больше экрана" if bad_screen else "", how="Не растягивайте окно больше экрана профиля или выберите экран побольше")

    cores = fp.get("cores") or 0
    add("Процессор / память", f"{cores} ядер" + (f", {fp.get('memory')} ГБ" if fp.get("memory") else ""),
        "warn" if cores and (cores < 2 or cores > 32) else "ok")

    gl = fp.get("gl") or []
    gl_txt = " / ".join(x for x in gl if x) if gl else ""
    gl_bad = bool(gl_txt) and (("Apple" in gl_txt) != (os_name == "macos") and "Apple" in gl_txt)
    add("WebGL", gl_txt or "недоступен", "warn" if (not gl_txt or gl_bad or "SwiftShader" in gl_txt) else "ok",
        "видеокарта не похожа на ОС профиля" if gl_bad else ("программный рендер" if "SwiftShader" in gl_txt else ""),
        fix="regenerate" if gl_bad else "",
        how="Создать отпечаток заново" if gl_bad else "Включите аппаратное ускорение видеокарты или обновите драйвер")

    add("Canvas", fp.get("canvas") or "—", "ok" if fp.get("canvas") else "warn")
    fonts = fp.get("fonts") or []
    mac_fonts = {"Menlo", "Helvetica Neue", "San Francisco"} & set(fonts)
    win_fonts = {"Segoe UI", "Calibri", "Tahoma"} & set(fonts)
    font_bad = (os_name == "windows" and mac_fonts and not win_fonts) or (os_name == "macos" and win_fonts and not mac_fonts)
    add("Шрифты", ", ".join(fonts) or "—", "warn" if font_bad else "ok", "набор шрифтов от другой ОС" if font_bad else "",
        how="Движок Chrome/Edge показывает шрифты этого ПК: выберите в профиле ту же ОС, что у компьютера, или движок Camoufox")
    return rows


def score(rows: List[Dict[str, str]]) -> int:
    pen = sum(25 if r["level"] == "fail" else 6 if r["level"] == "warn" else 0 for r in rows)
    return max(0, 100 - pen)
