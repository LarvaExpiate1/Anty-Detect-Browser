"""Human-like input for scenarios: the mouse moves along a curve with changing speed and a small
overshoot, text is typed with an uneven rhythm and rare typos that get corrected, pages scroll in
wheel steps. Pure planning functions (easy to test) plus a small driver for a Playwright page."""
from __future__ import annotations

import math
import random
from typing import List, Optional, Tuple

Point = Tuple[float, float]

# neighbouring keys for typos (ЙЦУКЕН and QWERTY)
_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm", "йцукенгшщзхъ", "фывапролджэ", "ячсмитьбю"]
_NEAR = {}
for _r, _row in enumerate(_ROWS):
    for _i, _ch in enumerate(_row):
        near = [_row[j] for j in (_i - 1, _i + 1) if 0 <= j < len(_row)]
        _NEAR[_ch] = "".join(near)


def _ease(t: float) -> float:
    """Slow start, fast middle, slow end."""
    return t * t * (3 - 2 * t)


def mouse_path(start: Point, end: Point, rng: Optional[random.Random] = None) -> List[Point]:
    """Points from start to end along a cubic Bézier curve; the number of points grows with the
    distance. Far moves sometimes overshoot the target a little and come back."""
    rng = rng or random.Random()
    (x0, y0), (x3, y3) = start, end
    dist = math.hypot(x3 - x0, y3 - y0)
    if dist < 3:
        return [end]
    # control points: off the straight line, on the same side, so the curve is a gentle arc
    bend = rng.uniform(0.08, 0.3) * dist * rng.choice((-1, 1))
    nx, ny = -(y3 - y0) / dist, (x3 - x0) / dist
    x1 = x0 + (x3 - x0) * rng.uniform(0.2, 0.4) + nx * bend
    y1 = y0 + (y3 - y0) * rng.uniform(0.2, 0.4) + ny * bend
    x2 = x0 + (x3 - x0) * rng.uniform(0.6, 0.8) + nx * bend * rng.uniform(0.3, 0.8)
    y2 = y0 + (y3 - y0) * rng.uniform(0.6, 0.8) + ny * bend * rng.uniform(0.3, 0.8)
    overshoot = dist > 250 and rng.random() < 0.35
    tx, ty = x3, y3
    if overshoot:
        k = rng.uniform(0.02, 0.06)
        tx, ty = x3 + (x3 - x0) * k, y3 + (y3 - y0) * k
    n = max(8, min(60, int(dist / rng.uniform(9, 15))))
    pts: List[Point] = []
    for i in range(1, n + 1):
        t = _ease(i / n)
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        x = a * x0 + b * x1 + c * x2 + d * tx
        y = a * y0 + b * y1 + c * y2 + d * ty
        jitter = 0.6 if i < n else 0  # a living hand is not perfectly smooth
        pts.append((x + rng.uniform(-jitter, jitter), y + rng.uniform(-jitter, jitter)))
    if overshoot:
        pts += [(tx + (x3 - tx) * f, ty + (y3 - ty) * f) for f in (0.4, 0.75, 1.0)]
    pts[-1] = end
    return pts


def move_delays(n: int, rng: Optional[random.Random] = None) -> List[float]:
    """Milliseconds between mouse points: a whole move takes ~150-900 ms."""
    rng = rng or random.Random()
    return [rng.uniform(6, 16) for _ in range(n)]


def type_plan(text: str, typo_rate: float = 0.03, rng: Optional[random.Random] = None
              ) -> List[Tuple[str, str, float]]:
    """Actions to type `text`: ("char", c, delay_ms) and ("back", "", delay_ms).
    Uneven rhythm: faster inside words, pauses after spaces and punctuation, rare "thinking" pauses.
    A typo hits a neighbouring key, is noticed after 0-2 more characters and erased."""
    rng = rng or random.Random()
    out: List[Tuple[str, str, float]] = []
    i = 0
    burst = rng.uniform(0.75, 1.25)  # some people type faster
    while i < len(text):
        ch = text[i]
        base = rng.uniform(55, 160) * burst
        if i and text[i - 1] in " .,!?;:\n":
            base += rng.uniform(60, 220)
        if rng.random() < 0.02:
            base += rng.uniform(300, 900)
        low = ch.lower()
        if low in _NEAR and rng.random() < typo_rate and i + 1 < len(text):
            wrong = rng.choice(_NEAR[low])
            if ch.isupper():
                wrong = wrong.upper()
            out.append(("char", wrong, base))
            extra = min(rng.choice((0, 0, 1, 2)), len(text) - i - 1)
            for j in range(extra):
                out.append(("char", text[i + 1 + j], rng.uniform(50, 140) * burst))
            pause = rng.uniform(180, 450)
            for k in range(extra + 1):
                out.append(("back", "", pause if k == 0 else rng.uniform(60, 130)))
            out.append(("char", ch, rng.uniform(80, 180)))
            i += 1
            continue
        out.append(("char", ch, base))
        i += 1
    return out


def scroll_plan(distance: float, rng: Optional[random.Random] = None) -> List[Tuple[float, float]]:
    """Wheel steps (delta_px, delay_ms) for a scroll by `distance` pixels (negative = up):
    like a wheel, in notches of ~100 px, faster in the middle, with short reading pauses."""
    rng = rng or random.Random()
    out: List[Tuple[float, float]] = []
    left = abs(distance)
    sign = 1 if distance >= 0 else -1
    while left > 1:
        step = min(left, rng.choice((100, 100, 100, 120, 80)) * rng.uniform(0.9, 1.1))
        delay = rng.uniform(25, 90)
        if rng.random() < 0.08:
            delay += rng.uniform(300, 1100)  # reading
        out.append((sign * step, delay))
        left -= step
    return out


class Driver:
    """Human-like actions on a Playwright page. Keeps the last mouse position between steps."""

    def __init__(self, page, rng: Optional[random.Random] = None):
        self.page = page
        self.rng = rng or random.Random()
        self.pos: Point = (self.rng.uniform(200, 600), self.rng.uniform(150, 400))

    def move_to(self, x: float, y: float) -> None:
        pts = mouse_path(self.pos, (x, y), self.rng)
        for (px, py), d in zip(pts, move_delays(len(pts), self.rng)):
            self.page.mouse.move(px, py)
            self.page.wait_for_timeout(d)
        self.pos = (x, y)

    def click(self, loc) -> None:
        loc.scroll_into_view_if_needed(timeout=5000)
        box = loc.bounding_box()
        if not box:
            loc.click()
            return
        # people click near the middle, rarely at the exact centre
        x = box["x"] + box["width"] * min(0.85, max(0.15, self.rng.gauss(0.5, 0.15)))
        y = box["y"] + box["height"] * min(0.8, max(0.2, self.rng.gauss(0.5, 0.12)))
        self.move_to(x, y)
        self.page.wait_for_timeout(self.rng.uniform(70, 260))
        self.page.mouse.click(x, y, delay=self.rng.uniform(45, 130))

    def type(self, text: str) -> None:
        kb = self.page.keyboard
        for kind, ch, delay in type_plan(text, rng=self.rng):
            self.page.wait_for_timeout(delay)
            if kind == "back":
                kb.press("Backspace")
            elif ch == "\n":
                kb.press("Enter")
            else:
                kb.type(ch)

    def scroll_to(self, ratio: float) -> None:
        """Scroll the page to `ratio` (0..1) of its height with the mouse wheel."""
        cur, target = self.page.evaluate(
            "(r) => { const d = document.scrollingElement || document.documentElement;"
            " return [scrollY, r * Math.max(0, d.scrollHeight - innerHeight)]; }", ratio)
        for delta, delay in scroll_plan(target - cur, self.rng):
            self.page.mouse.wheel(0, delta)
            self.page.wait_for_timeout(delay)

    def think(self) -> None:
        """A short pause between actions."""
        self.page.wait_for_timeout(self.rng.uniform(250, 900))
