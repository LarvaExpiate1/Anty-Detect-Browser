"""2FA codes (TOTP, RFC 6238), the same as Google Authenticator shows.

The secret is the base32 key a site gives when 2FA is set up (or an otpauth:// link)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import struct
import time
from typing import Optional, Tuple
from urllib.parse import parse_qs, unquote, urlsplit

_ALGOS = {"SHA1": hashlib.sha1, "SHA256": hashlib.sha256, "SHA512": hashlib.sha512}


def parse(secret: str) -> Tuple[bytes, int, int, str]:
    """-> (key, digits, period, algorithm). Raises ValueError for a bad secret."""
    s = (secret or "").strip()
    digits, period, algo = 6, 30, "SHA1"
    if s.lower().startswith("otpauth://"):
        q = parse_qs(urlsplit(s).query)
        s = unquote((q.get("secret") or [""])[0])
        digits = int((q.get("digits") or ["6"])[0])
        period = int((q.get("period") or ["30"])[0])
        algo = (q.get("algorithm") or ["SHA1"])[0].upper()
    s = s.replace(" ", "").replace("-", "").upper()
    if not s or algo not in _ALGOS or digits not in (6, 7, 8) or not 10 <= period <= 120:
        raise ValueError("Неверный ключ 2FA")
    try:
        key = base64.b32decode(s + "=" * (-len(s) % 8))
    except Exception:  # noqa: BLE001
        raise ValueError("Ключ 2FA: нужен base32 (буквы A-Z и цифры 2-7) или ссылка otpauth://") from None
    if not key:
        raise ValueError("Неверный ключ 2FA")
    return key, digits, period, algo


def code(secret: str, at: Optional[float] = None) -> Tuple[str, int]:
    """-> (code, seconds until it changes)."""
    key, digits, period, algo = parse(secret)
    now = time.time() if at is None else at
    counter = int(now // period)
    mac = hmac.new(key, struct.pack(">Q", counter), _ALGOS[algo]).digest()
    off = mac[-1] & 0x0F
    num = (struct.unpack(">I", mac[off:off + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(num).zfill(digits), period - int(now % period)


def valid(secret: str) -> bool:
    try:
        parse(secret)
        return True
    except ValueError:
        return False
