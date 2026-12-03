"""Telegram bot: notifications (crashes, dead proxies, scheduled tasks, scenarios) and remote control.

The bot uses long polling (getUpdates), so nothing has to be reachable from the internet.
A chat is bound by sending "/start <code>" with the code shown in the settings; every other
chat is ignored.
"""
from __future__ import annotations

import threading
import traceback
from typing import Any, Callable, Dict, List, Optional

import requests

API = "https://api.telegram.org/bot{token}/{method}"

HELP = ("Команды:\n"
        "/list: запущенные профили\n"
        "/find <текст>: найти профиль\n"
        "/run <имя или номер>: запустить\n"
        "/stop <имя или номер>: остановить\n"
        "/stopall: остановить все\n"
        "/shot <имя или номер>: скриншот окна\n"
        "/ip <имя или номер>: проверить IP прокси\n"
        "/scn <сценарий> | <профиль>: выполнить сценарий")


class Bot:
    def __init__(self, settings, handler: Callable[[str, str], Any]):
        """handler(command, argument) -> str reply, or bytes (a JPEG photo), or (bytes, caption)."""
        self._settings = settings
        self._handler = handler
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._offset = 0
        self.error = ""
        self.username = ""

    # ---- settings
    @property
    def token(self) -> str:
        return (self._settings.get("tg_token") or "").strip()

    @property
    def chat(self) -> str:
        return str(self._settings.get("tg_chat") or "")

    @property
    def enabled(self) -> bool:
        return bool(self._settings.get("tg_enabled") and self.token)

    def _call(self, method: str, http_timeout: float = 15, files=None, **params: Any) -> Any:
        r = requests.post(API.format(token=self.token, method=method), data=params if files else None,
                          json=None if files else params, files=files, timeout=http_timeout)
        d = r.json()
        if not d.get("ok"):
            raise RuntimeError(d.get("description") or f"HTTP {r.status_code}")
        return d["result"]

    def _clean(self, exc: Exception) -> str:
        """Error text without the bot token (it is part of every request URL)."""
        if isinstance(exc, requests.ConnectionError):
            return "нет связи с api.telegram.org"
        if isinstance(exc, requests.Timeout):
            return "api.telegram.org не ответил"
        text = str(exc)
        return (text.replace(self.token, "***") if self.token else text)[:200]

    # ---- lifecycle
    def restart(self) -> None:
        self.stop()
        if not self.enabled:
            return
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, args=(self._stop,), daemon=True, name="telegram")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def status(self) -> Dict[str, Any]:
        alive = bool(self._thread and self._thread.is_alive() and not self._stop.is_set())
        return {"running": alive, "error": self.error, "username": self.username, "bound": bool(self.chat)}

    def _loop(self, stop: threading.Event) -> None:
        backoff = 2
        try:
            self.username = self._call("getMe").get("username", "")
            self.error = ""
        except Exception as exc:  # noqa: BLE001
            self.error = f"Не удалось подключиться: {self._clean(exc)}"
        while not stop.is_set():
            try:
                ups = self._call("getUpdates", http_timeout=40, offset=self._offset, timeout=25)
                self.error = ""
                backoff = 2
                for u in ups:
                    self._offset = u["update_id"] + 1
                    if stop.is_set():
                        return
                    self._handle(u)
            except Exception as exc:  # noqa: BLE001
                self.error = self._clean(exc)
                stop.wait(backoff)
                backoff = min(backoff * 2, 60)

    # ---- incoming
    def _handle(self, upd: Dict[str, Any]) -> None:
        msg = upd.get("message") or {}
        chat = str((msg.get("chat") or {}).get("id") or "")
        text = (msg.get("text") or "").strip()
        if not chat or not text.startswith("/"):
            return
        cmd, _, arg = text.partition(" ")
        cmd = cmd.split("@")[0].lower()
        if cmd == "/start":
            code = (self._settings.get("tg_code") or "").strip()
            if arg.strip() and code and arg.strip() == code:
                self._settings.update(tg_chat=chat, tg_code="")
                self.send("Чат привязан. Сюда будут приходить уведомления.\n\n" + HELP, chat=chat)
            elif chat == self.chat:
                self.send(HELP, chat=chat)
            return
        if chat != self.chat:
            return  # only the bound chat may control the app
        if cmd == "/help":
            self.send(HELP)
            return
        try:
            res = self._handler(cmd.lstrip("/"), arg.strip())
        except ValueError as exc:  # a hint for the user, not a failure
            res = str(exc)
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            res = f"Ошибка: {exc}"
        if isinstance(res, tuple):
            self.photo(res[0], res[1])
        elif isinstance(res, (bytes, bytearray)):
            self.photo(bytes(res))
        elif res:
            self.send(str(res))

    # ---- outgoing
    def send(self, text: str, chat: str = "") -> bool:
        chat = chat or self.chat
        if not (self.token and chat):
            return False
        try:
            for i in range(0, len(text), 4000):
                self._call("sendMessage", chat_id=chat, text=text[i:i + 4000], disable_web_page_preview=True)
            return True
        except Exception as exc:  # noqa: BLE001
            self.error = self._clean(exc)
            return False

    def photo(self, data: bytes, caption: str = "") -> bool:
        if not (self.token and self.chat):
            return False
        try:
            self._call("sendPhoto", http_timeout=60, files={"photo": ("shot.jpg", data, "image/jpeg")},
                       chat_id=self.chat, caption=caption[:1000])
            return True
        except Exception as exc:  # noqa: BLE001
            self.error = self._clean(exc)
            return False

    def notify(self, kind: str, text: str) -> None:
        """Fire-and-forget notification if this kind is switched on."""
        if not (self.enabled and self.chat) or kind not in (self._settings.get("tg_notify") or []):
            return
        threading.Thread(target=self.send, args=(text,), daemon=True).start()


def pick(profiles: List[Any], arg: str) -> List[Any]:
    """Profiles by their number (#12 or 12), exact name, or name substring."""
    arg = (arg or "").strip().lstrip("#№")
    if not arg:
        return []
    if arg.isdigit():
        return [p for p in profiles if getattr(p, "num", 0) == int(arg)]
    low = arg.lower()
    exact = [p for p in profiles if p.name.lower() == low]
    return exact or [p for p in profiles if low in p.name.lower() or low == (p.login or "").lower()]

