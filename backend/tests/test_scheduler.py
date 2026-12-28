"""Bosqich 2: jadval (jitter, backoff), baseline, sog'liq holatlari, 304, URL tekshiruvi, SSRF, advisory lock."""

from __future__ import annotations

import asyncio
import contextlib
import random
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import func, select, update

from app.core.db import engine
from app.models import Category, EventRecord, Source, SourceRun
from app.services.connectors.base import CONNECTORS, Connector, FetchResult, register
from app.services.events import scheduler
from tests.helpers import ago, fixture_bytes, rss, use_transport

# kz.kursiv.media /feed/ (2026-12-11 dan) qaytaradigan JS proof-of-work challenge sahifasining qisqartirilgan nusxasi:
# boshida ~9 KB base64 spinner — challenge belgilari 6 KB dan keyin keladi (haqiqiy sahifadagidek)
JS_POW_CHALLENGE = (
    '<html><head><meta name="robots" content="noindex, noarchive" /></head><body><div class="gorizontal-vertikal">'
    '<img src="data:image/gif;base64,' + "R0lGODlhQgBCAPMAAP///wAAAExMTHp6etzc3KCgoPj4+BwcHMLCwgAAAAAA" * 150 + '" /></div>'
    "<script>function get_jhash(b) {var x = 123456789;var i = 0; var k = 0;for (i = 0; i < 1677696; i++) "
    "{x = ((x + b) ^ (x + (x % 3) + (x % 17) + b) ^ i) % 16776960;}return k;}"
    'var p = get_param("__js_p_", "int", 3);</script></body></html>'
)


# ---------------------------------------------------------------- jadval matematikasi
def test_jitter_bounds():
    rng = random.Random(1)
    vals = [scheduler.jittered(600, 20, rng) for _ in range(2000)]
    assert min(vals) >= 480 and max(vals) <= 720
    assert max(vals) - min(vals) > 200  # haqiqatan tarqalgan
    assert scheduler.jittered(600, 0, rng) == 600


def test_backoff_growth_cap_and_retry_after():
    rng = random.Random(2)
    d1 = scheduler.backoff_delay(600, 1, rng=rng)
    d3 = scheduler.backoff_delay(600, 3, rng=rng)
    assert 480 <= d1 <= 720 and 1920 <= d3 <= 2880
    assert scheduler.backoff_delay(600, 30, rng=rng) <= scheduler.MAX_BACKOFF
    assert scheduler.backoff_delay(600, 1, retry_after=7200, rng=rng) >= 7200


def test_backoff_cap_depends_on_why_the_source_failed():
    """Sayt ishlamasa (timeout, DNS, 5xx) — ≤ 1 soat; blok / limit — ≤ 6 soat; hech qachon intervaldan tez emas."""
    from app.services.connectors.base import ConnectorError, RateLimited, SourceBlocked

    down, blocked, limited = ConnectorError("HTTP 503", 503), SourceBlocked("HTTP 403", 403), RateLimited("429", 429)
    assert scheduler.backoff_cap(down, 600) == scheduler.DOWN_MAX_BACKOFF == 3600
    assert scheduler.backoff_cap(blocked, 600) == scheduler.backoff_cap(limited, 600) == scheduler.MAX_BACKOFF
    assert scheduler.backoff_cap(down, 21600) == 21600 and scheduler.backoff_cap(blocked, 86400) == 86400
    rng = random.Random(4)
    many = [scheduler.backoff_delay(600, n, rng=rng, cap=3600) for n in (6, 50, 10_000)]
    assert all(2880 <= d <= 3600 for d in many)
    assert scheduler.backoff_delay(600, 6, retry_after=7200, rng=rng, cap=3600) >= 7200  # sayt so'ragani ustun


def test_initial_offset_within_interval():
    rng = random.Random(3)
    offs = [scheduler.initial_offset(900, rng) for _ in range(500)]
    assert 0 <= min(offs) and max(offs) <= 900 and max(offs) > 600


# ---------------------------------------------------------------- yordamchi
async def _source(db, **kw) -> Source:
    defaults = dict(name="Test RSS", kind="rss", config={"url": "https://feed.example/rss"}, lang="en",
                    interval_seconds=600, jitter_pct=20, backfill_days=14, enabled=True)
    defaults.update(kw)
    s = Source(**defaults)
    db.add(s)
    await db.commit()
    await db.refresh(s)
    return s


async def _reload(db, s: Source) -> Source:
    await db.refresh(s)
    return s


# ---------------------------------------------------------------- baseline, 304, yangi element
async def test_baseline_then_not_modified_then_new(db, monkeypatch, client, analyst_headers):
    leak = await db.scalar(select(Category).where(Category.slug == "leak"))
    s = await _source(db, category_id=leak.id)
    feed = {"body": rss([
        ("Recent leak", "https://feed.example/a", ago(days=2)),
        ("Old leak", "https://feed.example/b", ago(days=40)),
        ("Bad link", "javascript:alert(1)", ago(days=1)),
    ]), "etag": '"v1"'}

    def handler(req: httpx.Request) -> httpx.Response:
        if req.headers.get("if-none-match") == feed["etag"]:
            return httpx.Response(304)
        return httpx.Response(200, content=feed["body"], headers={"ETag": feed["etag"], "content-type": "application/rss+xml"})

    use_transport(monkeypatch, handler)

    before = datetime.now(UTC)
    r = await scheduler.run_source(s.id)
    assert r.ok and r.outcome == "ok" and r.new == 1
    s = await _reload(db, s)
    assert s.status == "ok" and s.baseline_done and s.etag == '"v1"' and s.consecutive_failures == 0
    assert before + timedelta(seconds=480) <= s.next_run_at <= datetime.now(UTC) + timedelta(seconds=720)
    ev = (await db.scalars(select(EventRecord))).all()
    assert [e.title for e in ev] == ["Recent leak"]
    assert ev[0].is_baseline and ev[0].notified and ev[0].category == "leak" and ev[0].source_id == s.id

    # baseline hodisa o'qilmagan hisoblanmaydi
    n = await client.get("/api/notifications", headers=analyst_headers)
    assert n.json()["unread"] == 0 and n.json()["items"] == []

    r = await scheduler.run_source(s.id)
    assert r.ok and r.outcome == "not_modified" and r.new == 0

    feed["body"] = rss([("Fresh leak", "https://feed.example/c", ago(hours=1)),
                        ("Recent leak", "https://feed.example/a", ago(days=2))])
    feed["etag"] = '"v2"'
    r = await scheduler.run_source(s.id)
    assert r.new == 1
    fresh = await db.scalar(select(EventRecord).where(EventRecord.title == "Fresh leak"))
    assert not fresh.is_baseline and not fresh.notified
    n = await client.get("/api/notifications", headers=analyst_headers)
    assert n.json()["unread"] == 1

    runs = (await db.scalars(select(SourceRun.outcome).order_by(SourceRun.id))).all()
    assert runs == ["ok", "not_modified", "ok"]


# ---------------------------------------------------------------- xatolar va sog'liq
async def test_failures_backoff_down_and_recovery(db, monkeypatch):
    s = await _source(db)
    mode = {"code": 500}

    def handler(req):
        if mode["code"] == 200:
            return httpx.Response(200, content=rss([("Item", "https://feed.example/1", ago(hours=1))]))
        return httpx.Response(mode["code"])

    use_transport(monkeypatch, handler)
    statuses, delays = [], []
    for _ in range(3):
        t0 = datetime.now(UTC)
        r = await scheduler.run_source(s.id)
        s = await _reload(db, s)
        statuses.append(s.status)
        delays.append((s.next_run_at - t0).total_seconds())
    assert statuses == ["degraded", "degraded", "down"]
    assert s.consecutive_failures == 3 and s.down_since is not None
    assert delays[2] > delays[0] * 2.5  # eksponensial
    assert "HTTP 500" in s.last_error

    mode["code"] = 200
    r = await scheduler.run_source(s.id)
    s = await _reload(db, s)
    # ko'p xatodan keyin muvaffaqiyat: oxirgi 10 urinishda 3 xato → "degraded" (flapping), lekin ishlayapti
    assert r.ok and s.consecutive_failures == 0 and s.down_since is None
    assert s.status in ("ok", "degraded") and s.last_success_at is not None


async def _healthy_source(db, monkeypatch, mode, **kw) -> Source:
    """Bir marta muvaffaqiyatli yig'ilgan ("ok") manba; keyingi javoblarni `mode["fail"]` belgilaydi (None — ishlaydi)."""
    from app.services.connectors import http

    def handler(req):
        if callable(mode["fail"]):
            return mode["fail"](req)
        return httpx.Response(200, content=rss([("Item", "https://feed.example/1", ago(hours=1))]),
                              headers={"content-type": "application/rss+xml"})

    mode["fail"] = None
    s = await _source(db, **kw)
    use_transport(monkeypatch, handler)
    assert (await scheduler.run_source(s.id)).ok
    s = await _reload(db, s)
    assert s.status == "ok" and s.last_outcome == "ok"
    http.reset_gates()  # DNS keshi ham tozalanadi — keyingi so'rov xostni qayta aniqlaydi
    return s


def _raise(exc_type):
    def fail(req):
        raise exc_type("boom", request=req)
    return fail


@pytest.mark.parametrize("fail", [
    "dns", _raise(httpx.ConnectError), _raise(httpx.ConnectTimeout), _raise(httpx.ReadTimeout),
    lambda req: httpx.Response(522), lambda req: httpx.Response(500),
    lambda req: httpx.Response(200, html="<!DOCTYPE html><html><body>Texnik ishlar</body></html>"),
], ids=["dns", "connect", "connect-timeout", "read-timeout", "522", "500", "html"])
async def test_single_transient_failure_is_rechecked_before_any_verdict(db, monkeypatch, fail):
    """Hostdagi DNS har 20 daqiqada ~30 s qotardi (2026-12): har safar 4-5 ta sog'lom manba butun interval davomida
    "degraded" bo'lib turardi. Bitta o'tkinchi xato holatni o'zgartirmaydi — 60–90 s dan keyin qayta tekshiriladi."""
    import socket

    from app.services.connectors import http

    mode: dict = {}
    s = await _healthy_source(db, monkeypatch, mode, interval_seconds=21600)
    if fail == "dns":
        def no_dns(host):
            raise socket.gaierror(-3, "Temporary failure in name resolution")
        good = http.RESOLVER
        monkeypatch.setattr(http, "RESOLVER", no_dns)
    else:
        mode["fail"] = fail
    r = await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert not r.ok and r.outcome == "error"
    assert s.status == r.status == "ok" and s.consecutive_failures == 0 and s.down_since is None
    # xato yashirilmaydi: manbada ham, tarixda ham bor
    run = await db.scalar(select(SourceRun).where(SourceRun.source_id == s.id).order_by(SourceRun.id.desc()))
    assert s.last_outcome == "error" and s.last_error and not run.ok and run.error == s.last_error
    lo, hi = scheduler.RECHECK_DELAY
    assert lo <= (s.next_run_at - s.last_check_at).total_seconds() <= hi and lo <= run.wait_seconds + 1 <= hi + 1

    if fail == "dns":
        monkeypatch.setattr(http, "RESOLVER", good)
    mode["fail"] = None
    assert (await scheduler.run_source(s.id)).ok
    s = await _reload(db, s)
    assert s.status == "ok" and s.last_error is None and s.last_outcome == "ok"
    assert (s.next_run_at - s.last_check_at).total_seconds() >= 0.8 * 21600  # yana odatiy jadval


async def test_real_outage_is_still_reported_after_the_recheck(db, monkeypatch):
    """Qayta tekshiruv ham xato bo'lsa — avvalgi qoidalar: degraded, degraded, down; backoff interval'dan boshlanadi."""
    mode: dict = {}
    s = await _healthy_source(db, monkeypatch, mode)
    mode["fail"] = lambda req: httpx.Response(503)
    statuses, waits, failures = [], [], []
    for _ in range(4):
        await scheduler.run_source(s.id)
        s = await _reload(db, s)
        statuses.append(s.status)
        failures.append(s.consecutive_failures)
        waits.append((s.next_run_at - s.last_check_at).total_seconds())
    assert statuses == ["ok", "degraded", "degraded", "down"] and failures == [0, 1, 2, 3]
    assert s.down_since is not None
    assert waits[0] <= 90 and 480 <= waits[1] <= 720 and 960 <= waits[2] <= 1440 and 1920 <= waits[3] <= 2880


@pytest.mark.parametrize("code,status", [(403, "blocked"), (429, "degraded"), (401, "auth_missing"), (404, "degraded")])
async def test_refusals_are_not_rechecked_quickly(db, monkeypatch, code, status):
    """Sayt aniq rad etsa (blok, limit, kalit, sahifa yo'q) — tez takrorlash yo'q, holat darhol ko'rinadi."""
    mode: dict = {}
    s = await _healthy_source(db, monkeypatch, mode)
    mode["fail"] = lambda req: httpx.Response(code)
    await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert s.status == status and s.consecutive_failures == 1
    assert (s.next_run_at - s.last_check_at).total_seconds() >= 480


async def test_flapping_source_is_still_degraded(db, monkeypatch):
    """Navbatma-navbat xato / ishlaydi: har xato alohida o'tkinchi, lekin oxirgi 10 yurishda 3 ta — "degraded"."""
    mode: dict = {}
    s = await _healthy_source(db, monkeypatch, mode)
    seen = []
    for _ in range(3):
        for fail in (lambda req: httpx.Response(500), None):
            mode["fail"] = fail
            await scheduler.run_source(s.id)
        seen.append((await _reload(db, s)).status)
    assert seen == ["ok", "ok", "degraded"]


async def test_recheck_is_never_slower_than_the_source_interval(db, monkeypatch):
    mode: dict = {}
    s = await _healthy_source(db, monkeypatch, mode, interval_seconds=60)
    monkeypatch.setattr(scheduler, "RECHECK_DELAY", (90.0, 90.0))
    mode["fail"] = lambda req: httpx.Response(500)
    await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert (s.next_run_at - s.last_check_at).total_seconds() <= 60


async def test_long_outage_is_rechecked_hourly_and_banner_clears(db, monkeypatch, client, analyst_headers):
    """Sputnik Кыргызстан ssenariysi: DNS xatosi → timeout'lar → 503 (soatlab). Kutish 1 soatdan oshmaydi (avval
    6 soatgacha o'sardi — sayt tiklangach ham banner soatlab "ishlamayapti · qayta urinish 2 soatdan keyin" edi);
    sayt tiklangan zahoti manba ishlaydi va banner yo'qoladi. Blok (403) esa uzoqroq kutadi."""
    import socket

    from app.services.connectors import http

    s = await _source(db, name="Outage feed", interval_seconds=600)
    blocked = await _source(db, name="Blocked feed", config={"url": "https://blocked.example/rss"}, interval_seconds=600)
    mode = {"now": "dns"}

    def handler(req):
        if req.url.host == "blocked.example":
            return httpx.Response(403, text="forbidden")
        if mode["now"] == "timeout":
            raise httpx.ConnectTimeout("timed out", request=req)
        if mode["now"] == "503":
            return httpx.Response(503, text="Service Unavailable")
        return httpx.Response(200, content=rss([("Back", "https://feed.example/back", ago(minutes=5))]),
                              headers={"content-type": "application/rss+xml"})

    def resolver(host):
        if mode["now"] == "dns" and host == "feed.example":
            raise socket.gaierror(-2, "Name or service not known")
        return ["93.184.216.34"]

    use_transport(monkeypatch, handler)
    monkeypatch.setattr(http, "RESOLVER", resolver)
    waits = []
    for step in ["dns", "timeout", "timeout", "timeout", "503", "503", "503", "503"]:
        mode["now"] = step
        r = await scheduler.run_source(s.id)
        s = await _reload(db, s)
        assert not r.ok
        waits.append((s.next_run_at - s.last_check_at).total_seconds())
    assert s.status == "down" and s.consecutive_failures == 8 and s.last_http_status == 503
    assert max(waits) <= scheduler.DOWN_MAX_BACKOFF and min(waits[3:]) >= 0.8 * scheduler.DOWN_MAX_BACKOFF
    body = (await client.get("/api/events/status", headers=analyst_headers)).json()
    assert body["failing_total"] == 1 and body["failing"][0]["name"] == "Outage feed"

    for _ in range(4):
        await scheduler.run_source(blocked.id)
    blocked = await _reload(db, blocked)
    assert blocked.status == "blocked"
    assert (blocked.next_run_at - blocked.last_check_at).total_seconds() > scheduler.DOWN_MAX_BACKOFF

    mode["now"] = "ok"
    r = await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert r.ok and r.new == 1 and s.down_since is None and s.status in ("ok", "degraded")
    body = (await client.get("/api/events/status", headers=analyst_headers)).json()
    assert [f["name"] for f in body["failing"]] == ["Blocked feed"]


@pytest.mark.parametrize("response,expected_status,expected_outcome", [
    (lambda: httpx.Response(403), "blocked", "blocked"),
    (lambda: httpx.Response(429, headers={"Retry-After": "7200"}), "blocked", "rate_limited"),
    (lambda: httpx.Response(200, html="<html><title>Just a moment...</title>challenge-platform</html>"),
     "blocked", "blocked"),
    # JS proof-of-work challenge (`__js_p_` cookie + `get_jhash`) — kz.kursiv.media /feed/ 2026-12-11 dan shuni beradi
    (lambda: httpx.Response(200, html=JS_POW_CHALLENGE), "blocked", "blocked"),
    (lambda: httpx.Response(401), "auth_missing", "auth_missing"),
])
async def test_blocked_and_rate_limited(db, monkeypatch, response, expected_status, expected_outcome):
    s = await _source(db)
    use_transport(monkeypatch, lambda req: response())
    t0 = datetime.now(UTC)
    r = await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert not r.ok and r.outcome == expected_outcome and s.status == expected_status
    assert s.last_outcome == expected_outcome
    run = await db.scalar(select(SourceRun).where(SourceRun.source_id == s.id))
    assert run.wait_seconds == r.wait_seconds and r.wait_seconds > 0
    if expected_outcome == "rate_limited":
        assert s.next_run_at >= t0 + timedelta(seconds=7200)
        assert s.retry_after_seconds == r.retry_after_seconds == run.retry_after_seconds == 7200
        assert r.wait_seconds >= 7200
    else:
        assert s.retry_after_seconds is None and run.retry_after_seconds is None


async def test_rss_url_returning_plain_html_is_a_clear_error(db, monkeypatch):
    # Lenta manzili oddiy HTML sahifa qaytarsa (challenge emas) — SAXParseException o'rniga tushunarli sabab
    s = await _source(db)
    use_transport(monkeypatch, lambda req: httpx.Response(
        200, html="<!DOCTYPE html><html><head><title>Bosh sahifa</title></head><body><p>Yangiliklar</p></body></html>"))
    r = await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert not r.ok and r.outcome == "error" and s.status == "degraded"  # bitta xato — hali "down" emas
    assert "RSS o'rniga HTML sahifa" in s.last_error


async def test_rate_limit_wait_visible_then_cleared(db, monkeypatch, client, admin_headers):
    """429 + Retry-After: admin API'da sabab, sayt so'ragan kutish va rejalashtirilgan kutish; muvaffaqiyatdan keyin tozalanadi."""
    s = await _source(db, interval_seconds=60, jitter_pct=0)
    resp = {"r": httpx.Response(429, headers={"Retry-After": "300"})}
    use_transport(monkeypatch, lambda req: resp["r"])
    r = await scheduler.run_source(s.id)
    assert r.outcome == "rate_limited" and r.retry_after_seconds == 300 and 300 <= r.wait_seconds <= 301

    body = (await client.get(f"/api/admin/sources/{s.id}", headers=admin_headers)).json()
    # bitta qisqa cheklov (Retry-After 5 daq) — vaqtinchalik: "degraded", "ishlamayapti" emas
    assert body["status"] == "degraded" and body["last_outcome"] == "rate_limited"
    assert body["retry_after_seconds"] == 300 and body["last_http_status"] == 429
    runs = (await client.get(f"/api/admin/sources/{s.id}/runs", headers=admin_headers)).json()
    assert runs[0]["retry_after_seconds"] == 300 and runs[0]["wait_seconds"] == r.wait_seconds

    resp["r"] = httpx.Response(200, content=rss([("Fresh", "https://feed.example/x", ago(hours=1))]),
                               headers={"content-type": "application/rss+xml"})
    r = await scheduler.run_source(s.id)
    assert r.ok and r.retry_after_seconds is None and r.wait_seconds == 60
    body = (await client.get(f"/api/admin/sources/{s.id}", headers=admin_headers)).json()
    assert body["last_outcome"] == "ok" and body["retry_after_seconds"] is None


async def test_auth_missing_without_request(db, monkeypatch):
    @register
    class _Keyed(Connector):
        kind = "test_keyed"
        key = "required"
        default_key_env = "TEST_DUMMY_API_KEY"

        async def fetch(self, ctx):  # pragma: no cover - chaqirilmasligi kerak
            return FetchResult([])

    try:
        s = await _source(db, kind="test_keyed", config={})
        seen = use_transport(monkeypatch, lambda req: httpx.Response(200))
        r = await scheduler.run_source(s.id)
        s = await _reload(db, s)
        assert r.outcome == "auth_missing" and s.status == "auth_missing" and seen == []
        assert "TEST_DUMMY_API_KEY" in s.last_error
        assert (s.next_run_at - datetime.now(UTC)).total_seconds() >= scheduler.AUTH_RECHECK - 5
    finally:
        CONNECTORS.pop("test_keyed", None)


async def test_ssrf_private_address_refused(db, monkeypatch):
    s = await _source(db, config={"url": "https://internal.example/rss"})
    seen = use_transport(monkeypatch, lambda req: httpx.Response(200, content=b""))
    r = await scheduler.run_source(s.id)
    assert not r.ok and "Ichki" in (r.error or "") and seen == []


async def test_slow_source_is_degraded(db, monkeypatch):
    s = await _source(db)
    use_transport(monkeypatch, lambda req: httpx.Response(200, content=rss([("x", "https://feed.example/x", ago(hours=1))])))
    monkeypatch.setattr(scheduler, "SLOW_MS", -1)
    await scheduler.run_source(s.id)
    assert (await _reload(db, s)).status == "degraded"


async def test_stale_feed_is_degraded(db, monkeypatch):
    s = await _source(db)
    use_transport(monkeypatch, lambda req: httpx.Response(200, content=rss([("x", "https://feed.example/x", ago(days=60))])))
    await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert s.status == "degraded" and s.last_new_items == 0


async def test_quiet_feed_is_ok_when_connector_skips_stale_check(db, monkeypatch):
    # run_source ulagich bayrog'ini (`stale_check`) haqiqatan uzatadi: Telegram kabi ulagichda jimlik nosozlik emas
    from app.services.connectors.rss import RssConnector

    monkeypatch.setattr(RssConnector, "stale_check", False)
    s = await _source(db)
    use_transport(monkeypatch, lambda req: httpx.Response(200, content=rss([("x", "https://feed.example/x", ago(days=60))])))
    await scheduler.run_source(s.id)
    assert (await _reload(db, s)).status == "ok"


@pytest.mark.parametrize("newest_post_days,status", [(0, "ok"), (30, "degraded")])
async def test_tracker_staleness_is_judged_by_the_whole_feed(db, monkeypatch, newest_post_days, status):
    """RansomLook har kuni yangilanadi, lekin Markaziy Osiyo qurboni 14 kundan beri yo'q edi — manba "degraded" bo'lib
    turardi. Endi lentaning o'zi (mintaqa filtridan oldin) tekshiriladi: lenta haqiqatan to'xtasa — baribir "degraded"."""
    def post(title, when):
        return {"post_title": title, "group_name": "qilin", "discovered": when.strftime("%Y-%m-%d %H:%M:%S.%f"),
                "description": "", "link": None}

    s = await _source(db, kind="ransomlook", config={"countries": ["KZ"]})
    newest = ago(days=newest_post_days, hours=1)
    use_transport(monkeypatch, lambda req: httpx.Response(200, json=[
        post("Elsewhere Inc (elsewhere.com)", newest), post("Acme Steel (acme.kz)", ago(days=40))]))
    r = await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert r.ok and r.items == 1 and s.status == status
    assert abs((s.newest_item_at - newest).total_seconds()) < 1


# ---------------------------------------------------------------- sog'liq: stale_check
def _health(config, *, newest_days=200, latency_ms=500, failures=0, **kw):
    now = datetime.now(UTC)
    return scheduler._health_after_success(Source(config=config), latency_ms, now - timedelta(days=newest_days), now,
                                           failures, **kw)


def test_connector_stale_check_flags():
    from app.services.connectors.rss import RssConnector
    from app.services.connectors.telegram_user import TelegramUserConnector
    assert TelegramUserConnector.stale_check is False and RssConnector.stale_check is True
    # faqat mintaqa bo'yicha so'raladigan API'lar: lentaning umumiy yangiligi ko'rinmaydi, jimlik — nosozlik emas
    assert CONNECTORS["ransomware_live_pro"].stale_check is False and CONNECTORS["cloudflare_radar"].stale_check is False


def test_quiet_telegram_chat_is_ok():
    assert _health({"chat": "x"}, stale_check=False) == "ok"


def test_quiet_chat_with_explicit_stale_after_days_is_degraded():
    assert _health({"chat": "x", "stale_after_days": 30}, stale_check=False) == "degraded"
    assert _health({"chat": "x", "stale_after_days": 365}, stale_check=False) == "ok"


def test_default_connector_old_newest_is_degraded():
    assert _health({"url": "https://feed.example/rss"}) == "degraded"


def test_quiet_telegram_chat_still_degraded_when_slow_or_failing():
    assert _health({"chat": "x"}, stale_check=False, latency_ms=10, slow_ms=5) == "degraded"
    assert _health({"chat": "x"}, stale_check=False, failures=3) == "degraded"
    assert _health({"chat": "x"}, stale_check=False, failures=2) == "ok"


# ---------------------------------------------------------------- takrorlar: also_reported_by
async def test_news_duplicate_merged_into_also_reported_by(db, monkeypatch):
    a = await _source(db, name="Source A", config={"url": "https://a.example/rss"}, baseline_done=True)
    b = await _source(db, name="Source B", config={"url": "https://b.example/rss"}, baseline_done=True)
    title_a = "Хакеры атаковали систему лесного хозяйства Узбекистана"
    title_b = "Систему лесного хозяйства Узбекистана атаковали хакеры"
    use_transport(monkeypatch, lambda req: httpx.Response(200, content=rss(
        [(title_a if req.url.host == "a.example" else title_b, f"https://{req.url.host}/1", ago(hours=2))])))
    await scheduler.run_source(a.id)
    r = await scheduler.run_source(b.id)
    assert r.new == 0 and r.merged == 1
    ev = (await db.scalars(select(EventRecord))).all()
    assert len(ev) == 1 and ev[0].source == "Source A"
    assert [x["source"] for x in ev[0].also_reported_by] == ["Source B"]
    assert ev[0].countries == ["UZ"]


async def test_ransomware_cross_source_dedup(db, monkeypatch):
    import json

    data = json.loads(fixture_bytes("ransomware_live_recent.json"))
    data.append({"victim": "Example Bank", "group": "lockbit5", "country": "KZ", "domain": "examplebank.kz",
                 "discovered": ago(hours=3).isoformat(), "url": "https://www.ransomware.live/id/x"})
    rl = await _source(db, name="RL test", kind="ransomware_live", config={"countries": ["KZ"]},
                       baseline_done=True)
    use_transport(monkeypatch, lambda req: httpx.Response(200, json=data))
    r = await scheduler.run_source(rl.id)
    assert r.ok and r.new == 1
    ev = await db.scalar(select(EventRecord))
    assert ev.title == "[lockbit5] Example Bank (KZ)" and ev.actor == "lockbit5" and ev.countries == ["KZ"]
    assert ev.channel == "api" and ev.category == "ransomware" and ev.severity == "critical"
    assert ev.extra["dedup_key"] == "victim:examplebank.kz"

    # ikkinchi manba (boshqa nom) xuddi shu qurbonni xabar qilsa — yangi qator yo'q
    other = await _source(db, name="RL mirror", kind="ransomware_live", config={"countries": ["KZ"]},
                          baseline_done=True)
    r = await scheduler.run_source(other.id)
    assert r.new == 0 and r.merged == 1
    await db.refresh(ev)
    assert [x["source"] for x in ev.also_reported_by] == ["RL mirror"]


# ---------------------------------------------------------------- yozib olingan javoblar
async def test_recorded_uzcert_feed(db, monkeypatch):
    s = await _source(db, name="UZCERT test", config={"url": "https://uzcert.uz/rss", "default_countries": ["UZ"]},
                      backfill_days=3650)
    use_transport(monkeypatch, lambda req: httpx.Response(200, content=fixture_bytes("uzcert_rss.xml"),
                                                          headers={"content-type": "application/rss+xml"}))
    r = await scheduler.run_source(s.id)
    assert r.ok and r.items >= 10 and r.new == r.items
    ev = (await db.scalars(select(EventRecord))).all()
    assert all(e.countries == ["UZ"] and e.url.startswith("https://") for e in ev)


async def test_recorded_google_news(db, monkeypatch):
    s = await _source(db, name="GN test", kind="google_news",
                      config={"query": "(Uzbekistan OR Kazakhstan) hackers when:7d"}, backfill_days=3650)
    seen = use_transport(monkeypatch, lambda req: httpx.Response(200, content=fixture_bytes("google_news.xml")))
    r = await scheduler.run_source(s.id)
    assert r.ok and r.items > 0
    assert seen[0].url.host == "news.google.com" and "q=" in str(seen[0].url)
    ev = (await db.scalars(select(EventRecord))).all()
    assert ev and all(e.source.endswith("(Google News)") and e.source_id == s.id for e in ev)
    assert all(" - " + e.source.replace(" (Google News)", "") not in e.title for e in ev)


# ---------------------------------------------------------------- rejalashtirish va lock
async def test_schedule_unplanned_spreads(db):
    # Migratsiyalar 0014 / 0016 ba'zi manbalarni `now() + random() * 10 min` ga oldindan rejalashtiradi (seed nusxasi
    # shu holatda) — 5 daqiqalik manbada bu interval chegarasidan oshib, test tasodifan yiqilardi. Test faqat
    # rejasiz manbalarni taqsimlashni tekshiradi, shuning uchun hammasini rejasiz holatdan boshlaymiz.
    await db.execute(update(Source).values(next_run_at=None))
    await db.commit()
    n = await scheduler.schedule_unplanned()
    assert n > 0
    now = datetime.now(UTC)
    rows = (await db.scalars(select(Source).where(Source.enabled))).all()
    assert n == len(rows)
    assert all(r.next_run_at is not None for r in rows)
    assert all(r.next_run_at <= now + timedelta(seconds=r.interval_seconds + 5) for r in rows)
    assert len({r.next_run_at for r in rows}) == len(rows)  # bir vaqtga to'planmagan
    due = await scheduler.due_sources(now + timedelta(days=2))
    assert len(due) == min(50, len(rows))


async def test_advisory_lock_single_holder():
    c1 = await engine.connect()
    c2 = await engine.connect()
    try:
        assert await scheduler.try_lock(c1) is True
        assert await scheduler.try_lock(c2) is False
    finally:
        await c1.close()
        await c2.close()


def _keep_scheduler_state(monkeypatch):
    """Sikl testlari umumiy `scheduler.state` ni o'zgartiradi — test oxirida asl qiymatlar qaytadi."""
    for name in ("running", "lock_held", "started_at", "last_tick", "last_error", "_task"):
        monkeypatch.setattr(scheduler.state, name, getattr(scheduler.state, name))


async def test_loop_survives_transient_db_error(monkeypatch):
    """2026-12-11: internet uzilib DB pool to'lganda `due_sources` TimeoutError berdi va sikl butunlay to'xtadi —
    yangiliklar ~24 soat yig'ilmadi. Endi xatoli qadam o'tkaziladi, sikl lock'ni ushlab davom etadi."""
    from sqlalchemy.exc import TimeoutError as PoolTimeout

    _keep_scheduler_state(monkeypatch)
    calls: list[datetime] = []

    async def flaky_due(now, limit=50):
        calls.append(now)
        if len(calls) <= 2:
            raise PoolTimeout("QueuePool limit of size 5 overflow 10 reached, connection timed out")
        return []

    async def noop(*_a, **_k):
        return None

    monkeypatch.setattr(scheduler, "due_sources", flaky_due)
    monkeypatch.setattr(scheduler, "translation_tick", noop)
    monkeypatch.setattr(scheduler, "housekeeping", noop)
    monkeypatch.setattr(scheduler, "start_media_tick", lambda: None)
    monkeypatch.setattr(scheduler, "STARTUP_DELAY", 0)
    monkeypatch.setattr(scheduler, "TICK_RANGE", (0.01, 0.01))
    task = asyncio.create_task(scheduler._loop())
    try:
        for _ in range(500):
            if len(calls) >= 4 or task.done():
                break
            await asyncio.sleep(0.01)
        assert not task.done()  # xatodan keyin sikl tirik
        assert len(calls) >= 4 and scheduler.state.running and scheduler.state.lock_held
        assert "TimeoutError" in (scheduler.state.last_error or "")
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
    assert not scheduler.state.running and not scheduler.state.lock_held  # stop: lock bo'shatildi


@pytest.mark.parametrize("exc", [RuntimeError("kutilmagan"), asyncio.CancelledError()], ids=["error", "stray-cancel"])
async def test_supervisor_restarts_loop_unless_stopped(monkeypatch, exc):
    """Sikldan chiqib ketgan xato (hatto hech kim so'ramagan CancelledError) yig'uvchini to'xtatmaydi — sikl qayta
    ishga tushadi; faqat vazifani bekor qilish (stop) to'xtatadi."""
    _keep_scheduler_state(monkeypatch)
    runs: list[int] = []

    async def fake_loop():
        runs.append(1)
        if len(runs) == 1:
            raise exc
        await asyncio.Event().wait()

    monkeypatch.setattr(scheduler, "_loop", fake_loop)
    monkeypatch.setattr(scheduler, "LOOP_RESTART_SECONDS", 0.01)
    task = asyncio.create_task(scheduler._supervise())
    for _ in range(300):
        if len(runs) >= 2 or task.done():
            break
        await asyncio.sleep(0.01)
    assert len(runs) == 2 and not task.done()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(0.05)
    assert len(runs) == 2  # to'xtatilgandan keyin qayta ishga tushmadi


async def test_start_and_stop_run_the_supervised_loop(monkeypatch):
    _keep_scheduler_state(monkeypatch)
    started = asyncio.Event()

    async def fake_loop():
        started.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(scheduler, "_loop", fake_loop)
    monkeypatch.setattr(scheduler.settings, "events_poll_enabled", True)
    scheduler.start()
    try:
        await asyncio.wait_for(started.wait(), 2)
        assert scheduler.state._task is not None and not scheduler.state._task.done()
    finally:
        await scheduler.stop()
    assert scheduler.state._task is None


async def test_cloudflare_522_named_in_events_status(db, monkeypatch, client, analyst_headers):
    """Bitta manbaning 522 xatosi "yig'uvchi xatosi" emas: Events holatida manba nomi, sabab va qayta urinish vaqti."""
    s = await _source(db, name="CF site")
    await _source(db, name="Off site", enabled=False, status="down", last_error="HTTP 500")  # o'chiq — ko'rsatilmaydi
    await _source(db, name="Limited site", status="blocked", last_outcome="rate_limited", last_error="So'rovlar cheklandi",
                  retry_after_seconds=300, last_check_at=datetime.now(UTC) - timedelta(hours=1))
    use_transport(monkeypatch, lambda req: httpx.Response(522, text="origin timeout"))
    for _ in range(scheduler.DOWN_AFTER):
        r = await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert s.status == "down" and s.last_http_status == 522
    assert s.last_error == "HTTP 522 — Cloudflare: sayt serveri javob bermadi (ulanish vaqti tugadi)" == r.error

    body = (await client.get("/api/events/status", headers=analyst_headers)).json()
    assert body["failing_total"] == 2
    first, second = body["failing"]
    assert (first["name"], first["status"], first["http_status"]) == ("CF site", "down", 522)
    assert first["error"].startswith("HTTP 522 — Cloudflare") and first["next_run_at"] and first["since"]
    assert (second["name"], second["outcome"], second["retry_after_seconds"]) == ("Limited site", "rate_limited", 300)
    assert body["last_error"] == f"CF site: {s.last_error}"


async def test_occasional_429_is_not_reported_as_a_broken_source(db, monkeypatch, client, analyst_headers):
    """Google News kabi xost ba'zan 429 qaytaradi (Retry-After'siz): bitta-ikkita — "degraded", banner'da yo'q;
    ketma-ket DOWN_AFTER marta — "blocked" va banner'da."""
    s = await _source(db, name="Rate limited feed", interval_seconds=1800)
    use_transport(monkeypatch, lambda req: httpx.Response(429, text="unusual traffic"))
    for i in range(1, scheduler.DOWN_AFTER + 1):
        r = await scheduler.run_source(s.id)
        s = await _reload(db, s)
        body = (await client.get("/api/events/status", headers=analyst_headers)).json()
        if i < scheduler.DOWN_AFTER:
            assert r.outcome == "rate_limited" and s.status == "degraded" and s.down_since is None
            assert body["failing_total"] == 0
        else:
            assert s.status == "blocked" and s.down_since is not None
            assert body["failing_total"] == 1 and body["failing"][0]["outcome"] == "rate_limited"


async def test_google_news_requests_are_spaced_and_429_pauses_the_host(monkeypatch):
    """news.google.com: so'rovlar orasida xostga xos oraliq; 429 dan keyin tanaffus; navbatda kutish GATE_WAIT'da."""
    from app.services.connectors import http

    monkeypatch.setattr(http, "PAUSE_RANGE", (0.01, 0.01))
    monkeypatch.setattr(http, "HOST_PAUSE_RANGE", {"news.google.com": (0.25, 0.25)})
    monkeypatch.setattr(http, "RATE_LIMIT_COOLDOWN", (0.4, 0.4))
    monkeypatch.setattr(http, "RESOLVER", lambda host: ["93.184.216.34"])
    http.reset_gates()
    codes = iter([200, 429, 200, 200])
    fetcher = http.HttpFetcher.create(transport=httpx.MockTransport(lambda req: httpx.Response(next(codes))))
    waited = [0.0]
    token = http.GATE_WAIT.set(waited)
    try:
        await fetcher.get("https://news.google.com/rss/search?q=a", raise_errors=False)
        await fetcher.get("https://news.google.com/rss/search?q=b", raise_errors=False)  # ~0.25 s oraliq, keyin 429
        first = waited[0]
        await fetcher.get("https://news.google.com/rss/search?q=c", raise_errors=False)  # 429 tanaffusi ~0.4 s
        after_429 = waited[0] - first
        await fetcher.get("https://other.example/x", raise_errors=False)  # boshqa xost — kutmaydi
    finally:
        http.GATE_WAIT.reset(token)
        await fetcher.aclose()
    assert 0.2 <= first <= 0.35 and 0.33 <= after_429 <= 0.5
    assert waited[0] - first - after_429 < 0.05


async def test_latency_excludes_our_own_politeness_wait(db, monkeypatch):
    """Xost navbatidagi kutish manba tezligiga qo'shilmaydi (aks holda Google manbalari "sekin" deb belgilanardi)."""
    import time as _time

    from app.services.connectors import http

    s = await _source(db)
    use_transport(monkeypatch, lambda req: httpx.Response(
        200, content=rss([("Fresh", "https://feed.example/x", ago(hours=1))]),
        headers={"content-type": "application/rss+xml"}))
    host = "feed.example"
    http._gate(host).ready_at = _time.monotonic() + 0.6  # boshqa manba hozirgina so'rov yuborgan
    r = await scheduler.run_source(s.id)
    s = await _reload(db, s)
    assert r.ok and s.last_latency_ms < 500 and r.duration_ms < 500



@pytest.mark.parametrize("response,outcome,status", [
    (lambda: httpx.Response(200, content=rss([("x", "https://feed.example/a", ago(hours=1))])), "ok", "disabled"),
    (lambda: httpx.Response(500), "error", "disabled"),
    (lambda: httpx.Response(403), "blocked", "blocked"),  # sabab — nega o'chiq: sayt bloklaydi
])
async def test_manual_run_of_disabled_source_keeps_it_disabled(db, monkeypatch, response, outcome, status):
    # O'chiq manbani qo'lda sinash: natija yoziladi, lekin sog'lik holati (ok/degraded/down) olmaydi va rejaga
    # qo'yilmaydi; o'chiqlik sababi (blocked / auth_missing) esa holat bo'lib qoladi
    s = await _source(db, name="Off feed", enabled=False, status="disabled")
    use_transport(monkeypatch, lambda req: response())
    r = await scheduler.run_source(s.id, manual=True)
    s = await _reload(db, s)
    assert r.outcome == outcome and r.status == status
    assert s.status == status and s.next_run_at is None
    assert s.last_outcome == outcome
    runs = (await db.scalars(select(SourceRun).where(SourceRun.source_id == s.id))).all()
    assert len(runs) == 1 and runs[0].manual and runs[0].outcome == outcome


async def test_migration_0030_marks_disabled_sources(db):
    import importlib

    from sqlalchemy import text

    mig = importlib.import_module("migrations.versions.0030_disabled_sources_status")
    now = datetime.now(UTC)
    off_ok = await _source(db, name="Off but ok", enabled=False, status="ok", next_run_at=now)
    off_degraded = await _source(db, name="Off but degraded", enabled=False, status="degraded", down_since=now)
    off_blocked = await _source(db, name="Off and blocked", enabled=False, status="blocked", down_since=now)
    off_key = await _source(db, name="Off, no key", enabled=False, status="auth_missing")
    on = await _source(db, name="On and degraded", enabled=True, status="degraded")
    await db.execute(text(mig.FIX_SQL))
    await db.commit()
    got = {s.name: s for s in [await _reload(db, x) for x in (off_ok, off_degraded, off_blocked, off_key, on)]}
    assert (got["Off but ok"].status, got["Off but ok"].next_run_at) == ("disabled", None)
    assert (got["Off but degraded"].status, got["Off but degraded"].down_since) == ("disabled", None)
    assert got["Off and blocked"].status == "blocked" and got["Off and blocked"].down_since is not None  # sabab
    assert got["Off, no key"].status == "auth_missing" and got["On and degraded"].status == "degraded"


async def test_migration_0031_sets_thresholds_for_rarely_updated_feeds(db):
    import importlib

    from sqlalchemy import text

    mig = importlib.import_module("migrations.versions.0031_slow_feed_thresholds")
    rows = {s.name: s for s in (await db.scalars(select(Source).where(Source.name.in_(mig.THRESHOLDS)))).all()}
    assert set(rows) == set(mig.THRESHOLDS)  # nomlar seed'dagi manbalarga mos
    now = datetime.now(UTC)
    for name, days in mig.THRESHOLDS.items():
        assert rows[name].config["stale_after_days"] == days and rows[name].config["url"]  # qolgan sozlama joyida
        # o'lchangan eng uzun tanaffuslar (66 / 301 kun) — sog'lom; chegaradan oshsa — baribir "degraded"
        gap = {"Bitdefender Labs": 66, "KG-CERT (KCOKB)": 301}[name]
        for newest, status in ((gap, "ok"), (days + 1, "degraded")):
            assert scheduler._health_after_success(rows[name], 500, now - timedelta(days=newest), now, 0) == status

    # admin o'zi qo'ygan qiymatga na upgrade, na downgrade tegadi
    s = rows["Bitdefender Labs"]
    s.config = {**s.config, "stale_after_days": 45}
    await db.commit()
    for sql in (mig.SET_SQL, mig.UNSET_SQL):
        await db.execute(text(sql), {"name": s.name, "days": 90})
        await db.commit()
        assert (await _reload(db, s)).config["stale_after_days"] == 45
    s.config = {**s.config, "stale_after_days": 90}
    await db.commit()
    await db.execute(text(mig.UNSET_SQL), {"name": s.name, "days": 90})
    await db.commit()
    assert "stale_after_days" not in (await _reload(db, s)).config
