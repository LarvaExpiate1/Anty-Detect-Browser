"""Secrets at rest and the optional app password.

Proxy strings (they carry logins and passwords) are encrypted on disk with Windows DPAPI:
the data can only be decrypted by the same Windows user on the same PC, so copying
the profiles folder to another machine does not reveal them. Profile export (.zip)
writes plain text on purpose: it is meant to be moved to another PC.
On other systems the values are stored as is.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import sys

PREFIX = "dpapi:"


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    _crypt32 = ctypes.windll.crypt32
    _kernel32 = ctypes.windll.kernel32
    _ENTROPY = b"AntyDetectBrowser.v1"

    def _blob(data: bytes):
        buf = ctypes.create_string_buffer(data, len(data))
        return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf  # keep buf alive

    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p

    def _call(fn, data: bytes) -> bytes:
        out = _Blob()
        (src, _b1), (ent, _b2) = _blob(data), _blob(_ENTROPY)
        if not fn(ctypes.byref(src), None, ctypes.byref(ent), None, None, 0x1, ctypes.byref(out)):  # CRYPTPROTECT_UI_FORBIDDEN
            raise OSError("DPAPI: ошибка шифрования")
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            _kernel32.LocalFree(out.pbData)

    def _protect(data: bytes) -> bytes:
        return _call(_crypt32.CryptProtectData, data)

    def _unprotect(data: bytes) -> bytes:
        return _call(_crypt32.CryptUnprotectData, data)

    AVAILABLE = True
else:  # pragma: no cover - not used outside Windows
    AVAILABLE = False


def protect(text: str) -> str:
    """Encrypt a secret for storage. Empty strings and non-Windows systems: unchanged."""
    if not text or not AVAILABLE or text.startswith(PREFIX):
        return text
    try:
        return PREFIX + base64.b64encode(_protect(text.encode("utf-8"))).decode("ascii")
    except Exception:  # noqa: BLE001  never lose data because encryption failed
        return text


def unprotect(text: str) -> str:
    if not text or not text.startswith(PREFIX):
        return text
    if not AVAILABLE:
        return ""
    try:
        return _unprotect(base64.b64decode(text[len(PREFIX):])).decode("utf-8")
    except Exception:  # noqa: BLE001  e.g. folder copied from another PC/user
        return ""


# ----------------------------------------------------------------- app password
_ITER = 200_000


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITER)
    return f"pbkdf2${_ITER}${salt.hex()}${dk.hex()}"


def check_password(password: str, stored: str) -> bool:
    try:
        _, it, salt, dk = stored.split("$")
        got = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(got.hex(), dk)
    except Exception:  # noqa: BLE001
        return False
