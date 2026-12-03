import pytest

from app import fpconfig


def test_defaults_change_nothing_but_ports():
    opts = {}
    fpconfig.apply(opts, {}, "", True)
    assert opts["firefox_user_prefs"] == {"network.security.ports.banned": fpconfig.DEFAULT_PORTS}
    assert opts["config"] == {}
    assert "navigator.doNotTrack" not in str(opts)


def test_manual_switches():
    fp = {"webrtc": "off", "canvas": "noise", "webgl": "off", "webgpu": "off", "timezone": "manual",
          "timezone_value": "Europe/Berlin", "geolocation": "block", "media": "manual", "mics": 2,
          "cams": 0, "speakers": 1, "ports_protect": False, "humanize": True, "args": "--a --b=1",
          "prefs": "x.y = true\nz = 5\n# comment\ns = 'str'"}
    opts = {"fingerprint": {"navigator": {"hardwareConcurrency": 4}}}
    fpconfig.apply(opts, fp, "", True)
    assert opts["block_webrtc"] and opts["canvas_noise"] and opts["block_webgl"] and opts["humanize"]
    assert opts["config"]["timezone"] == "Europe/Berlin"
    assert opts["config"]["mediaDevices:micros"] == 2 and opts["config"]["mediaDevices:webcams"] == 0
    prefs = opts["firefox_user_prefs"]
    assert prefs["dom.webgpu.enabled"] is False and prefs["permissions.default.geo"] == 2
    assert prefs["x.y"] is True and prefs["z"] == 5 and prefs["s"] == "str"
    assert "network.security.ports.banned" not in prefs
    assert opts["args"] == ["--a", "--b=1"]


def test_manual_cpu_does_not_touch_the_original_fingerprint():
    orig = {"navigator": {"hardwareConcurrency": 4}}
    opts = {"fingerprint": orig}
    fpconfig.apply(opts, {"cpu": "manual", "cpu_value": 12}, "", True)
    assert opts["fingerprint"]["navigator"]["hardwareConcurrency"] == 12
    assert orig["navigator"]["hardwareConcurrency"] == 4 and opts["pin_cpu_cores"]


def test_manual_geo_and_webrtc_ip_without_lookup():
    opts = {}
    fpconfig.apply(opts, {"geolocation": "manual", "lat": "55.7", "lon": "37.6", "webrtc": "manual",
                          "webrtc_ip": "8.8.8.8"}, "", False)
    c = opts["config"]
    assert c["geolocation:latitude"] == 55.7 and c["geolocation:accuracy"] == 50.0 and c["webrtc:ipv4"] == "8.8.8.8"


@pytest.mark.parametrize("fp", [
    {"webrtc": "manual", "webrtc_ip": "nope"}, {"timezone": "manual", "timezone_value": "bad zone!"},
    {"geolocation": "manual", "lat": "x", "lon": "1"}, {"geolocation": "manual", "lat": "91", "lon": "1"},
    {"screen": "manual", "screen_value": "big"}, {"webgl_info": "manual", "gpu": ""},
    {"ports": "80,abc"}, {"cpu_value": 0}, {"mics": 99}, {"prefs": "no equals sign"}, {"args": '"unclosed'},
])
def test_invalid_values_are_rejected(fp):
    with pytest.raises(ValueError):
        fpconfig.normalize(fp)


def test_normalize_fixes_unknown_choices():
    fp = fpconfig.normalize({"canvas": "weird", "unknown_key": 1, "screen": "manual", "screen_value": "1366 х 768"})
    assert fp["canvas"] == "auto" and "unknown_key" not in fp and fp["screen_value"] == "1366x768"
