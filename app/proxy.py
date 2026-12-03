"""Proxy parsing, checking and a local bridge for authenticated SOCKS5.

Firefox/Playwright can't log in to a SOCKS5 proxy with a username and password,
so for those we start a tiny local HTTP proxy on 127.0.0.1 that forwards every
connection through the upstream SOCKS5 (with auth and remote DNS: no DNS leak).
"""
from __future__ import annotations

import asyncio
import ipaddress
import socket
import struct
import threading
from dataclasses import dataclass
from typing import Dict, Optional, Tuple
from urllib.parse import quote, unquote, urlsplit

import requests

SCHEMES = ("http", "https", "socks5", "socks5h", "socks4")


@dataclass
class ProxyInfo:
    scheme: str
    host: str
    port: int
    username: str = ""
    password: str = ""

    @property
    def has_auth(self) -> bool:
        return bool(self.username)

    def url(self, scheme: Optional[str] = None) -> str:
        auth = ""
        if self.username:
            auth = quote(self.username, safe="") + ":" + quote(self.password, safe="") + "@"
        return f"{scheme or self.scheme}://{auth}{self.host}:{self.port}"

    def display(self) -> str:
        return f"{self.scheme}://{self.host}:{self.port}" + (" 🔑" if self.username else "")

    def for_requests(self) -> Dict[str, str]:
        # socks5h = DNS resolved on the proxy side
        scheme = "socks5h" if self.scheme in ("socks5", "socks5h") else self.scheme
        u = self.url(scheme)
        return {"http": u, "https": u}


def parse_proxy(text: str, default_scheme: str = "http") -> Optional[ProxyInfo]:
    """Accepts:
    scheme://user:pass@host:port   host:port   host:port:user:pass
    user:pass@host:port            user:pass:host:port
    """
    s = (text or "").strip()
    if not s:
        return None
    if "://" in s:
        u = urlsplit(s)
        scheme = u.scheme.lower()
        if scheme not in SCHEMES:
            raise ValueError(f"Неизвестный тип прокси: {scheme}")
        if not u.hostname or not u.port:
            raise ValueError("Нужно указать хост и порт")
        return ProxyInfo("socks5" if scheme == "socks5h" else scheme, u.hostname, u.port,
                         unquote(u.username or ""), unquote(u.password or ""))
    if "@" in s:
        auth, hostport = s.rsplit("@", 1)
        user, _, pwd = auth.partition(":")
        host, _, port = hostport.rpartition(":")
        return ProxyInfo(default_scheme, host, _port(port), user, pwd)
    parts = s.split(":")
    if len(parts) == 2:
        return ProxyInfo(default_scheme, parts[0], _port(parts[1]))
    if len(parts) == 4:
        if parts[1].isdigit():   # host:port:user:pass
            return ProxyInfo(default_scheme, parts[0], _port(parts[1]), parts[2], parts[3])
        if parts[3].isdigit():   # user:pass:host:port
            return ProxyInfo(default_scheme, parts[2], _port(parts[3]), parts[0], parts[1])
    raise ValueError(f"Не удалось разобрать прокси: {s}")


def _port(p: str) -> int:
    if not p.isdigit() or not 0 < int(p) < 65536:
        raise ValueError(f"Неверный порт: {p}")
    return int(p)


# --------------------------------------------------------------------- checking
IP_URLS = ("https://api.ipify.org", "https://checkip.amazonaws.com", "https://icanhazip.com")


def exit_ip(proxy: Optional[ProxyInfo], timeout: float = 12, attempts: int = len(IP_URLS)) -> str:
    last = None
    for url in IP_URLS[:attempts]:
        try:
            r = requests.get(url, proxies=proxy.for_requests() if proxy else None, timeout=timeout)
            r.raise_for_status()
            ip = r.text.strip()
            ipaddress.ip_address(ip)
            return ip
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise ConnectionError(f"Прокси не отвечает: {last}")


def check_proxy(proxy: Optional[ProxyInfo], timeout: float = 12) -> Tuple[str, str, str]:
    """Returns (ip, country_code, timezone). Geo is looked up in the local GeoIP DB."""
    ip = exit_ip(proxy, timeout, attempts=2 if timeout < 12 else len(IP_URLS))
    country, tz = "", ""
    try:
        from .setup import import_camoufox

        import_camoufox()
        from camoufox.geolocation import get_geolocation

        geo = get_geolocation(ip)
        country = getattr(geo.locale, "region", "") or ""
        tz = geo.timezone or ""
    except Exception:  # noqa: BLE001  (geo is optional)
        pass
    return ip, country, tz


# ------------------------------------------------------------- SOCKS5 bridge
class Socks5Bridge:
    """Local HTTP proxy (127.0.0.1:<random>) -> upstream SOCKS5 with user/pass."""

    def __init__(self, upstream: ProxyInfo):
        self.up = upstream
        self.port = 0
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._server: Optional[asyncio.base_events.Server] = None
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> int:
        self._thread.start()
        self._ready.wait(10)
        if not self.port:
            raise RuntimeError("Не удалось запустить локальный мост для SOCKS5")
        return self.port

    def stop(self) -> None:
        if self._loop and self._server:
            self._loop.call_soon_threadsafe(self._server.close)
            self._loop.call_soon_threadsafe(self._loop.stop)

    def _run(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._server = self._loop.run_until_complete(
            asyncio.start_server(self._handle, "127.0.0.1", 0))
        self.port = self._server.sockets[0].getsockname()[1]
        self._ready.set()
        try:
            self._loop.run_forever()
        finally:
            self._loop.close()

    async def _socks_connect(self, host: str, port: int):
        r, w = await asyncio.wait_for(asyncio.open_connection(self.up.host, self.up.port), 20)
        w.write(b"\x05\x02\x00\x02" if self.up.has_auth else b"\x05\x01\x00")
        await w.drain()
        ver, method = await r.readexactly(2)
        if method == 0x02:
            u, p = self.up.username.encode(), self.up.password.encode()
            w.write(b"\x01" + bytes([len(u)]) + u + bytes([len(p)]) + p)
            await w.drain()
            if (await r.readexactly(2))[1] != 0:
                raise ConnectionError("SOCKS5: неверный логин/пароль")
        elif method != 0x00:
            raise ConnectionError("SOCKS5: метод авторизации не поддерживается")
        h = host.encode("idna")
        w.write(b"\x05\x01\x00\x03" + bytes([len(h)]) + h + struct.pack(">H", port))
        await w.drain()
        head = await r.readexactly(4)
        if head[1] != 0:
            raise ConnectionError(f"SOCKS5: ошибка подключения, код {head[1]}")
        atyp = head[3]
        if atyp == 1:
            await r.readexactly(4 + 2)
        elif atyp == 4:
            await r.readexactly(16 + 2)
        else:
            await r.readexactly((await r.readexactly(1))[0] + 2)
        return r, w

    async def _handle(self, cr: asyncio.StreamReader, cw: asyncio.StreamWriter) -> None:
        uw = None
        try:
            head = await cr.readuntil(b"\r\n\r\n")
            first, _, rest = head.partition(b"\r\n")
            method, target, version = first.decode("latin-1").split(" ", 2)
            if method.upper() == "CONNECT":
                host, _, port = target.rpartition(":")
                ur, uw = await self._socks_connect(host.strip("[]"), int(port))
                cw.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
                await cw.drain()
            else:  # plain http: GET http://host/path HTTP/1.1
                u = urlsplit(target)
                ur, uw = await self._socks_connect(u.hostname, u.port or 80)
                path = (u.path or "/") + (("?" + u.query) if u.query else "")
                lines = [l for l in rest.split(b"\r\n") if l and not l.lower().startswith(b"proxy-")]
                uw.write(f"{method} {path} {version}\r\n".encode("latin-1")
                         + b"\r\n".join(lines) + b"\r\n\r\n")
                await uw.drain()
            await asyncio.gather(_pipe(cr, uw), _pipe(ur, cw))
        except Exception:  # noqa: BLE001
            try:
                cw.write(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
            except Exception:  # noqa: BLE001
                pass
        finally:
            for w in (cw, uw):
                if w:
                    try:
                        w.close()
                    except Exception:  # noqa: BLE001
                        pass


async def _pipe(r: asyncio.StreamReader, w: asyncio.StreamWriter) -> None:
    try:
        while data := await r.read(65536):
            w.write(data)
            await w.drain()
    except Exception:  # noqa: BLE001
        pass
    finally:
        try:
            w.write_eof()
        except Exception:  # noqa: BLE001
            pass
