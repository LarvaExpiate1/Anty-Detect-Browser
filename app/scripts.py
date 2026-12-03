"""User automation scripts: <data>/scripts/*.py, run inside a launched profile.

A script is a normal Python file with a function

    def run(page, context, profile, log):
        page.goto("https://example.com")
        log("готово")

Every argument is optional: declare only what you need. `page` and `context` are
Playwright sync objects (https://playwright.dev/python/docs/api/class-page),
`profile` is a dict with the profile settings and account data: profile["login"],
profile["password"], profile["totp"]() returns the current 2FA code (None without a key).
`log(text)` shows text in the status column.
The script runs in the profile's own thread, so it may block as long as it needs.
"""
from __future__ import annotations

import importlib.util
import inspect
import re
from pathlib import Path
from typing import Any, Callable, Dict, List

from . import paths

EXAMPLE_NAME = "example_open_sites.py"
EXAMPLE = '''"""Пример скрипта. Скрипты лежат в папке scripts и запускаются внутри профиля.

Функция run может принимать любые из аргументов: page, context, profile, log.
page и context: объекты Playwright (https://playwright.dev/python/docs/api/class-page).
"""
import time


def run(page, context, log):
    for url in ["https://example.com", "https://browserleaks.com/ip"]:
        log(f"открываю {url}")
        p = context.new_page()
        p.goto(url, wait_until="domcontentloaded", timeout=45000)
        time.sleep(2)
    log(f"готово, вкладок: {len(context.pages)}")
'''


def ensure_example() -> None:
    if not any(paths.SCRIPTS_DIR.glob("*.py")):
        (paths.SCRIPTS_DIR / EXAMPLE_NAME).write_text(EXAMPLE, encoding="utf-8")


def _path(name: str) -> Path:
    if not re.fullmatch(r"[\w\- .]+\.py", name or "") or name.startswith("."):
        raise ValueError(f"Неверное имя скрипта: {name}")
    p = paths.SCRIPTS_DIR / name
    if not p.is_file():
        raise FileNotFoundError(f"Скрипт не найден: {name}")
    return p


def list_scripts() -> List[Dict[str, Any]]:
    ensure_example()
    out = []
    for f in sorted(paths.SCRIPTS_DIR.glob("*.py"), key=lambda x: x.name.lower()):
        doc = ""
        try:
            text = f.read_text(encoding="utf-8")
            m = re.match(r'\s*(?:"""|\'\'\')(.*?)(?:"""|\'\'\')', text, re.S)
            doc = (m.group(1).strip().splitlines() or [""])[0] if m else ""
        except OSError:
            pass
        out.append({"name": f.name, "description": doc[:200]})
    return out


def run_script(name: str, page: Any, context: Any, profile: Dict[str, Any], log: Callable[[str], None]) -> Any:
    path = _path(name)
    spec = importlib.util.spec_from_file_location(f"anty_script_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    fn = getattr(mod, "run", None)
    if not callable(fn):
        raise ValueError(f"В {name} нет функции run(...)")
    available = {"page": page, "context": context, "profile": profile, "log": log}
    params = inspect.signature(fn).parameters
    if any(p.kind == p.VAR_KEYWORD for p in params.values()):
        return fn(**available)
    return fn(**{k: v for k, v in available.items() if k in params})
