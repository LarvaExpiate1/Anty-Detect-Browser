"""Secrets at rest and the optional app password.

Proxy strings (they carry logins and passwords) are encrypted on disk with Windows DPAPI:
the data can only be decrypted by the same Windows user on the same PC, so copying
the profiles folder to another machine does not reveal them. Profile export (.zip)
writes plain text on purpose: it is meant to be moved to another PC.
On macOS and Linux a random per-user key outside the data folder plays the DPAPI role.

Master password encryption (optional, any OS): secrets are encrypted with AES-256-GCM under
a key derived from the app password (scrypt). Until the password is entered the values stay
sealed ("mk1:..."), are never decrypted and are written back unchanged, so nothing is lost.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import sys
from typing import Optional

PREFIX = "dpapi:"
MK_PREFIX = "mk1:"
_master: Optional[bytes] = None      # AES key while the master password is entered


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
else:
    # macOS / Linux: no DPAPI. Secrets are encrypted with AES-256-GCM under a random key kept in the
    # user's config folder (outside the data folder, readable only by this user), so a copy of the
    # data folder, a backup or a synced profile does not carry readable passwords.
    def _key_file():
        from pathlib import Path

        if os.environ.get("ANTY_KEY_FILE"):
            return Path(os.environ["ANTY_KEY_FILE"])
        if sys.platform == "darwin":
            base = Path.home() / "Library" / "Preferences" / "RRK Browser"   # the data lives in Application Support
        else:
            base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "rrk-browser"
        return base / "secret.key"

    _LOCAL_KEY: Optional[bytes] = None

    def _local_key() -> bytes:
        global _LOCAL_KEY
        if _LOCAL_KEY is None:
            f = _key_file()
            if f.exists() and len(f.read_bytes()) == 32:
                _LOCAL_KEY = f.read_bytes()
            else:
                f.parent.mkdir(parents=True, exist_ok=True)
                key = os.urandom(32)
                fd = os.open(str(f), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "wb") as fh:
                    fh.write(key)
                _LOCAL_KEY = key
        return _LOCAL_KEY

    def _protect(data: bytes) -> bytes:
        return encrypt_bytes(data, _local_key(), b"rrk-local")

    def _unprotect(data: bytes) -> bytes:
        return decrypt_bytes(data, _local_key(), b"rrk-local")

    try:
        import cryptography.hazmat.primitives.ciphers.aead  # noqa: F401

        AVAILABLE = True
    except ImportError:  # pragma: no cover
        AVAILABLE = False


# ----------------------------------------------------------------- master password key
def master_supported() -> bool:
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def derive_key(password: str, salt_hex: str) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt_hex), n=2 ** 14, r=8, p=1,
                          dklen=32, maxmem=64 * 1024 * 1024)


def new_salt() -> str:
    return os.urandom(16).hex()


def set_master(key: Optional[bytes]) -> None:
    global _master
    _master = key


def master_active() -> bool:
    return _master is not None


def sealed(text: str) -> bool:
    return bool(text) and text.startswith(MK_PREFIX)


def encrypt_bytes(data: bytes, key: bytes, aad: bytes = b"anty") -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    nonce = os.urandom(12)
    return nonce + AESGCM(key).encrypt(nonce, data, aad)


def decrypt_bytes(blob: bytes, key: bytes, aad: bytes = b"anty") -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    return AESGCM(key).decrypt(blob[:12], blob[12:], aad)


def protect(text: str) -> str:
    """Encrypt a secret for storage: master key if set, else DPAPI (Windows), else unchanged."""
    if not text or text.startswith((PREFIX, MK_PREFIX)):
        return text
    if _master is not None:
        return MK_PREFIX + base64.b64encode(encrypt_bytes(text.encode("utf-8"), _master)).decode("ascii")
    if not AVAILABLE:
        return text
    try:
        return PREFIX + base64.b64encode(_protect(text.encode("utf-8"))).decode("ascii")
    except Exception:  # noqa: BLE001  never lose data because encryption failed
        return text


def unprotect(text: str) -> str:
    if text and text.startswith(MK_PREFIX):
        if _master is None:
            return text          # sealed until the master password is entered
        try:
            return decrypt_bytes(base64.b64decode(text[len(MK_PREFIX):]), _master).decode("utf-8")
        except Exception:  # noqa: BLE001  wrong key: keep it sealed, never overwrite with ""
            return text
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
