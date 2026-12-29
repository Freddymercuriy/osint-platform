"""Onion havolasini oson qo'shish: manzil, forumni tanish, bo'limlar, manba yaratish va manzilni ko'chirish.

Forum nomi, manzillar va sahifalar o'ylab topilgan (tuzilma MyBB 1.8 `misc.php?action=syndication` kabi).
"""

from __future__ import annotations

import base64
import hashlib
import re
from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import func, select

from app.core.config import settings
from app.models.event import EventRecord
from app.models.source import Source
from app.services.connectors import http as http_mod
from app.services.connectors.onion_discover import (
    OnionError,
    Section,
    build_feeds,
    parse_address,
    suggest,
)
from app.services.connectors.onion_feed import OnionFeedConnector, parse_feed
from app.services.events import scheduler
from tests.helpers import GATE_HTML, ago, fixture_bytes, pf_challenge, use_transport


def _onion(seed: str) -> str:
    """Nazorat summasi to'g'ri v3 manzil."""
    pubkey = hashlib.sha256(seed.encode()).digest()
    checksum = hashlib.sha3_256(b".onion checksum" + pubkey + b"\x03").digest()[:2]
    return base64.b32encode(pubkey + checksum + b"\x03").decode().lower() + ".onion"


HOST, NEW_HOST, OTHER = _onion("one"), _onion("two"), _onion("three")
BASE = f"http://{HOST}/"
HTML = {"content-type": "text/html; charset=UTF-8"}
XML = {"content-type": "text/xml; charset=UTF-8"}

# (fid, nom, chuqurlik) — MyBB ierarxiyasi nbsp bilan
TREE = [
    ("1", "Leaks", 0), ("10", "Databases", 1), ("47", "Premium Databases", 2), ("13", "Other Leaks", 1),
    ("12", "Source Codes", 1), ("42", "Doxes", 1), ("43", "Requests", 2),
    ("2", "Cracking", 0), ("52", "Stealer Logs", 1), ("15", "Cracked Accounts", 1), ("53", "Combolists", 1),
    ("3", "Trade", 0), ("21", "Sellers Place", 1), ("81", "Leaks Market", 1), ("82", "Access Market", 1),
    ("83", "Leads Market", 1),
    ("4", "Hacking", 0), ("67", "Malware", 1), ("65", "Web application vulnerabilities", 1),
    ("9", "Announcements", 0),
]


def _mybb(tree=TREE, title="NightBazaar - Latest Thread Syndication") -> bytes:
    options = "".join(f'<option value="{f}">{"&nbsp;" * 4 * d}{n}</option>' for f, n, d in tree)
    return (
        f"<!DOCTYPE html><html><head><title>{title}</title></head><body>"
        '<div style="display:none"><form><input type="password" name="quick_password"></form></div>'
        '<form method="post" action="misc.php"><select name="forums[]" multiple="multiple">'
        f'<option value="all">All Forums</option>{options}</select></form></body></html>'
    ).encode()


def _feed(host=HOST, title="NightBazaar", titles=("Alpha dump", "Beta logs"), tags=()) -> bytes:
    items = "".join(
        f"<item><title>{t}</title><link>http://{host}/Thread-{i}</link>"
        f"<category>{tags[i] if i < len(tags) else 'Databases'}</category>"
        f"<pubDate>{ago(hours=i + 1).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate></item>"
        for i, t in enumerate(titles))
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>{title}</title>{items}</channel></rss>'.encode()


def _site(pages: dict[str, httpx.Response | Exception]):
    """Yo'l (query bilan) → javob; qolgani 404."""

    def handler(req):
        key = req.url.raw_path.decode().lstrip("/")
        got = pages.get(key, httpx.Response(404))
        if isinstance(got, Exception):
            raise got
        return got

    return handler


MYBB_PAGE = "misc.php?action=syndication"


@pytest.fixture(autouse=True)
def _tor(monkeypatch):
    monkeypatch.setattr(settings, "tor_proxy_url", "socks5h://tor:9050")
    monkeypatch.setattr(http_mod, "PAUSE_RANGE", (0.0, 0.0))
    http_mod.reset_gates()


def _paths(seen) -> list[str]:
    return [r.url.raw_path.decode().lstrip("/") for r in seen]


async def _discover(client, headers, url=HOST):
    return await client.post("/api/admin/onion/discover", json={"url": url}, headers=headers)


# ---------------------------------------------------------------- manzil
@pytest.mark.parametrize("text, base", [
    (HOST, BASE),
    (f"  DarkForums: {HOST.upper()} !", BASE),
    (f"yangi manzil http://{HOST}.", BASE),
    (f"[{BASE}]({BASE})", BASE),
    (f"https://{HOST}/index.php?x=1", f"https://{HOST}/"),
    (f"http://{HOST}/forum/index.php", f"{BASE}forum/"),
    (f"{HOST}/forum", f"{BASE}forum/"),
    (f"http://{HOST}/Thread-Some-Title", BASE),
    (f"http://{HOST}/community/threads/title.5/", f"{BASE}community/"),
    (f"http://{HOST}/forums/databases.5/", BASE),
])
def test_parse_address(text, base):
    got = parse_address(text)
    assert got.base == base and got.host == HOST and got.feed_url is None


@pytest.mark.parametrize("path, base", [
    ("forums/-/index.rss", BASE), ("blog/index.xml", f"{BASE}blog/"), ("rss", BASE), ("forum/feed/", f"{BASE}forum/"),
    ("feed.php?f=2", BASE),
])
def test_pasted_feed_link_is_recognised(path, base):
    got = parse_address(f"mana: {BASE}{path}")
    assert got.feed_url == BASE + path and got.base == base
    assert parse_address(f"{BASE}syndication.php?fid=1").feed_url is None


@pytest.mark.parametrize("text, reason", [
    ("forum manzili yo'q", "onion_reason_missing"),
    (f"http://{HOST}.ly/", "onion_reason_missing"),
    ("http://abcdefghijklmnop.onion/", "onion_reason_v2"),
    ("a" * 56 + ".onion", "onion_reason_checksum"),
    (HOST[3:], "onion_reason_checksum"),
    (f"{HOST} yoki {OTHER}", "onion_reason_multiple"),
])
def test_parse_address_errors(text, reason):
    with pytest.raises(OnionError) as err:
        parse_address(text)
    assert err.value.code == "onion_address_invalid" and err.value.reason == reason


async def test_address_error_is_translated(client, admin_headers, monkeypatch):
    seen = use_transport(monkeypatch, _site({}))
    r = await _discover(client, {**admin_headers, "Accept-Language": "en"}, "abcdefghijklmnop.onion")
    assert r.status_code == 422 and r.json()["code"] == "onion_address_invalid" and "v2" in r.json()["detail"]
    assert seen == []


# ---------------------------------------------------------------- tavsiya va lentalar
@pytest.mark.parametrize("name, category, selected", [
    ("Databases", "leak", True), ("Other Leaks", "leak", True), ("Source Codes", "leak", True),
    ("Stealer Logs", "credentials", True), ("Cracked Accounts", "credentials", True),
    ("Sellers Place", "darkweb-sale", True), ("Leaks Market", "darkweb-sale", True),
    ("Access Market", "darkweb-sale", True), ("Malware", None, True), ("Exploit & POCs", None, True),
    ("Software Vulnerabilities / Exploitation", None, True), ("Web application vulnerabilities", None, True),
    ("Doxes", None, False), ("Combolists", "credentials", False), ("Premium Databases", "leak", False),
    ("Database Discussion", "leak", False), ("Leads Market", "darkweb-sale", False),
    ("Exams Market", "darkweb-sale", False), ("Leaks Removed Content", "leak", False), ("Games", None, False),
    ("Blogs", None, False), ("Introductions", None, False),
])
def test_suggestions(name, category, selected):
    assert suggest(name) == (category, selected)


def _sec(fid, name, category):
    return Section(fid, name, None, category, True, True)


def test_build_feeds():
    feeds = build_feeds(BASE, [
        _sec("67", "Malware", None), _sec("21", "Sellers", "fraud"), _sec("10", "Databases", "leak"),
        _sec("52", "Stealer Logs", "credentials"), _sec("13", "Other Leaks", "leak"), _sec("5", "News", "apt"),
        _sec("81", "Market", "darkweb-sale"),
    ])
    assert [(f["category"], f["every_minutes"], f["url"].split("?")[1]) for f in feeds] == [
        ("leak", 0, "fid=10,13&limit=30"), ("credentials", 120, "fid=52&limit=20"),
        ("darkweb-sale", 120, "fid=81&limit=20"), ("fraud", 180, "fid=21&limit=20"), ("apt", 120, "fid=5&limit=20"),
        (None, 720, "fid=67&limit=10"),
    ]
    assert feeds[0]["section"] == "Databases / Other Leaks" and feeds[0]["url"].startswith(BASE + "syndication.php?")
    long = build_feeds(BASE, [_sec(str(i), "Very long section name " + str(i), "leak") for i in range(5)])
    assert len(long[0]["section"]) == 64
    for bad in (_sec("1&x=2", "A", None), _sec("42", "Doxes", None)):
        with pytest.raises(OnionError):
            build_feeds(BASE, [bad])


def test_dox_entries_are_dropped_from_feeds():
    body = _feed(titles=("Good one", "Private person"), tags=("Databases", "Doxes"))
    assert [i.title for i in parse_feed(body, {"url": BASE + "feed.php"}, "X", HOST)] == ["Good one"]
    assert OnionFeedConnector.config_fields == ("site",)


# ---------------------------------------------------------------- tanish
async def test_discover_mybb(client, admin_headers, monkeypatch):
    seen = use_transport(monkeypatch, _site({MYBB_PAGE: httpx.Response(200, content=_mybb(), headers=HTML)}))
    r = await _discover(client, admin_headers, f"NightBazaar: http://{HOST}/index.php")
    assert r.status_code == 200, r.text
    body = r.json()
    assert _paths(seen) == [MYBB_PAGE]
    assert body["address"] == BASE and body["engine"] == "mybb" and body["site"] == "NightBazaar"
    assert body["name"] == "NightBazaar (Tor)" and body["match"] is None and body["existing"] is None
    assert body["feed_url"] is None and body["samples"] == []
    secs = {s["id"]: s for s in body["sections"]}
    assert not {"1", "2", "3", "4", "all"} & set(secs)  # guruhlar bo'lim emas
    assert secs["9"]["group"] is None and secs["10"]["group"] == "Leaks" and secs["47"]["group"] == "Leaks"
    assert secs["42"]["allowed"] is False and secs["43"]["allowed"] is False and not secs["42"]["selected"]
    assert [s["id"] for s in body["sections"] if s["selected"]] == [
        "10", "13", "12", "52", "15", "21", "81", "82", "67", "65"]


async def test_section_list_is_limited(client, admin_headers, monkeypatch):
    tree = [(str(i), "Database " + "x" * 80, 0) for i in range(1, 320)]
    use_transport(monkeypatch, _site({MYBB_PAGE: httpx.Response(200, content=_mybb(tree), headers=HTML)}))
    sections = (await _discover(client, admin_headers)).json()["sections"]
    assert len(sections) == 300 and len(sections[0]["name"]) == 64


@pytest.mark.parametrize("path, engine, before", [
    ("forums/-/index.rss", "xenforo", 1), ("feed.php", "phpbb", 2), ("feed/", "rss", 3),
])
async def test_discover_feed_engines_in_order(client, admin_headers, monkeypatch, path, engine, before):
    body = _feed(titles=("A", "B", "C", "D"), tags=("Doxes",))
    seen = use_transport(monkeypatch, _site({path: httpx.Response(200, content=body, headers=XML)}))
    r = (await _discover(client, admin_headers)).json()
    assert r["engine"] == engine and r["feed_url"] == BASE + path and r["sections"] == []
    assert r["samples"] == ["B", "C", "D"] and r["site"] == "NightBazaar"
    assert len(seen) == before + 1 <= 4


async def test_pasted_feed_is_tried_first_and_requests_are_capped(client, admin_headers, monkeypatch):
    page = httpx.Response(200, content=b"<!DOCTYPE html><html><title>Home</title></html>", headers=HTML)
    seen = use_transport(monkeypatch, lambda req: page)
    r = await _discover(client, admin_headers, f"{BASE}custom.rss")
    assert r.status_code == 404 and r.json()["code"] == "onion_feed_not_found"
    assert _paths(seen) == ["custom.rss", MYBB_PAGE, "forums/-/index.rss", "feed.php"]
    seen.clear()
    r = await _discover(client, admin_headers)
    assert r.status_code == 404 and _paths(seen) == [MYBB_PAGE, "forums/-/index.rss", "feed.php", "feed/"]


@pytest.mark.parametrize("response", [
    httpx.Response(403),
    httpx.Response(429, headers={"retry-after": "60"}),
    httpx.Response(401),
    httpx.Response(302, headers={"location": "member.php?action=login"}),
    httpx.Response(200, headers=HTML, content=b"<html><div class='g-recaptcha'></div></html>"),
    httpx.Response(200, headers=HTML, content=b"<html><title>Forum</title><p>You are not logged in.</p>"
                                              b"<input type='password'></html>"),
])
async def test_block_signal_stops_immediately(client, admin_headers, monkeypatch, response):
    seen = use_transport(monkeypatch, lambda req: response)
    r = await _discover(client, admin_headers)
    assert r.status_code == 502 and r.json()["code"] == "onion_blocked"
    assert len(seen) == 1


async def test_redirect_to_home_is_not_followed(client, admin_headers, monkeypatch):
    seen = use_transport(monkeypatch, lambda req: httpx.Response(302, headers={"location": "/index.php"}))
    r = await _discover(client, admin_headers)
    assert r.json()["code"] == "onion_feed_not_found" and "index.php" not in _paths(seen) and len(seen) == 4


async def test_unreachable(client, admin_headers, monkeypatch):
    def down(req):
        raise httpx.ConnectTimeout("no circuit", request=req)

    seen = use_transport(monkeypatch, down)
    r = await _discover(client, admin_headers)
    assert r.status_code == 502 and r.json()["code"] == "onion_unreachable" and len(seen) == 1
    seen = use_transport(monkeypatch, lambda req: httpx.Response(502))
    assert (await _discover(client, admin_headers)).json()["code"] == "onion_unreachable" and len(seen) == 4


async def test_tor_not_configured_and_rate_limit(client, admin_headers, monkeypatch):
    seen = use_transport(monkeypatch, _site({}))
    monkeypatch.setattr(settings, "tor_proxy_url", "")
    r = await _discover(client, admin_headers)
    assert r.status_code == 503 and r.json()["code"] == "tor_not_configured" and seen == []
    monkeypatch.setattr(settings, "tor_proxy_url", "socks5h://tor:9050")
    for _ in range(5):
        assert (await _discover(client, admin_headers)).status_code == 404
    r = await _discover(client, admin_headers)
    assert r.status_code == 429 and r.json()["code"] == "too_many_requests"


async def test_admin_only(client, analyst_headers):
    for path, body in [("discover", {"url": HOST}), ("sources", {"address": BASE, "name": "ab"}),
                       ("sources/1/address", {"url": HOST})]:
        r = await client.post(f"/api/admin/onion/{path}", json=body, headers=analyst_headers)
        assert r.status_code == 403, path


# ---------------------------------------------------------------- yaratish va ko'chirish
def _create_body(**over) -> dict:
    return {"address": BASE, "name": "NightBazaar (Tor)", "site": "NightBazaar",
            "sections": [{"id": "10", "name": "Databases", "category": "leak"},
                         {"id": "52", "name": "Stealer Logs", "category": "credentials"}],
            "feed_url": None, **over}


async def _create(client, headers, **over):
    return await client.post("/api/admin/onion/sources", json=_create_body(**over), headers=headers)


async def test_create_and_collect_then_move_address(client, admin_headers, db, monkeypatch):
    r = await _create(client, admin_headers)
    assert r.status_code == 201, r.text
    out = r.json()
    assert out["kind"] == "onion_feed" and out["enabled"] and out["status"] == "never_run"
    assert out["scope"] == "global" and out["lang"] == "en" and out["translate"]
    assert not out["region_filter"] and not out["cyber_filter"] and out["reliability"] == "underground"
    assert (out["interval_seconds"], out["jitter_pct"], out["backfill_days"]) == (3600, 20, 3)
    assert out["config"]["max_requests_per_day"] == 80 and out["config"]["repost_memory"] == 500 and out["notes"]
    wait = datetime.fromisoformat(out["next_run_at"]) - datetime.now(UTC)
    assert 0 < wait.total_seconds() <= 60
    sid = out["id"]

    seen = use_transport(monkeypatch, lambda req: httpx.Response(200, content=_feed(req.url.host), headers=XML))
    first = await scheduler.run_source(sid)
    assert first.ok and first.new == 2, first.error
    assert len(seen) == 2 and all(q.url.host == HOST for q in seen)

    source = await db.get(Source, sid)
    seen_before, budget = source.state["seen"], source.state["budget"]
    assert source.state["fetched_at"] and source.baseline_done
    source.status, source.consecutive_failures, source.retry_after_seconds = "down", 5, 60
    source.down_since = ago(hours=3)
    await db.commit()

    # O'sha manzil — o'zgarishsiz
    r = await client.post(f"/api/admin/onion/sources/{sid}/address", json={"url": BASE}, headers=admin_headers)
    assert r.status_code == 200 and r.json()["consecutive_failures"] == 5

    r = await client.post(f"/api/admin/onion/sources/{sid}/address", json={"url": f"yangi: {NEW_HOST}"},
                          headers=admin_headers)
    assert r.status_code == 200, r.text
    moved = r.json()
    assert [f["url"] for f in moved["config"]["feeds"]] == [
        f["url"].replace(HOST, NEW_HOST) for f in out["config"]["feeds"]]
    assert moved["consecutive_failures"] == 0 and moved["down_since"] is None
    assert moved["retry_after_seconds"] is None and moved["baseline_done"] and moved["next_run_at"]
    await db.refresh(source)
    assert source.state["seen"] == seen_before and source.state["budget"] == budget
    assert "fetched_at" not in source.state

    seen.clear()
    again = await scheduler.run_source(sid)
    assert again.ok and again.new == 0 and len(seen) == 2 and all(q.url.host == NEW_HOST for q in seen)
    assert await db.scalar(select(func.count(EventRecord.id))) == 2


async def test_create_with_feed_url_collects(client, admin_headers, monkeypatch):
    r = await _create(client, admin_headers, sections=[], feed_url=BASE + "forums/-/index.rss", site=None)
    assert r.status_code == 201, r.text
    seen = use_transport(monkeypatch, lambda req: httpx.Response(200, content=_feed(), headers=XML))
    got = await scheduler.run_source(r.json()["id"])
    assert got.ok and got.new == 2 and _paths(seen) == ["forums/-/index.rss"]


@pytest.mark.parametrize("over, status, code", [
    ({"sections": [{"id": "42", "name": "Doxes", "category": None}]}, 422, "config_invalid"),
    ({"sections": [{"id": "x", "name": "A", "category": None}]}, 422, "config_invalid"),
    ({"sections": []}, 422, "config_invalid"),
    ({"feed_url": BASE + "feed.php"}, 422, "config_invalid"),
    ({"sections": [], "feed_url": f"http://{OTHER}/feed.php"}, 422, "config_invalid"),
    ({"address": "a" * 56 + ".onion"}, 422, "onion_address_invalid"),
    ({"name": "DarkForums (Tor)"}, 409, "source_name_taken"),
])
async def test_create_rejects(client, admin_headers, over, status, code):
    r = await _create(client, admin_headers, **over)
    assert (r.status_code, r.json()["code"]) == (status, code), r.text


async def test_taken_address_same_site_and_free_name(client, admin_headers, db, monkeypatch):
    sid = (await _create(client, admin_headers)).json()["id"]
    r = await _create(client, admin_headers, name="Boshqa")
    assert r.status_code == 409 and r.json()["code"] == "onion_address_taken"
    assert "NightBazaar (Tor)" in r.json()["detail"]

    seen = use_transport(monkeypatch, _site({MYBB_PAGE: httpx.Response(
        200, content=_mybb(title="NIGHTBAZAAR - Latest Thread Syndication"), headers=HTML)}))
    for _ in range(7):  # bazada bor manzil: tarmoq yo'q, cheklov sanalmaydi
        body = (await _discover(client, admin_headers, f"http://{HOST}/forumdisplay.php?fid=10")).json()
    assert seen == [] and body["match"] == "same_address" and body["existing"]["id"] == sid
    assert body["existing"]["address"] == BASE and body["engine"] is None and body["sections"] == []

    body = (await _discover(client, admin_headers, NEW_HOST)).json()
    assert body["match"] == "same_site" and body["existing"]["id"] == sid and body["sections"]
    assert body["name"] == "NIGHTBAZAAR (Tor)"
    body = (await client.post("/api/admin/onion/discover", json={"url": OTHER}, headers=admin_headers)).json()
    assert body["match"] == "same_site"
    db.add(Source(name="NIGHTBAZAAR (Tor)", kind="rss", config={"url": "https://example.com/rss"}))
    await db.commit()
    assert (await _discover(client, admin_headers, NEW_HOST)).json()["name"] == "NIGHTBAZAAR (Tor) 2"


async def test_move_rejects(client, admin_headers, db):
    sid = (await _create(client, admin_headers)).json()["id"]
    other = (await _create(client, admin_headers, address=f"http://{NEW_HOST}/", name="Ikkinchi")).json()["id"]
    url = "/api/admin/onion/sources/{}/address"
    r = await client.post(url.format(sid), json={"url": NEW_HOST}, headers=admin_headers)
    assert r.status_code == 409 and r.json()["code"] == "onion_address_taken" and "Ikkinchi" in r.json()["detail"]
    r = await client.post(url.format(other), json={"url": "xato"}, headers=admin_headers)
    assert r.json()["code"] == "onion_address_invalid"
    rss_id = await db.scalar(select(Source.id).where(Source.kind == "rss").limit(1))
    r = await client.post(url.format(rss_id), json={"url": OTHER}, headers=admin_headers)
    assert r.status_code == 422 and r.json()["code"] == "config_invalid"
    r = await client.post(url.format(999999), json={"url": OTHER}, headers=admin_headers)
    assert r.status_code == 404 and r.json()["code"] == "source_not_found"


# ---------------------------------------------------------------- `_pf_verify` darvozasi + mybb_index
BOARD_MESSAGE = (b"<!DOCTYPE html><html><head><title>NightBazaar</title></head><body>"
                 b"<div class='board-message'>You are either not logged in or do not have permission to view this page.</div>"
                 b"<div class='footer'>Powered By MyBB</div></body></html>")


def _pf_site(ch: dict, index: bytes):
    """PwnForums kabi: `_pf_verify` darvozasi → verify → MyBB mehmonga 403 → bosh sahifa."""

    def handler(req):
        path = req.url.raw_path.decode()
        if path.startswith("/_pf_verify/challenge"):
            return httpx.Response(200, json=ch)
        if path == "/_pf_verify/verify":
            return httpx.Response(200, json={"verified": True, "redirect": "/"},
                                  headers={"set-cookie": "pf_entry=ok; Max-Age=28800; Path=/"})
        if path.startswith("/" + MYBB_PAGE):
            if "pf_entry=ok" not in req.headers.get("cookie", ""):
                return httpx.Response(200, content=GATE_HTML, headers=HTML)  # darvoza
            return httpx.Response(403, content=BOARD_MESSAGE, headers=HTML)  # mehmonga ruxsat yo'q
        if path == "/":
            if "pf_entry=ok" not in req.headers.get("cookie", ""):
                return httpx.Response(200, content=GATE_HTML, headers=HTML)  # darvoza
            return httpx.Response(200, content=index, headers=HTML)
        return httpx.Response(404)

    return handler


async def test_discover_pf_gated_mybb_index(client, admin_headers, monkeypatch):
    seen = use_transport(monkeypatch, _pf_site(pf_challenge(6), fixture_bytes("onion_index_mybb.html")))
    r = await _discover(client, admin_headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["engine"] == "mybb_index" and body["feed_url"] == BASE and body["site"] == "NightBazaar"
    assert body["samples"] == ["Alpha Dump 100 000 Records", "Gamma Source Leak", "Beta Sample Leak"]
    assert body["sections"] == [] and body["name"] == "NightBazaar (Tor)"
    # darvoza → challenge → verify → probe qaytarildi (403 MyBB) → bosh sahifa
    assert _paths(seen) == [MYBB_PAGE, "_pf_verify/challenge?next=%2F", "_pf_verify/verify", MYBB_PAGE, ""]


async def test_create_pf_index_source_and_collect(client, admin_headers, db, monkeypatch):
    seen = use_transport(monkeypatch, _pf_site(pf_challenge(3), fixture_bytes("onion_index_mybb.html")))
    r = await client.post("/api/admin/onion/sources", headers=admin_headers,
                          json={"address": HOST, "name": "NightBazaar (Tor)", "site": "NightBazaar", "feed_url": BASE})
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    seen.clear()
    got = await scheduler.run_source(sid)
    assert got.ok and got.new == 4, got.error
    assert _paths(seen) == ["", "_pf_verify/challenge?next=%2F", "_pf_verify/verify"] + [""]
    rows = (await db.scalars(select(EventRecord))).all()
    assert {e.title for e in rows} == {"Alpha Dump 100 000 Records", "Gamma Source Leak", "Beta Sample Leak",
                                       "How to stay safe"}
    assert all(e.channel == "forum" and e.source == "NightBazaar (Tor)" for e in rows)
    assert all("dox" not in (e.summary or "").lower() for e in rows)
