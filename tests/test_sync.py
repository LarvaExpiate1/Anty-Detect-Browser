"""Synchronizer logic with fake pages (the real replay was checked against Chromium by hand)."""
from app import sync


class FakePage:
    def __init__(self, url="about:blank"):
        self.url = url
        self.queue = []
        self.calls = []
        self.closed = False

    # leader side
    def evaluate(self, js, arg=None):
        if js is sync.CAPTURE_JS:
            q, self.queue = self.queue, []
            return {"q": q, "href": self.url}
        self.calls.append(("evaluate", arg))
        return [1000, 800]

    def on(self, *_):
        pass

    # follower side
    def goto(self, url, **_):
        self.calls.append(("goto", url))
        self.url = url

    def bring_to_front(self):
        self.calls.append(("front",))

    def close(self):
        self.closed = True


class FakeCtx:
    def __init__(self, *urls):
        self.pages = [FakePage(u) for u in urls]

    def new_page(self):
        p = FakePage()
        self.pages.append(p)
        return p


def make_leader():
    events = []
    return sync.Leader(events.append), events


def test_events_are_forwarded_with_tab_index():
    leader, events = make_leader()
    ctx = FakeCtx("https://a.com", "https://b.com")
    leader.poll(ctx)
    ctx.pages[1].queue.append({"t": "click", "sel": "#x"})
    leader.poll(ctx)
    assert events == [{"t": "click", "sel": "#x", "i": 1}]


def test_address_bar_navigation_is_sent_after_settling(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(sync.time, "monotonic", lambda: now[0])
    leader, events = make_leader()
    ctx = FakeCtx("https://a.com")
    leader.poll(ctx)
    ctx.pages[0].url = "https://b.com"
    leader.poll(ctx)
    assert events == []  # waits out redirects
    ctx.pages[0].url = "https://b.com/final"  # redirect: the timer starts again
    leader.poll(ctx)
    now[0] += sync.NAV_SETTLE + 0.1
    leader.poll(ctx)
    assert events == [{"t": "nav", "i": 0, "url": "https://b.com/final", "from": ""}]


def test_click_navigation_is_soft(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(sync.time, "monotonic", lambda: now[0])
    leader, events = make_leader()
    ctx = FakeCtx("https://a.com")
    leader.poll(ctx)
    ctx.pages[0].queue.append({"t": "click", "sel": "a"})
    leader.poll(ctx)
    ctx.pages[0].url = "https://a.com/next"
    leader.poll(ctx)
    now[0] += sync.NAV_SETTLE + 0.1
    leader.poll(ctx)
    assert [e["t"] for e in events] == ["click"]  # the follower's own click goes there first
    now[0] += sync.SOFT_NAV_DELAY
    leader.poll(ctx)
    assert events[-1] == {"t": "nav", "i": 0, "url": "https://a.com/next", "from": "https://a.com"}


def test_tabs_open_and_close(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(sync.time, "monotonic", lambda: now[0])
    leader, events = make_leader()
    ctx = FakeCtx("https://a.com")
    leader.poll(ctx)
    ctx.pages.append(FakePage("https://new.com"))
    leader.poll(ctx)
    del ctx.pages[1]
    leader.poll(ctx)
    assert events == [{"t": "newtab", "url": "https://new.com"}, {"t": "closetab", "i": 1}]


def test_follower_nav_respects_own_click():
    f = sync.Follower()
    ctx = FakeCtx("https://a.com/next")  # already followed its own click
    f.apply(ctx, {"t": "nav", "i": 0, "url": "https://a.com/next?x=1", "from": "https://a.com"})
    assert ("goto", "https://a.com/next?x=1") not in ctx.pages[0].calls
    ctx2 = FakeCtx("https://a.com")  # click missed: catch up
    f2 = sync.Follower()
    f2.apply(ctx2, {"t": "nav", "i": 0, "url": "https://a.com/next", "from": "https://a.com"})
    assert ("goto", "https://a.com/next") in ctx2.pages[0].calls


def test_follower_align_tabs_and_close():
    f = sync.Follower()
    ctx = FakeCtx("https://a.com/")
    f.apply(ctx, {"t": "align", "urls": ["https://a.com", "https://b.com", "about:blank"]})
    assert len(ctx.pages) == 3 and ctx.pages[0].calls == [] and ctx.pages[1].url == "https://b.com"
    f.apply(ctx, {"t": "closetab", "i": 1})
    assert ctx.pages[1].closed
    f.apply(ctx, {"t": "scroll", "i": 0, "sel": None, "x": 0, "y": 0.5})
    assert ("evaluate", [None, 0, 0.5]) in ctx.pages[0].calls and ("front",) in ctx.pages[0].calls


def test_follower_errors_do_not_raise():
    logs = []
    f = sync.Follower(logs.append)
    f.apply(FakeCtx("https://a.com"), {"t": "select", "i": 0, "sel": "#s", "values": ["a"]})
    assert logs and "пропущено" in logs[0]
