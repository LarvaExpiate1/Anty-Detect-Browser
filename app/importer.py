"""Profiles from other antidetect browsers (Dolphin Anty, AdsPower, GoLogin, Multilogin, Octo...) and
from any table: CSV / TSV / XLSX / JSON. Columns are matched to profile fields by name; the user can
change the matching before the import. Nested JSON (Dolphin, GoLogin API exports) is flattened:
{"proxy": {"host": ..}} becomes the column "proxy.host"."""
from __future__ import annotations

import base64
import csv
import io
import json
import re
import zipfile
from typing import Any, Dict, List, Optional, Tuple
from xml.etree import ElementTree as ET

from . import cookies as cookies_mod
from . import totp
from .proxy import parse_proxy

MAX_ROWS = 5000

# target -> human name (the UI shows these)
TARGETS: Dict[str, str] = {
    "name": "Название", "notes": "Заметка", "tags": "Теги", "folder": "Папка", "status": "Статус",
    "login": "Логин", "password": "Пароль", "totp": "Ключ 2FA", "cookies": "Cookies",
    "proxy": "Прокси (строкой)", "proxy_type": "Прокси: тип", "proxy_host": "Прокси: хост",
    "proxy_port": "Прокси: порт", "proxy_user": "Прокси: логин", "proxy_pass": "Прокси: пароль",
    "change_ip_url": "Ссылка смены IP", "os": "ОС", "user_agent": "User-Agent (для ОС)",
    "start_url": "Стартовая страница",
}

# normalized column name -> target. Normalized: lower case, only letters and digits.
_ALIASES: Dict[str, Tuple[str, ...]] = {
    "name": ("name", "profilename", "profile", "title", "accountname", "имя", "название", "профиль",
             "nameprofile", "browsername", "displayname"),
    "notes": ("notes", "note", "remark", "remarks", "comment", "comments", "description", "заметка",
              "заметки", "комментарий", "notescontent", "notetext", "описание"),
    "tags": ("tags", "tag", "labels", "label", "теги", "тег", "метки", "tagsname"),
    "folder": ("group", "groupname", "folder", "foldername", "category", "папка", "группа"),
    "status": ("status", "statusname", "статус", "state"),
    "login": ("username", "login", "user", "email", "mail", "account", "accountlogin", "логин", "почта",
              "аккаунт", "accountusername"),
    "password": ("password", "pass", "pwd", "пароль", "accountpassword"),
    "totp": ("2fa", "fakey", "totp", "otp", "2fakey", "otpsecret", "secret", "twofactor", "2fasecret",
             "ключ2fa", "2фа", "authenticator"),
    "cookies": ("cookie", "cookies", "куки", "cookiesjson"),
    "proxy": ("proxy", "прокси", "proxyurl", "proxystring", "proxyfull"),
    "proxy_type": ("proxytype", "proxymode", "proxyprotocol", "protocol", "proxyscheme", "типпрокси"),
    "proxy_host": ("proxyhost", "proxyip", "host", "ip", "proxyaddress", "proxyserver", "хост"),
    "proxy_port": ("proxyport", "port", "порт"),
    "proxy_user": ("proxyuser", "proxyusername", "proxylogin", "proxyuserlogin", "логинпрокси"),
    "proxy_pass": ("proxypass", "proxypassword", "proxypwd", "парольпрокси"),
    "change_ip_url": ("changeipurl", "proxychangeipurl", "refreshurl", "proxyrefreshurl", "rotationurl",
                      "proxychangeip", "ipchangeurl", "proxyrotationurl", "ссылкасменыip"),
    "os": ("os", "platform", "ос", "system", "operatingsystem", "osname", "browseros", "platformname"),
    "user_agent": ("ua", "useragent", "navigatoruseragent", "fingerprintuseragent", "browseruseragent"),
    "start_url": ("starturl", "url", "urls", "tabs", "homepage", "startpage", "openurls", "website",
                  "стартоваястраница", "сайт"),
}
_LOOKUP = {alias: target for target, aliases in _ALIASES.items() for alias in aliases}


def norm_header(h: str) -> str:
    return re.sub(r"[^0-9a-zа-яё]+", "", str(h).lower())


# ---------------------------------------------------------------- reading
def _flatten(obj: Any, prefix: str = "", out: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    out = {} if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            _flatten(v, key, out)
    elif isinstance(obj, list):
        if obj and all(isinstance(x, (str, int, float)) for x in obj):
            out[prefix] = ", ".join(str(x) for x in obj)  # tags, urls
        elif obj:
            out[prefix] = json.dumps(obj, ensure_ascii=False)  # cookies array and the like
        else:
            out[prefix] = ""
    elif obj is None:
        out[prefix] = ""
    elif isinstance(obj, bool):
        out[prefix] = "true" if obj else "false"
    else:
        out[prefix] = str(obj)
    return out


def _from_json(text: str) -> List[Dict[str, str]]:
    data = json.loads(text)
    if isinstance(data, dict):
        for key in ("profiles", "data", "items", "list", "result", "browsers"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
            if isinstance(data.get(key), dict):  # {"data": {"list": [...]}} (AdsPower API)
                inner = data[key]
                lst = next((v for v in inner.values() if isinstance(v, list)), None)
                if lst is not None:
                    data = lst
                    break
        else:
            data = [data]
    if not isinstance(data, list):
        raise ValueError("В JSON нет списка профилей")
    return [_flatten(x) for x in data if isinstance(x, dict)]


def _from_csv(text: str) -> List[Dict[str, str]]:
    text = text.lstrip("﻿")
    sample = text[:5000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delim = dialect.delimiter
    except csv.Error:
        delim = max(",;\t|", key=sample.split("\n", 1)[0].count)
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    return _rows_to_dicts(rows)


def _rows_to_dicts(rows: List[List[str]]) -> List[Dict[str, str]]:
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    if not rows:
        return []
    head = [str(h).strip() or f"Колонка {i + 1}" for i, h in enumerate(rows[0])]
    seen: Dict[str, int] = {}
    for i, h in enumerate(head):  # duplicate names get a number
        if h in seen:
            seen[h] += 1
            head[i] = f"{h} ({seen[h]})"
        else:
            seen[h] = 1
    out = []
    for r in rows[1:]:
        out.append({h: str(r[i]).strip() if i < len(r) and r[i] is not None else "" for i, h in enumerate(head)})
    return out


_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def _col_index(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def _from_xlsx(data: bytes) -> List[Dict[str, str]]:
    """The first sheet of an .xlsx, without extra libraries."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        shared: List[str] = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", _NS):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{_NS['m']}}}t")))
        sheet = "xl/worksheets/sheet1.xml"
        if sheet not in names:
            sheets = sorted(n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
            if not sheets:
                raise ValueError("В файле Excel нет листов")
            sheet = sheets[0]
        root = ET.fromstring(z.read(sheet))
    rows: List[List[str]] = []
    for row in root.iter(f"{{{_NS['m']}}}row"):
        cells: Dict[int, str] = {}
        for c in row.findall("m:c", _NS):
            t = c.get("t", "n")
            v = c.find("m:v", _NS)
            if t == "s" and v is not None:
                val = shared[int(v.text)] if v.text and int(v.text) < len(shared) else ""
            elif t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter(f"{{{_NS['m']}}}t"))
            elif t == "b":
                val = "true" if v is not None and v.text == "1" else "false"
            else:
                val = v.text if v is not None and v.text else ""
                if re.fullmatch(r"-?\d+\.0", val):
                    val = val[:-2]  # Excel stores ports and ids as floats
            cells[_col_index(c.get("r", "A1"))] = val
        if cells:
            rows.append([cells.get(i, "") for i in range(max(cells) + 1)])
    return _rows_to_dicts(rows)


def read_table(filename: str, data: bytes) -> List[Dict[str, str]]:
    name = (filename or "").lower()
    if name.endswith((".xlsx", ".xlsm")) or data[:2] == b"PK":
        rows = _from_xlsx(data)
    else:
        text = data.decode("utf-8-sig", errors="replace") if not data.startswith(b"\xff\xfe") else data.decode("utf-16")
        stripped = text.lstrip()
        if name.endswith(".json") or stripped[:1] in ("[", "{"):
            rows = _from_json(stripped)
        else:
            rows = _from_csv(text)
    rows = [r for r in rows if any(v.strip() for v in r.values())]
    if not rows:
        raise ValueError("В файле не найдено ни одной строки с данными")
    if len(rows) > MAX_ROWS:
        raise ValueError(f"Слишком много строк: {len(rows)}, за раз можно до {MAX_ROWS}")
    return rows


def headers_of(rows: List[Dict[str, str]]) -> List[str]:
    seen: Dict[str, None] = {}
    for r in rows:
        for k in r:
            seen.setdefault(k, None)
    return list(seen)


# ---------------------------------------------------------------- matching
_PROXY_PARTS = {"type": "proxy_type", "mode": "proxy_type", "protocol": "proxy_type", "scheme": "proxy_type",
                "host": "proxy_host", "ip": "proxy_host", "server": "proxy_host", "port": "proxy_port",
                "username": "proxy_user", "login": "proxy_user", "user": "proxy_user",
                "password": "proxy_pass", "pass": "proxy_pass", "changeipurl": "change_ip_url",
                "changeiplink": "change_ip_url", "refreshurl": "change_ip_url"}
_NESTED = {("notes", "content"): "notes", ("notes", "text"): "notes", ("note", "content"): "notes",
           ("group", "name"): "folder", ("folder", "name"): "folder", ("status", "name"): "status",
           ("navigator", "useragent"): "user_agent", ("fingerprint", "useragent"): "user_agent",
           ("os", "name"): "os", ("account", "login"): "login", ("account", "username"): "login",
           ("account", "password"): "password", ("account", "2fa"): "totp",
           ("useragent", "value"): "user_agent", ("ua", "value"): "user_agent"}


def guess_target(header: str) -> str:
    parts = [norm_header(x) for x in str(header).split(".") if norm_header(x)]
    if not parts:
        return ""
    if len(parts) == 1:
        return _LOOKUP.get(parts[0], "")
    parent, last = parts[-2], parts[-1]
    if parent.startswith("proxy"):
        return _PROXY_PARTS.get(last, "")
    if (parent, last) in _NESTED:
        return _NESTED[(parent, last)]
    return _LOOKUP.get("".join(parts), "")  # "navigator.userAgent" -> "navigatoruseragent"


def guess_mapping(headers: List[str]) -> Dict[str, str]:
    """header -> target ("" = skip). One column per target: the first match wins."""
    out: Dict[str, str] = {}
    used = set()
    for h in headers:
        t = guess_target(h)
        if t and t not in used:
            out[h] = t
            used.add(t)
        else:
            out[h] = ""
    # "host, port, user, pass": plain user/pass right after the proxy port are the proxy's
    if "proxy_port" in used and "proxy_user" not in used:
        port_i = next(i for i, h in enumerate(headers) if out[h] == "proxy_port")
        for i in (port_i + 1, port_i + 2):
            if i < len(headers) and out[headers[i]] in ("login", "password"):
                out[headers[i]] = "proxy_user" if out[headers[i]] == "login" else "proxy_pass"
    return out


# ---------------------------------------------------------------- converting
_OS_WORDS = (("windows", ("win",)), ("macos", ("mac", "darwin", "osx", "apple")), ("linux", ("linux", "ubuntu", "x11")))


def guess_os(text: str) -> str:
    t = (text or "").lower()
    if not t or "android" in t or "iphone" in t or "ipad" in t:
        return ""
    for os_name, words in _OS_WORDS:
        if any(w in t for w in words):
            return os_name
    return ""


def _scheme(v: str) -> str:
    v = (v or "").strip().lower()
    if v in ("", "none", "direct", "noproxy", "no", "-"):
        return ""
    if "socks5" in v or v == "socks":
        return "socks5"
    if "socks4" in v:
        return "socks4"
    return "http"  # http, https, ssh-less variants


def _cookies(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw or raw in ("[]", "{}"):
        return ""
    if not raw.startswith(("[", "{")) and "\t" not in raw:
        try:
            raw = base64.b64decode(raw, validate=True).decode("utf-8")
        except Exception:  # noqa: BLE001
            pass
    cookies_mod.parse_cookies(raw)  # raises on garbage
    return raw


def convert_row(row: Dict[str, str], mapping: Dict[str, str], default_type: str = "http") -> Dict[str, Any]:
    """One source row -> profile data for Api._bulk_make (plus "fields" for custom fields).
    Raises ValueError with a short reason."""
    v: Dict[str, str] = {}
    custom: Dict[str, str] = {}
    for col, target in mapping.items():
        val = str(row.get(col, "") or "").strip()
        if not target or not val:
            continue
        if target.startswith("field:"):
            custom[target[6:]] = val[:500]
        elif target not in v:
            v[target] = val
    out: Dict[str, Any] = {}
    for k in ("name", "notes", "folder", "status", "login", "password", "change_ip_url", "start_url"):
        if v.get(k):
            out[k] = v[k]
    if "name" in out:
        out["name"] = out["name"][:80]
    if v.get("start_url"):
        out["start_url"] = re.split(r"[\s,;]+", v["start_url"])[0]
    if v.get("tags"):
        out["tags"] = [t.strip() for t in re.split(r"[,;|]+", v["tags"]) if t.strip()]
    if v.get("totp"):
        if not totp.valid(v["totp"]):
            raise ValueError("ключ 2FA не base32")
        out["totp"] = v["totp"]
    if v.get("cookies"):
        try:
            out["cookies"] = _cookies(v["cookies"])
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"cookies не разобраны: {str(exc)[:60]}") from None
    scheme = _scheme(v.get("proxy_type", "")) if v.get("proxy_type") else ""
    if v.get("proxy") and _scheme(v["proxy"]):
        try:
            out["proxy"] = parse_proxy(v["proxy"], scheme or default_type).url()
        except ValueError as exc:
            raise ValueError(f"прокси: {exc}") from None
    elif v.get("proxy_host") and v.get("proxy_port") and (scheme or "proxy_type" not in v):
        host = v["proxy_host"]
        line = f"{host}:{v['proxy_port']}"
        if v.get("proxy_user"):
            line += f":{v['proxy_user']}:{v.get('proxy_pass', '')}"
        try:
            out["proxy"] = parse_proxy(line, scheme or default_type).url()
        except ValueError as exc:
            raise ValueError(f"прокси: {exc}") from None
    os_name = guess_os(v.get("os", "")) or guess_os(v.get("user_agent", ""))
    if os_name:
        out["os"] = os_name
    if custom:
        out["fields"] = custom
    if not out.get("name"):
        out["name"] = (out.get("login") or "")[:80]
    return out


def convert(rows: List[Dict[str, str]], mapping: Dict[str, str], default_type: str = "http"
            ) -> Tuple[List[Dict[str, Any]], List[str]]:
    good, errors = [], []
    for n, row in enumerate(rows, 2):  # row 1 is the header in a table
        try:
            good.append(convert_row(row, mapping, default_type))
        except ValueError as exc:
            errors.append(f"строка {n}: {exc}")
    return good, errors
