"""Qozog'iston rasmiy manbalari (0032): sts.kz — `html_list`, KZ-CERT — `google_news` (site:cert.gov.kz).

Fixture `html_list_sts.html` — sts.kz/ru/news sahifasidan (2026-12-28) qisqartirilgan haqiqiy nusxa.
"""

from __future__ import annotations

import importlib
import re
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from sqlalchemy import select, text

from app.models.event import EventRecord
from app.models.source import Source
from app.services.connectors.base import ConfigError
from app.services.connectors.google_news import GoogleNewsConnector
from app.services.connectors.html_list import parse_list
from app.services.events import scheduler
from tests.helpers import ago, fixture_bytes, rss, use_transport

mig = importlib.import_module("migrations.versions.0032_kz_official_sources")
HTML = {"content-type": "text/html; charset=utf-8"}
GENERIC = "KZ-CERT Служба реагирования на компьютерные инциденты"


async def _get(db, name: str) -> Source:
    return await db.scalar(select(Source).where(Source.name == name).execution_options(populate_existing=True))


def _sts_page(*days: int) -> bytes:
    """Sahifadagi sanalar — `days` kun oldin (baseline oynasi hozirgi vaqtdan sanaladi)."""
    left = iter(days)
    return re.sub(r'datetime="[^"]+"', lambda m: f'datetime="{ago(days=next(left)):%d.%m.%Y}"',
                  fixture_bytes("html_list_sts.html").decode()).encode()


def _google(*items: tuple[str, datetime]) -> bytes:
    feed = rss([(f"{t} - KZ-CERT", f"https://news.google.com/rss/articles/{n}", when)
                for n, (t, when) in enumerate(items)])
    return feed.replace(b"</item>", b'<source url="https://cert.gov.kz">KZ-CERT</source></item>')


# ---------------------------------------------------------------- sts.kz
def test_sts_page_is_parsed_with_the_migrated_config():
    kind, cfg, interval, _ = mig.BLOCKED[mig.STS][1]
    items = parse_list(fixture_bytes("html_list_sts.html"), cfg["url"], cfg)
    assert (kind, interval) == ("html_list", 21600)
    # tepadagi slayder (h3) — o'sha maqolalarning takrori, statistika kartochkasi (sarlavhasiz) — yangilik emas
    assert [i.published for i in items] == [datetime(2026, m, d, tzinfo=UTC)
                                            for d, m in ((17, 12), (3, 12), (8, 10), (20, 9), (18, 8))]
    assert items[0].title.startswith("Астанада STS Cyber Challenge 2026 турнирі")
    assert items[4].title == "ScanKZ: мониторинг внешнего периметра организации"
    assert items[4].summary.startswith("Интернет-доступная инфраструктура")
    assert all(i.url.startswith("https://sts.kz/ru/news/") for i in items)


async def test_sts_source_is_enabled_and_collects(db, monkeypatch):
    s = await _get(db, mig.STS)
    assert s.enabled and s.status == "never_run" and s.next_run_at is not None and s.reliability == "official"
    page = _sts_page(2, 2, 5, 40, 60, 90, 80)  # slayder, 5 maqola, statistika
    seen = use_transport(monkeypatch, lambda req: httpx.Response(200, content=page, headers=HTML))
    r = await scheduler.run_source(s.id)
    assert r.ok, r.error
    assert [str(q.url) for q in seen] == ["https://sts.kz/ru/news"]  # bitta so'rov — maqolalar alohida ochilmaydi
    rows = (await db.scalars(select(EventRecord).where(EventRecord.source_id == s.id))).all()
    assert len(rows) == 2  # 30 kunlik oynadagilar; eskilari yozilmaydi
    assert all(e.is_baseline and e.countries == ["KZ"] and e.summary for e in rows)
    s = await _get(db, mig.STS)
    assert (s.status, s.baseline_done, s.last_items) == ("ok", True, 5)


@pytest.mark.parametrize("body,status,words", [
    ("<html><head><title>Firewall Captcha</title></head><body>…</body></html>", "blocked", "CAPTCHA"),
    ("<html><body><main><div class='card'>Yangi dizayn</div></main></body></html>", "degraded", "CSS selektor"),
])
async def test_page_without_items_is_reported(db, monkeypatch, body, status, words):
    """200 li captcha yoki o'zgargan sahifa ilgari jim "ok, 0 ta yozuv" bo'lib qolardi."""
    s = await _get(db, mig.STS)
    use_transport(monkeypatch, lambda req: httpx.Response(200, text=body, headers=HTML))
    r = await scheduler.run_source(s.id)
    s = await _get(db, mig.STS)
    assert not r.ok and s.status == status and words in s.last_error


async def test_captcha_script_on_a_normal_page_is_not_a_block(db, monkeypatch):
    page = _sts_page(2, 2, 5, 40, 60, 90, 80).replace(b"</head>", b'<script class="g-recaptcha"></script></head>')
    use_transport(monkeypatch, lambda req: httpx.Response(200, content=page, headers=HTML))
    s = await _get(db, mig.STS)
    assert (await scheduler.run_source(s.id)).ok


# ---------------------------------------------------------------- KZ-CERT
async def test_kz_cert_reads_official_warnings_from_google_news(db, monkeypatch):
    s = await _get(db, mig.KZ_CERT)
    assert s.enabled and s.status == "never_run" and s.kind == "google_news" and s.reliability == "official"
    real = "KZ-CERT рекомендует обновить Google Chrome"
    feed = _google((GENERIC, ago(days=1)), (real, ago(days=20)), (f" {GENERIC.upper()} ", ago(days=3)))
    seen = use_transport(monkeypatch, lambda req: httpx.Response(200, content=feed,
                                                                 headers={"content-type": "application/xml"}))
    r = await scheduler.run_source(s.id)
    assert r.ok, r.error
    assert len(seen) == 1 and seen[0].url.host == "news.google.com"  # saytning o'ziga so'rov yo'q
    assert parse_qs(urlparse(str(seen[0].url)).query)["q"] == ["site:cert.gov.kz when:14d"]
    rows = (await db.scalars(select(EventRecord).where(EventRecord.source_id == s.id))).all()
    assert [(e.title, e.countries, e.is_baseline) for e in rows] == [(real, ["KZ"], True)]
    s = await _get(db, mig.KZ_CERT)
    # sarlavhasiz yozuv tashlanadi, lekin sayt yangilanib turgani hisobga olinadi
    assert s.status == "ok" and (datetime.now(UTC) - s.newest_item_at).days == 1


def test_skip_titles_must_be_a_list_of_strings():
    c = GoogleNewsConnector()
    c.validate_config({"query": "q"})
    c.validate_config({"query": "q", "skip_titles": [GENERIC]})
    for bad in (GENERIC, [1], {"a": "b"}):
        with pytest.raises(ConfigError):
            c.validate_config({"query": "q", "skip_titles": bad})


# ---------------------------------------------------------------- migratsiya
async def _swap(db, name: str, enable: bool) -> Source:
    old, new = mig.BLOCKED[name]
    params = mig.swap_params(name, *((old, new) if enable else (new, old)), enable)
    await db.execute(text(mig.SWAP_SQL), params)
    await db.commit()
    return await _get(db, name)


@pytest.mark.parametrize("name", list(mig.BLOCKED))
async def test_migration_restores_and_respects_admin_changes(db, name):
    old, new = mig.BLOCKED[name]
    s = await _swap(db, name, enable=False)
    assert (s.kind, s.config, s.interval_seconds, s.notes) == old
    assert (s.enabled, s.status, s.next_run_at) == (False, "blocked", None)

    s.status = "disabled"  # admin o'zi o'chirib qo'ygan — yoqilmaydi
    await db.commit()
    s = await _swap(db, name, enable=True)
    assert s.config == old[1] and not s.enabled

    s.status, s.config = "blocked", {**old[1], "url": "https://example.com/news"}  # admin manzilni o'zgartirgan
    await db.commit()
    s = await _swap(db, name, enable=True)
    assert s.config["url"] == "https://example.com/news" and not s.enabled

    s.config = old[1]
    await db.commit()
    s = await _swap(db, name, enable=True)
    assert (s.kind, s.config, s.interval_seconds, s.notes) == new
    assert s.enabled and s.status == "never_run" and s.next_run_at is not None


async def test_migration_fixes_the_agency_name_in_the_mentions_query(db):
    s = await _get(db, mig.MENTIONS)
    assert "Государственная техническая служба" in s.config["query"] and not s.baseline_done
    assert "Служба технической безопасности" not in s.config["query"] and s.config["default_countries"] == ["KZ"]
    s.config = {**s.config, "query": "admin query"}
    await db.commit()
    await db.execute(text(mig.QUERY_SQL), {"name": mig.MENTIONS, "old": mig.OLD_QUERY, "new": mig.NEW_QUERY})
    await db.commit()
    assert (await _get(db, mig.MENTIONS)).config["query"] == "admin query"
