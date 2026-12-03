import base64
import io
import json
import random
import time
import zipfile

import pytest

from app import human, importer
from app.storage import Profile


@pytest.fixture(autouse=True)
def _clean(api):
    api._settings.update(custom_fields=[], templates=[])
    api._proxies.delete([x["id"] for x in api._proxies.all()])
    yield


def _wait_bulk(api):
    for _ in range(100):
        if not api._bulk_state["busy"]:
            return
        time.sleep(0.05)


# ---------------------------------------------------------------- custom fields
def test_custom_fields_validate_and_bulk(api):
    r = api.save_custom_fields([{"name": "Баланс", "type": "number"}, {"name": "Рег", "type": "date"},
                                {"name": "Кабинет", "type": "url", "table": False}])
    assert r["ok"]
    bal, reg, cab = (f["id"] for f in r["fields"])
    assert not api.save_custom_fields([{"name": "A"}, {"name": "a"}])["ok"]  # duplicate names

    res = api.create_profile({"name": "P", "fields": {bal: "1 250,5", reg: "31.12.2026", cab: "ads.example.com",
                                                      "unknown": "x"}})
    assert res["ok"], res
    p = api._profiles.get(res["profile"]["id"])
    assert p.fields == {bal: "1250.5", reg: "2026-12-31", cab: "https://ads.example.com"}
    assert not api.update_profile(p.id, {"fields": {bal: "много"}})["ok"]
    assert not api.update_profile(p.id, {"fields": {reg: "вчера"}})["ok"]

    q = api._profiles.create(Profile(name="Q"))
    assert api.bulk_update([p.id, q.id], {"fields": {reg: "2027-01-01"}})["count"] == 2
    assert api._profiles.get(q.id).fields == {reg: "2027-01-01"}
    assert api._profiles.get(p.id).fields[bal] == "1250.5"          # other fields untouched
    api.bulk_update([p.id], {"fields": {bal: ""}})                    # empty value clears
    assert bal not in api._profiles.get(p.id).fields


def test_running_profile_may_change_fields(api, monkeypatch):
    fid = api.save_custom_fields([{"name": "Note2"}])["fields"][0]["id"]
    p = api._profiles.create(Profile(name="R", proxy="http://1.2.3.4:80"))
    monkeypatch.setattr(api._launcher, "is_running", lambda pid: True)
    assert api.update_profile(p.id, {"fields": {fid: "x"}, "status": "Бан"})["ok"]
    assert not api.update_profile(p.id, {"proxy": "http://5.6.7.8:80"})["ok"]


# ---------------------------------------------------------------- templates
def test_templates(api):
    fid = api.save_custom_fields([{"name": "Баланс", "type": "number"}])["fields"][0]["id"]
    src = api._profiles.create(Profile(name="Src", os="macos", folder="Фарм", tags=["fb"], login="me", password="pw",
                                       proxy="http://1.2.3.4:80", fields={fid: "100"}, block_webrtc=True))
    r = api.template_from_profile(src.id, "FB фарм")
    assert r["ok"] and not r["replaced"]
    data = r["template"]["data"]
    assert data["os"] == "macos" and data["folder"] == "Фарм" and data["block_webrtc"] is True
    assert not {"login", "password", "proxy", "fields"} & set(data)  # account data stays out
    assert api.save_template("fb ФАРМ", {"os": "linux"})["replaced"]   # same name: replaced
    assert len(api.list_templates()) == 1 and api.list_templates()[0]["data"]["os"] == "linux"
    tid = api.list_templates()[0]["id"]

    # REST/API: create from a template by name; explicit values win
    res = api.create_profile({"name": "New", "template": "fb фарм", "folder": "Другая"})
    assert res["ok"], res
    assert (res["profile"]["os"], res["profile"]["folder"]) == ("linux", "Другая")
    assert not api.create_profile({"name": "X", "template": "нет такого"})["ok"]

    # bulk create from a saved template
    api.save_template("Mac", {"os": "macos", "folder": "M", "tags": ["t"]})
    mac = next(t for t in api.list_templates() if t["name"] == "Mac")
    assert api.bulk_create({"count": 2, "template_id": f"tpl:{mac['id']}", "os": "", "prefix": "B"})["ok"]
    _wait_bulk(api)
    made = [p for p in api._profiles.all() if p.name.startswith("B ")]
    assert len(made) == 2 and all(p.os == "macos" and p.folder == "M" and p.tags == ["t"] for p in made)

    assert api.delete_template(tid)["ok"] and len(api.list_templates()) == 1


# ---------------------------------------------------------------- import from other antidetects
DOLPHIN = {"data": [{"id": 7, "name": "FB 1", "tags": ["fb", "ads"], "notes": {"content": "hi"}, "platform": "windows",
                     "proxy": {"id": 1, "name": "px", "type": "socks5", "host": "1.2.3.4", "port": 1080,
                               "login": "u", "password": "p", "changeIpUrl": "https://x/change"},
                     "status": {"id": 3, "name": "Прогрет"}, "useragent": {"value": "Mozilla Macintosh"}}]}
ADSPOWER = ("acc_id,name,group,remark,username,password,fakey,cookie,proxytype,proxy_host,proxy_port,proxy_user,"
            "proxy_password,ua\n1,IG 1,SMM,note,me@x.com,pw,JBSWY3DPEHPK3PXP,"
            "\"[{\"\"name\"\":\"\"a\"\",\"\"value\"\":\"\"b\"\",\"\"domain\"\":\"\".x.com\"\"}]\","
            "http,5.6.7.8,8080,pu,pp,Mozilla (X11; Linux)\n")


def _xlsx(rows):
    """A minimal .xlsx with shared and inline strings and a float port."""
    shared = sorted({c for r in rows for c in r if isinstance(c, str)})
    def cell(ref, v):
        if isinstance(v, str):
            return f'<c r="{ref}" t="s"><v>{shared.index(v)}</v></c>'
        return f'<c r="{ref}"><v>{float(v)}</v></c>'
    sheet = "".join(f'<row r="{i + 1}">' + "".join(cell(f"{'ABCDEFGH'[j]}{i + 1}", v) for j, v in enumerate(r)) + "</row>"
                    for i, r in enumerate(rows))
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/sharedStrings.xml", f"<sst {ns}>" + "".join(f"<si><t>{s}</t></si>" for s in shared) + "</sst>")
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{sheet}</sheetData></worksheet>")
    return buf.getvalue()


def test_importer_formats():
    rows = importer.read_table("d.json", json.dumps(DOLPHIN).encode())
    m = importer.guess_mapping(importer.headers_of(rows))
    assert m["proxy.name"] == "" and m["status.name"] == "status" and m["notes.content"] == "notes"
    good, bad = importer.convert(rows, m)
    assert not bad and good[0] == {"name": "FB 1", "notes": "hi", "status": "Прогрет", "change_ip_url": "https://x/change",
                                   "tags": ["fb", "ads"], "proxy": "socks5://u:p@1.2.3.4:1080", "os": "windows"}

    rows = importer.read_table("a.csv", ADSPOWER.encode())
    good, bad = importer.convert(rows, importer.guess_mapping(importer.headers_of(rows)))
    g = good[0]
    assert not bad and g["login"] == "me@x.com" and g["totp"] == "JBSWY3DPEHPK3PXP" and g["folder"] == "SMM"
    assert g["proxy"] == "http://pu:pp@5.6.7.8:8080" and g["os"] == "linux" and "x.com" in g["cookies"]

    # host;port;user;pass: the plain user/pass belong to the proxy
    rows = importer.read_table("p.csv", "Name;Host;Port;User;Pass;Balance\nA;9.9.9.9;3128;x;y;100\n".encode())
    m = importer.guess_mapping(importer.headers_of(rows))
    assert (m["User"], m["Pass"], m["Balance"]) == ("proxy_user", "proxy_pass", "")
    good, _ = importer.convert(rows, {**m, "Balance": "field:Баланс"})
    assert good[0]["proxy"] == "http://x:y@9.9.9.9:3128" and good[0]["fields"] == {"Баланс": "100"}

    rows = importer.read_table("t.xlsx", _xlsx([["Имя", "Прокси", "Заметка"], ["X1", "1.1.1.1:8000:u:p", "n"],
                                                ["X2", "", ""]]))
    good, bad = importer.convert(rows, importer.guess_mapping(importer.headers_of(rows)))
    assert [r["name"] for r in good] == ["X1", "X2"] and good[0]["proxy"] == "http://u:p@1.1.1.1:8000"

    with pytest.raises(ValueError):
        importer.read_table("e.csv", b"\n\n")
    _, bad = importer.convert([{"p": "1.2.3.4:notaport"}], {"p": "proxy"})
    assert bad and "прокси" in bad[0]


def test_table_import_api(api):
    csv = ("name;group;status;username;password;proxy;Balance;Источник\n"
           "A1;Фарм;Новенький;a@x.com;p1;socks5://1.2.3.4:1080;10;shop\n"
           "A2;;;b@x.com;p2;;20,5;\n"
           "Bad;;;;;1.2.3.4:bad;;\n")
    r = api.table_load("x.csv", base64.b64encode(csv.encode()).decode())
    assert r["ok"] and r["count"] == 3 and r["mapping"]["group"] == "folder" and r["mapping"]["Balance"] == ""
    api.save_custom_fields([{"name": "Balance", "type": "number"}])
    r = api.table_load("x.csv", base64.b64encode(csv.encode()).decode())
    assert r["mapping"]["Balance"] == "field:Balance"           # existing custom field is matched by name
    mapping = {**r["mapping"], "Источник": "field:Источник"}
    pv = api.table_preview(mapping)
    assert pv["count"] == 2 and pv["bad"] == 1
    res = api.table_import({"mapping": mapping, "folder": "Импорт", "os": "linux"})
    assert res["ok"] and res["count"] == 2, res
    _wait_bulk(api)
    ps = {p.name: p for p in api._profiles.all()}
    fields = {f["name"]: f["id"] for f in api.list_custom_fields()}
    assert "Источник" in fields                                   # created by the import
    a1, a2 = ps["A1"], ps["A2"]
    assert (a1.folder, a1.status, a1.login, a1.proxy, a1.os) == ("Фарм", "Новенький", "a@x.com", "socks5://1.2.3.4:1080", "linux")
    assert a1.fields == {fields["Balance"]: "10", fields["Источник"]: "shop"}
    assert a2.folder == "Импорт" and a2.fields == {fields["Balance"]: "20.5"}
    assert any(s["name"] == "Новенький" for s in api._settings.get("statuses"))  # unknown status added
    assert a1.num and a2.num and a1.num != a2.num


# ---------------------------------------------------------------- human-like input
def test_human_plans():
    rng = random.Random(1)
    pts = human.mouse_path((10, 10), (800, 500), rng)
    assert pts[-1] == (800, 500) and len(pts) >= 8
    straight = [abs((y - 10) * 790 - (x - 10) * 490) / 930 for x, y in pts[:-1]]
    assert max(straight) > 5  # a curve, not a straight line

    for seed in range(60):
        plan = human.type_plan("Hello, мир! test@mail.ru", rng=random.Random(seed))
        typed = []
        for kind, ch, delay in plan:
            assert delay > 0
            if kind == "back":
                typed.pop()
            else:
                typed.append(ch)
        assert "".join(typed) == "Hello, мир! test@mail.ru"
    assert any(k == "back" for s in range(200) for k, _, _ in human.type_plan("qwerty asdf", 0.05, random.Random(s)))

    steps = human.scroll_plan(-950, random.Random(2))
    assert abs(sum(d for d, _ in steps) + 950) < 1 and all(d < 0 for d, _ in steps)


def test_scenario_keeps_human_flag():
    from app import scenarios

    s = scenarios.normalize({"name": "x", "human": True, "steps": [{"type": "goto", "url": "https://e.com"}]})
    assert s["human"] is True
    assert scenarios.normalize({"name": "x", "steps": []})["human"] is False
