import re
import threading
from pathlib import Path

from app import __version__
from app.launcher import BrowserSession
from app.storage import Profile



def test_session_thread_ends_and_is_not_alive():
    """BrowserSession once shadowed Thread._stop: a finished session stayed "alive" forever,
    so a closed profile looked running and "stop all" did nothing."""
    s = BrowserSession(Profile(name="x"), lambda *a: None, lambda *a: None)
    s.run = lambda: None
    s.start()
    s.join(5)
    assert not s.is_alive()
    s.stop()
    # no instance attribute may hide a Thread method (Python 3.12 calls self._stop() when a thread ends)
    methods = {n for n in dir(threading.Thread) if callable(getattr(threading.Thread, n, None))}
    hidden = {k for k in vars(s) if k != "run" and k in methods | {"_stop", "_started", "_handle", "_tstate_lock", "_is_stopped"}
              and k not in vars(threading.Thread())}
    assert not hidden, hidden


def test_ui_version_matches_app():
    js = (Path(__file__).parents[1] / "app" / "web" / "app.js").read_text(encoding="utf-8")
    assert re.search(r'const UI_VERSION = "([^"]+)"', js).group(1) == __version__


def test_update_proxy(api):
    api._proxies.delete([x["id"] for x in api._proxies.all()])
    a = api._proxies.add("socks5://u:p@1.1.1.1:1080")
    b = api._proxies.add("http://2.2.2.2:80")
    p = api._profiles.create(Profile(name="pp", proxy="socks5://u:p@1.1.1.1:1080"))
    r = api.update_proxy(a["id"], "9.9.9.9:1081:u2:p2", "socks5")
    assert r["ok"] and r["profiles"] == 1
    assert api._profiles.get(p.id).proxy == "socks5://u2:p2@9.9.9.9:1081"
    assert {x["url"] for x in api._proxies.all()} == {"socks5://u2:p2@9.9.9.9:1081", "http://2.2.2.2:80"}
    assert not api.update_proxy(a["id"], "http://2.2.2.2:80")["ok"]
    assert not api.update_proxy(a["id"], "garbage")["ok"]
    assert not api.update_proxy("nope", "3.3.3.3:80")["ok"]
    del b


def test_profile_numbers(api, tmp_path):
    st = api._profiles
    for p in st.all():
        st.delete(p)
    a = st.create(Profile(name="a"))
    b = st.create(Profile(name="b"))
    assert (a.num, b.num) == (1, 2)
    st.delete(a)
    c = st.create(Profile(name="c"))
    assert c.num == 3  # numbers are never reused while higher ones exist
    clone = st.clone(b)
    assert clone.num == 4
    # profiles from an older version get numbers on load, in creation order
    for p in st.all():
        p.num = 0
        st.save(p, touch=False)
    st._ensure_nums()
    assert [p.num for p in st.all()] == [1, 2, 3]
