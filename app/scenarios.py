"""Scenarios: automation without code. A scenario is a flat list of steps edited in the UI
(or recorded from what you do in a profile window), run in the profile's own thread.

Blocks are written flat, like in Dolphin / AdsPower:  repeat 3 ... end,  if_exists ... else ... end.
Text fields understand variables {login} {password} {totp} {name} {i} {random} {field:Name}
and spintax {a|b|c}. With "human" on, the mouse, typing and scrolling look like a person (human.py).
"""
from __future__ import annotations

import json
import random
import re
import string
import threading
import time
import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from . import human, paths, totp
from .sync import spin

STEP_TYPES: Dict[str, List[str]] = {   # type -> fields
    "goto": ["url"],
    "click": ["selector"],
    "type": ["selector", "text", "clear"],
    "press": ["key"],
    "select": ["selector", "value"],
    "wait": ["min", "max"],
    "wait_for": ["selector", "timeout"],
    "scroll": ["percent"],
    "new_tab": ["url"],
    "switch_tab": ["index"],
    "close_tab": [],
    "if_exists": ["selector"],
    "else": [],
    "repeat": ["times"],
    "end": [],
    "set_status": ["status"],
    "screenshot": [],
    "log": ["text"],
    "js": ["code"],
    "close": [],
}
BLOCK_OPEN = ("if_exists", "repeat")
_VAR = re.compile(r"\{(login|password|totp|name|i|random|random:\d+|field:[^{}|]+)\}")


class ScenarioError(Exception):
    pass


# ---------------------------------------------------------------- storage
def _dir():
    paths.SCENARIOS_DIR.mkdir(parents=True, exist_ok=True)
    return paths.SCENARIOS_DIR


def normalize(scn: Dict[str, Any]) -> Dict[str, Any]:
    steps = []
    for st in scn.get("steps") or []:
        t = st.get("type")
        if t not in STEP_TYPES:
            raise ValueError(f"Неизвестный шаг: {t}")
        clean = {"type": t}
        for f in STEP_TYPES[t]:
            v = st.get(f, "")
            if f == "clear":
                v = bool(v) if v != "" else True
            elif f in ("min", "max", "timeout", "percent", "times", "index"):
                try:
                    v = float(v) if f in ("min", "max", "timeout") else int(v)
                except (TypeError, ValueError):
                    v = {"min": 1.0, "max": 2.0, "timeout": 15.0, "percent": 100, "times": 1, "index": 1}[f]
            else:
                v = str(v)
            clean[f] = v
        steps.append(clean)
    out = {"id": str(scn.get("id") or uuid.uuid4().hex[:10]), "name": str(scn.get("name") or "").strip()[:80] or "Сценарий",
           "on_error": "skip" if scn.get("on_error") == "skip" else "stop", "steps": steps,
           "human": bool(scn.get("human", False)),
           "updated": datetime.now().isoformat(timespec="seconds")}
    build(out["steps"])  # checks that blocks are closed
    return out


def list_all() -> List[Dict[str, Any]]:
    out = []
    for f in sorted(_dir().glob("*.json")):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda s: s.get("name", "").lower())


def get(sid: str) -> Optional[Dict[str, Any]]:
    if not re.fullmatch(r"[0-9a-f]{4,32}", sid or ""):
        return None
    f = _dir() / f"{sid}.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save(scn: Dict[str, Any]) -> Dict[str, Any]:
    s = normalize(scn)
    (_dir() / f"{s['id']}.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    return s


def delete(sid: str) -> None:
    if get(sid):
        (_dir() / f"{sid}.json").unlink(missing_ok=True)


# ---------------------------------------------------------------- structure
def build(steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flat steps -> tree. Each node keeps its 1-based step number for error messages."""
    root: List[Dict[str, Any]] = []
    stack: List[Dict[str, Any]] = []
    cur = root
    for n, st in enumerate(steps, 1):
        t = st["type"]
        if t in BLOCK_OPEN:
            node = {**st, "n": n, "body": [], "else_body": [], "in_else": False}
            cur.append(node)
            stack.append(node)
            cur = node["body"]
        elif t == "else":
            if not stack or stack[-1]["type"] != "if_exists" or stack[-1]["in_else"]:
                raise ValueError(f"Шаг {n}: «иначе» без «если есть»")
            stack[-1]["in_else"] = True
            cur = stack[-1]["else_body"]
        elif t == "end":
            if not stack:
                raise ValueError(f"Шаг {n}: лишний «конец блока»")
            stack.pop()
            cur = (stack[-1]["else_body"] if stack[-1]["in_else"] else stack[-1]["body"]) if stack else root
        else:
            cur.append({**st, "n": n})
    if stack:
        raise ValueError(f"Шаг {stack[-1]['n']}: блок не закрыт, добавьте «конец блока»")
    return root


# ---------------------------------------------------------------- running
class Runner:
    def __init__(self, ctx, profile: Dict[str, Any], log: Callable[[str], None], stop: threading.Event,
                 set_status: Optional[Callable[[str], None]] = None, on_error: str = "stop",
                 human_mode: bool = False):
        self.ctx, self.profile, self.log, self.stop = ctx, profile, log, stop
        self.set_status = set_status or (lambda _s: None)
        self.on_error = on_error
        self.page = ctx.pages[-1] if ctx.pages else ctx.new_page()
        self.seed = uuid.uuid4().hex
        self.i = 0
        self.closed = False
        self.human = human.Driver(self.page) if human_mode else None

    @property
    def page(self):
        return self._page

    @page.setter
    def page(self, value) -> None:
        self._page = value
        if getattr(self, "human", None):
            self.human.page = value

    # text with variables and spintax
    def text(self, s: str) -> str:
        def var(m: "re.Match[str]") -> str:
            k = m.group(1)
            if k == "totp":
                secret = self.profile.get("totp_secret") or ""
                return totp.code(secret)[0] if secret else ""
            if k.startswith("field:"):  # custom field by its name: {field:Баланс}
                fields = {n.lower(): v for n, v in (self.profile.get("fields") or {}).items()}
                return str(fields.get(k[6:].strip().lower(), ""))
            if k == "i":
                return str(self.i)
            if k.startswith("random"):
                n = int(k.split(":")[1]) if ":" in k else 8
                return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))
            return str(self.profile.get(k) or "")

        return spin(_VAR.sub(var, s or ""), self.seed + str(time.time_ns()))

    def run(self, steps: List[Dict[str, Any]]) -> int:
        tree = build(steps)
        done = self._nodes(tree)
        return done

    def _nodes(self, nodes: List[Dict[str, Any]]) -> int:
        done = 0
        for node in nodes:
            if self.stop.is_set() or self.closed:
                break
            try:
                done += self._node(node)
            except ScenarioError:
                raise
            except Exception as exc:  # noqa: BLE001
                msg = f"шаг {node['n']} ({node['type']}): {str(exc).splitlines()[0][:150]}"
                if self.on_error == "skip":
                    self.log("пропущен " + msg)
                    continue
                raise ScenarioError(msg) from None
        return done

    def _locator(self, selector: str, timeout: float = 15):
        loc = self.page.locator(self.text(selector)).first
        loc.wait_for(state="visible", timeout=timeout * 1000)
        return loc

    def _human_click(self, loc) -> None:
        if self.human:
            self.human.click(loc)
            return
        loc.scroll_into_view_if_needed(timeout=5000)
        box = loc.bounding_box()
        if not box:
            loc.click()
            return
        x = box["x"] + box["width"] * random.uniform(0.3, 0.7)
        y = box["y"] + box["height"] * random.uniform(0.3, 0.7)
        self.page.mouse.move(x, y, steps=random.randint(6, 16))
        self.page.mouse.click(x, y, delay=random.randint(40, 120))

    def _node(self, st: Dict[str, Any]) -> int:
        t, p = st["type"], self.page
        if self.human and t not in ("else", "end", "wait", "log", "set_status", "repeat", "if_exists"):
            self.human.think()
        if t == "goto":
            p.goto(self.text(st["url"]), wait_until="domcontentloaded", timeout=60000)
        elif t == "click":
            self._human_click(self._locator(st["selector"]))
        elif t == "type":
            loc = self._locator(st["selector"])
            self._human_click(loc)
            if st.get("clear", True):
                if self.human:  # select all and type over it, like a person
                    p.keyboard.press("Control+A")
                    p.keyboard.press("Backspace")
                else:
                    loc.fill("")
            if self.human:
                self.human.type(self.text(st["text"]))
            else:
                p.keyboard.type(self.text(st["text"]), delay=random.randint(45, 110))
        elif t == "press":
            p.keyboard.press(st["key"])
        elif t == "select":
            self._locator(st["selector"]).select_option(self.text(st["value"]))
        elif t == "wait":
            lo, hi = sorted((max(0.0, st["min"]), max(0.0, st["max"])))
            end = time.monotonic() + random.uniform(lo, hi)
            while time.monotonic() < end and not self.stop.is_set():
                p.wait_for_timeout(min(500, max(1, (end - time.monotonic()) * 1000)))
        elif t == "wait_for":
            self._locator(st["selector"], timeout=st["timeout"])
        elif t == "scroll" and self.human:
            self.human.scroll_to(max(0, min(100, st["percent"])) / 100)
        elif t == "scroll":
            p.evaluate("(r) => { const d = document.scrollingElement || document.documentElement;"
                       " window.scrollTo({top: r * (d.scrollHeight - innerHeight), behavior: 'smooth'}); }",
                       max(0, min(100, st["percent"])) / 100)
            p.wait_for_timeout(random.randint(600, 1200))
        elif t == "new_tab":
            self.page = self.ctx.new_page()
            if st["url"]:
                self.page.goto(self.text(st["url"]), wait_until="domcontentloaded", timeout=60000)
        elif t == "switch_tab":
            pages = self.ctx.pages
            if not 1 <= st["index"] <= len(pages):
                raise ValueError(f"нет вкладки {st['index']}, открыто {len(pages)}")
            self.page = pages[st["index"] - 1]
            self.page.bring_to_front()
        elif t == "close_tab":
            if len(self.ctx.pages) > 1:
                p.close()
                self.page = self.ctx.pages[-1]
        elif t == "if_exists":
            try:
                found = self.page.locator(self.text(st["selector"])).first.is_visible()
            except Exception:  # noqa: BLE001
                found = False
            return self._nodes(st["body"] if found else st["else_body"])
        elif t == "repeat":
            n = 0
            for k in range(max(0, st["times"])):
                if self.stop.is_set():
                    break
                self.i = k + 1
                n += self._nodes(st["body"])
            return n
        elif t == "set_status":
            self.set_status(st["status"])
        elif t == "screenshot":
            paths.SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
            name = re.sub(r"[^\w-]+", "_", str(self.profile.get("name") or "profile"))[:40]
            f = paths.SCREENSHOTS_DIR / f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            p.screenshot(path=str(f))
            self.log(f"скриншот: {f.name}")
        elif t == "log":
            self.log(self.text(st["text"]))
        elif t == "js":
            res = p.evaluate(st["code"])
            if res is not None:
                self.log(f"js: {str(res)[:120]}")
        elif t == "close":
            self.closed = True
        return 1


# ---------------------------------------------------------------- recording -> steps
def events_to_steps(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Events from sync.Leader (with "ts" added) -> scenario steps.
    Typing in one field becomes one "type" step; pauses over 2 s become "wait" steps."""
    steps: List[Dict[str, Any]] = []
    tab, last_ts = 0, None
    for ev in events:
        ts = ev.get("ts")
        if last_ts is not None and ts is not None and ts - last_ts > 2:
            gap = round(ts - last_ts, 1)
            steps.append({"type": "wait", "min": max(1.0, round(gap * 0.8, 1)), "max": round(gap * 1.2, 1)})
        last_ts = ts if ts is not None else last_ts
        t = ev["t"]
        if t in ("click", "input", "select", "key", "scroll", "nav") and ev.get("i", 0) != tab:
            tab = ev.get("i", 0)
            steps.append({"type": "switch_tab", "index": tab + 1})
        if t == "click" and ev.get("sel"):
            steps.append({"type": "click", "selector": ev["sel"]})
        elif t == "input" and ev.get("sel"):
            prev = steps[-1] if steps else None
            if prev and prev["type"] == "type" and prev["selector"] == ev["sel"]:
                prev["text"] = ev.get("value", "")
            else:
                if prev and prev["type"] == "click" and prev["selector"] == ev["sel"]:
                    steps.pop()  # "type" clicks the field itself
                steps.append({"type": "type", "selector": ev["sel"], "text": ev.get("value", ""), "clear": True})
        elif t == "select" and ev.get("sel"):
            steps.append({"type": "select", "selector": ev["sel"], "value": (ev.get("values") or [""])[0]})
        elif t == "key":
            steps.append({"type": "press", "key": ev["key"]})
        elif t == "scroll" and not ev.get("sel"):
            pct = int(round(ev.get("y", 0) * 100))
            if steps and steps[-1]["type"] == "scroll":
                steps[-1]["percent"] = pct
            else:
                steps.append({"type": "scroll", "percent": pct})
        elif t == "nav" and not ev.get("from"):  # click-caused navigation replays through the click
            steps.append({"type": "goto", "url": ev["url"]})
        elif t == "newtab":
            steps.append({"type": "new_tab", "url": ev.get("url", "")})
            tab = len([s for s in steps if s["type"] == "new_tab"])
        elif t == "closetab":
            steps.append({"type": "close_tab"})
    return steps
