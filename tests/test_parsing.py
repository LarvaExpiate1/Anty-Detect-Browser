import pytest

from app.cookies import parse_cookies
from app.proxy import parse_proxy


@pytest.mark.parametrize("text,expect", [
    ("1.2.3.4:8080", ("http", "1.2.3.4", 8080, "", "")),
    ("1.2.3.4:8080:user:pass", ("http", "1.2.3.4", 8080, "user", "pass")),
    ("user:pass:1.2.3.4:8080", ("http", "1.2.3.4", 8080, "user", "pass")),
    ("user:pass@host.com:3128", ("http", "host.com", 3128, "user", "pass")),
    ("socks5://u:p%40ss@h:1080", ("socks5", "h", 1080, "u", "p@ss")),
    ("socks5h://h:1080", ("socks5", "h", 1080, "", "")),
])
def test_parse_proxy(text, expect):
    p = parse_proxy(text)
    assert (p.scheme, p.host, p.port, p.username, p.password) == expect


def test_parse_proxy_roundtrip_and_errors():
    p = parse_proxy("socks5://u:p@ss@h:1080".replace("p@ss", "p%40ss"))
    assert parse_proxy(p.url()) == p
    assert parse_proxy("  ") is None
    for bad in ("ftp://h:1", "h:99999", "just-text", "http://nohost"):
        with pytest.raises(ValueError):
            parse_proxy(bad)


def test_parse_proxy_default_scheme():
    assert parse_proxy("h:1080", "socks5").scheme == "socks5"


def test_cookies_json_and_netscape():
    js = '[{"name":"a","value":"1","domain":".x.com","expirationDate":1900000000000,"sameSite":"no_restriction"}]'
    c = parse_cookies(js)[0]
    assert c["expires"] == 1900000000 and c["sameSite"] == "None" and c["secure"] is True
    ns = "# Netscape\n#HttpOnly_.y.com\tTRUE\t/\tTRUE\t1900000000\tsid\tabc\n"
    c = parse_cookies(ns)[0]
    assert (c["name"], c["value"], c["httpOnly"], c["secure"]) == ("sid", "abc", True, True)
    with pytest.raises(ValueError):
        parse_cookies("garbage")
