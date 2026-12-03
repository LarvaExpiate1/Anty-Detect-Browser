"""Cookie warm-up: the profile visits popular sites, scrolls and waits like a person would,
so it does not look brand new (no history, no cookies) on the site it is made for."""
from __future__ import annotations

import random
import threading
import time
from typing import Callable, List

DEFAULT_SITES = [
    "https://www.wikipedia.org", "https://www.youtube.com", "https://www.reddit.com",
    "https://www.amazon.com", "https://www.bbc.com", "https://edition.cnn.com",
    "https://www.imdb.com", "https://www.booking.com", "https://stackoverflow.com",
    "https://www.nytimes.com", "https://www.ebay.com", "https://www.twitch.tv",
]


def run_warmup(ctx, sites: List[str], log: Callable[[str], None], stop: threading.Event,
               per_site: float = 25.0, count: int = 8) -> int:
    """Visit `count` random sites from the list for ~`per_site` seconds each. Returns sites visited."""
    pool = [s for s in sites if s.startswith(("http://", "https://"))] or DEFAULT_SITES
    chosen = random.sample(pool, min(count, len(pool)))
    done = 0
    for i, url in enumerate(chosen, 1):
        if stop.is_set():
            break
        log(f"прогрев {i}/{len(chosen)}: {url}")
        page = ctx.new_page()
        try:
            page.goto(url, timeout=45000, wait_until="domcontentloaded")
            deadline = time.monotonic() + per_site * random.uniform(0.7, 1.3)
            while time.monotonic() < deadline and not stop.is_set():
                page.mouse.move(random.randint(100, 900), random.randint(100, 600), steps=random.randint(5, 20))
                page.mouse.wheel(0, random.choice([200, 350, 500, 700, -300]))
                page.wait_for_timeout(random.randint(900, 2600))
            done += 1
        except Exception as exc:  # noqa: BLE001  a slow or blocked site must not stop the warm-up
            log(f"прогрев: {url} пропущен ({str(exc).splitlines()[0][:80]})")
        finally:
            try:
                if len(ctx.pages) > 1:
                    page.close()
            except Exception:  # noqa: BLE001
                pass
    return done
