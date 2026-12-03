"""Synchronizer: what you do in the leader profile is repeated in the follower profiles.

Leader side: a small script (installed by polling, so it lives in Camoufox's isolated world and
leaves no globals on the page) records trusted clicks, typing, selects, special keys and scrolls.
The leader's session thread polls it about every 100 ms and also watches tabs and address-bar
navigation. Follower side: each event is replayed with real Playwright input (mouse moves and
clicks, keyboard typing), found by a CSS path first and by relative position as a fallback, so
windows of different sizes still hit the right element.

Navigation and new tabs caused by a click are left to the follower's own click; a follower that is
still on the old page a few seconds later is sent there. Navigation with no click or key just
before (address bar, bookmarks, back/forward) is sent right away.
"""
from __future__ import annotations

import random
import re
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

Sink = Callable[[Dict[str, Any]], None]

INTERACTION_GAP = 2.5   # s: a URL change this soon after a click/key is the page's own doing
NAV_SETTLE = 0.6        # s: wait out redirect chains before sending a navigation
SOFT_NAV_DELAY = 3.0    # s: after a click-caused navigation, followers still on the old page catch up

CAPTURE_JS = r"""() => {
  const w = window;
  if (w.top !== w) return null;
  let s = w.__adsSync;
  if (!s) {
    s = { q: [], pend: null, timer: 0, stimer: 0, starget: null };
    Object.defineProperty(w, "__adsSync", { value: s, enumerable: false });
    const push = (e) => { s.q.push(e); if (s.q.length > 500) s.q.shift(); };
    const sel = (el) => {
      if (!el || el.nodeType !== 1) return null;
      const parts = [];
      while (el && el.nodeType === 1 && el !== document.documentElement) {
        if (el.id && /^[A-Za-z][\w-]*$/.test(el.id) && document.querySelectorAll("#" + el.id).length === 1) {
          parts.unshift("#" + el.id); break;
        }
        let i = 1, x = el;
        while ((x = x.previousElementSibling)) if (x.tagName === el.tagName) i++;
        parts.unshift(el.tagName.toLowerCase() + ":nth-of-type(" + i + ")");
        el = el.parentElement;
      }
      return parts.join(" > ");
    };
    const editable = (el) => !!el && (el.isContentEditable || el.tagName === "TEXTAREA" ||
      (el.tagName === "INPUT" && !/^(checkbox|radio|file|range|color|submit|button|image|reset|hidden)$/i.test(el.type)));
    const flush = () => { clearTimeout(s.timer); if (s.pend) { push(s.pend); s.pend = null; } };
    const ratio = (pos, size, view) => (size - view > 0 ? pos / (size - view) : 0);
    document.addEventListener("input", (e) => {
      const el = e.target;
      if (!e.isTrusted || !editable(el)) return;
      const k = sel(el);
      if (!k) return;
      if (s.pend && s.pend.sel !== k) flush();
      s.pend = { t: "input", sel: k, value: el.isContentEditable ? el.innerText : el.value };
      clearTimeout(s.timer); s.timer = setTimeout(flush, 300);
    }, true);
    document.addEventListener("change", (e) => {
      const el = e.target;
      if (el.tagName !== "SELECT") return;
      flush();
      push({ t: "select", sel: sel(el), values: [...el.selectedOptions].map((o) => o.value) });
    }, true);
    document.addEventListener("click", (e) => {
      const el = e.target;
      if (!e.isTrusted || e.detail === 0 || !el || el.nodeType !== 1) return;  // detail 0: keyboard "click"
      if (el.closest("select, option")) return;
      flush();
      const r = el.getBoundingClientRect();
      push({ t: "click", sel: sel(el), button: ["left", "middle", "right"][e.button] || "left",
             rx: r.width ? (e.clientX - r.left) / r.width : 0.5, ry: r.height ? (e.clientY - r.top) / r.height : 0.5,
             vx: e.clientX / w.innerWidth, vy: e.clientY / w.innerHeight });
    }, true);
    document.addEventListener("keydown", (e) => {
      if (!e.isTrusted) return;
      const el = e.target, ed = editable(el);
      const keys = ed ? /^(Enter|Tab|Escape)$/ : /^(Enter|Tab|Escape|ArrowUp|ArrowDown|ArrowLeft|ArrowRight|PageUp|PageDown|Home|End)$/;
      if (!keys.test(e.key)) return;
      if (e.key === "Enter" && el && (el.tagName === "TEXTAREA" || el.isContentEditable)) return;  // newline: comes as input
      flush();
      push({ t: "key", key: (e.ctrlKey ? "Control+" : "") + (e.altKey ? "Alt+" : "") + (e.shiftKey ? "Shift+" : "") + e.key });
    }, true);
    document.addEventListener("scroll", (e) => {
      if (!e.isTrusted) return;
      s.starget = e.target;
      if (s.stimer) return;
      s.stimer = setTimeout(() => {
        s.stimer = 0;
        const t = s.starget, doc = t === document || t === document.documentElement || t === document.body;
        if (doc) {
          const d = document.scrollingElement || document.documentElement;
          push({ t: "scroll", sel: null, x: ratio(w.scrollX, d.scrollWidth, w.innerWidth), y: ratio(w.scrollY, d.scrollHeight, w.innerHeight) });
        } else if (t && t.nodeType === 1) {
          push({ t: "scroll", sel: sel(t), x: ratio(t.scrollLeft, t.scrollWidth, t.clientWidth), y: ratio(t.scrollTop, t.scrollHeight, t.clientHeight) });
        }
      }, 120);
    }, true);
  }
  const q = s.q.splice(0);
  return { q, href: location.href };
}"""

SCROLL_JS = """([sel, x, y]) => {
  const fit = (r, size, view) => Math.max(0, r * (size - view));
  if (!sel) {
    const d = document.scrollingElement || document.documentElement;
    window.scrollTo({ left: fit(x, d.scrollWidth, innerWidth), top: fit(y, d.scrollHeight, innerHeight), behavior: "instant" });
    return;
  }
  const el = document.querySelector(sel);
  if (el) el.scrollTo({ left: fit(x, el.scrollWidth, el.clientWidth), top: fit(y, el.scrollHeight, el.clientHeight), behavior: "instant" });
}"""

_INTERACTIONS = ("click", "key", "select", "input")
_SPIN = re.compile(r"\{([^{}]*\|[^{}]*)\}")


def spin(text: str, seed: str) -> str:
    """Spintax: "{Привет|Здравствуйте}, {друг|коллега}" -> one variant per follower.
    The choice depends only on the seed and the group, so typing it letter by letter stays stable."""
    n = [0]

    def pick(m: "re.Match[str]") -> str:
        n[0] += 1
        options = m.group(1).split("|")
        return random.Random(f"{seed}:{n[0]}:{m.group(1)}").choice(options)

    return _SPIN.sub(pick, text)


def spin_open(text: str) -> bool:
    """A "{" not closed yet: the leader is still typing the variants."""
    return text.rfind("{") > text.rfind("}")


def _same_url(a: str, b: str) -> bool:
    norm = lambda u: (u or "").split("#", 1)[0].rstrip("/")  # noqa: E731
    return norm(a) == norm(b)


def _real(url: str) -> bool:
    return bool(url) and not url.startswith(("about:", "chrome:", "moz-extension:"))


class Leader:
    """Lives in the leader's session thread; `poll(ctx)` is called from its loop."""

    def __init__(self, sink: Sink):
        self.sink = sink
        self.pages: List[Any] = []
        self.hrefs: Dict[Any, str] = {}
        self.pending_nav: Dict[int, list] = {}
        self.last_input = 0.0
        self.started = False
        self._hooked: set = set()

    def _hook(self, page) -> None:
        """A link click unloads the page before the next poll: drain the queue as soon as the
        navigation request starts, while the old document is still alive."""
        if page in self._hooked:
            return
        self._hooked.add(page)

        def on_request(req) -> None:
            try:
                if req.is_navigation_request() and req.frame == page.main_frame and page in self.pages:
                    self._drain(page, self.pages.index(page), time.monotonic())
            except Exception:  # noqa: BLE001
                pass

        page.on("request", on_request)

    def _drain(self, page, i: int, now: float) -> None:
        try:
            res = page.evaluate(CAPTURE_JS)
        except Exception:  # noqa: BLE001  navigating / closing: next poll
            return
        if not res:
            return
        for ev in res["q"]:
            ev["i"] = i
            if ev["t"] in _INTERACTIONS:
                self.last_input = now
            self.sink(ev)
        href, prev = res["href"], self.hrefs.get(page)
        self.hrefs[page] = href
        if prev is None or href == prev or not _real(href):
            return
        recent = now - self.last_input <= INTERACTION_GAP
        old = self.pending_nav.get(i)
        frm = old[2] if old else prev
        self.pending_nav[i] = [href, now + (SOFT_NAV_DELAY if recent else NAV_SETTLE), frm if recent else ""]

    def poll(self, ctx) -> None:
        now = time.monotonic()
        pages = list(ctx.pages)
        if self.started:
            for i in sorted((i for i, p in enumerate(self.pages) if p not in pages), reverse=True):
                self.sink({"t": "closetab", "i": i})
                self.pending_nav.pop(i, None)
            if any(p not in self.pages for p in pages) and now - self.last_input > INTERACTION_GAP:
                for p in pages:
                    if p not in self.pages:
                        self.sink({"t": "newtab", "url": p.url if _real(p.url) else ""})
        self.started = True
        self.pages = pages
        self.hrefs = {p: h for p, h in self.hrefs.items() if p in pages}
        self._hooked &= set(pages)
        for i, page in enumerate(pages):
            self._hook(page)
            self._drain(page, i, now)
        for i, (url, due, frm) in list(self.pending_nav.items()):
            if now >= due:
                del self.pending_nav[i]
                self.sink({"t": "nav", "i": i, "url": url, "from": frm})


class Follower:
    """Replays leader events; runs in the follower's session thread."""

    def __init__(self, log: Optional[Callable[[str], None]] = None, delay_max: int = 0):
        self.active = -1
        self.log = log or (lambda _t: None)
        self.delay_max = max(0, int(delay_max))   # ms: random pause before each action
        self.seed = uuid.uuid4().hex

    def apply(self, ctx, ev: Dict[str, Any]) -> None:
        try:
            self._apply(ctx, ev)
        except Exception as exc:  # noqa: BLE001  one missed event must not stop the sync
            self.log(f"синхронизация: {ev.get('t')} пропущено ({str(exc).splitlines()[0][:100]})")

    def _apply(self, ctx, ev: Dict[str, Any]) -> None:
        t = ev["t"]
        if t == "align":
            pages = list(ctx.pages)
            for i, url in enumerate(ev.get("urls") or []):
                page = pages[i] if i < len(pages) else ctx.new_page()
                if _real(url) and not _same_url(page.url, url):
                    page.goto(url, wait_until="commit", timeout=30000)
            return
        if t == "newtab":
            page = ctx.new_page()
            if _real(ev.get("url", "")):
                page.goto(ev["url"], wait_until="commit", timeout=30000)
            return
        pages = ctx.pages
        i = int(ev.get("i", 0))
        if t == "closetab":
            if len(pages) > 1 and i < len(pages):
                pages[i].close()
            return
        page = pages[min(i, len(pages) - 1)] if pages else ctx.new_page()
        if t == "input" and spin_open(ev.get("value", "")):
            return  # wait until the {a|b} group is closed
        if self.delay_max and t in ("click", "input", "select", "key", "nav"):
            page.wait_for_timeout(random.randint(0, self.delay_max))
        if i != self.active:
            self.active = i
            page.bring_to_front()
        if t == "nav":
            if ev.get("from") and not _same_url(page.url, ev["from"]):
                return  # the follower's own click already took it elsewhere
            if not _same_url(page.url, ev["url"]):
                page.goto(ev["url"], wait_until="commit", timeout=30000)
        elif t == "click":
            self._click(page, ev)
        elif t == "input":
            self._type(page, {**ev, "value": spin(ev.get("value", ""), self.seed)})
        elif t == "select":
            page.locator("css=" + ev["sel"]).first.select_option(ev["values"], timeout=2000)
        elif t == "key":
            page.keyboard.press(ev["key"])
        elif t == "scroll":
            page.evaluate(SCROLL_JS, [ev.get("sel"), ev.get("x", 0), ev.get("y", 0)])

    @staticmethod
    def _click(page, ev: Dict[str, Any]) -> None:
        box = None
        if ev.get("sel"):
            loc = page.locator("css=" + ev["sel"]).first
            try:
                if loc.count():
                    loc.scroll_into_view_if_needed(timeout=1500)
                    box = loc.bounding_box(timeout=1500)
            except Exception:  # noqa: BLE001
                box = None
        if box and box["width"] > 0 and box["height"] > 0:
            x = box["x"] + box["width"] * min(max(ev.get("rx", 0.5), 0.05), 0.95)
            y = box["y"] + box["height"] * min(max(ev.get("ry", 0.5), 0.05), 0.95)
        else:
            vw, vh = page.evaluate("() => [innerWidth, innerHeight]")
            x, y = ev.get("vx", 0.5) * vw, ev.get("vy", 0.5) * vh
        page.mouse.move(x, y, steps=random.randint(3, 8))
        page.mouse.click(x, y, button=ev.get("button", "left"), delay=random.randint(30, 90))

    @staticmethod
    def _type(page, ev: Dict[str, Any]) -> None:
        loc = page.locator("css=" + ev["sel"]).first
        new = ev.get("value", "")
        try:
            cur = loc.input_value(timeout=1500)
        except Exception:  # noqa: BLE001  contenteditable
            cur = None
        if cur is None:
            loc.fill(new, timeout=2000)
            return
        to_end = "e => { try { e.focus(); e.setSelectionRange(e.value.length, e.value.length); } catch (_) {} }"
        if new.startswith(cur) and len(new) - len(cur) <= 200:
            loc.evaluate(to_end)
            page.keyboard.type(new[len(cur):], delay=random.randint(25, 70))
        elif cur.startswith(new) and len(cur) - len(new) <= 30:
            loc.evaluate(to_end)
            for _ in range(len(cur) - len(new)):
                page.keyboard.press("Backspace")
        else:
            loc.fill(new, timeout=2000)
