"""Bosqich 7: foydalanuvchilar admin API, uzoq ishlamayotgan manba ogohlantirishi, Events fasetlari."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select

from app.models import AdminAlert, EventRecord, Source, User
from app.services.events import scheduler
from tests.helpers import ago, rss, use_transport


@pytest.mark.parametrize("method,path", [("get", "/api/admin/users"), ("patch", "/api/admin/users/1")])
async def test_users_routes_admin_only(client, analyst_headers, method, path):
    kw = {"json": {}} if method == "patch" else {}
    assert (await client.request(method.upper(), path, headers=analyst_headers, **kw)).status_code == 403


async def test_users_list_role_and_last_admin(client, make_user, db):
    admin, ah = await make_user("boss@example.com", role="admin")
    other, oh = await make_user("user@example.com", role="analyst")
    rows = (await client.get("/api/admin/users", headers=ah)).json()
    assert [r["email"] for r in rows] == ["boss@example.com", "user@example.com"]
    assert {"role", "is_active", "locale"} <= set(rows[0])

    # oxirgi faol adminni pasaytirib / o'chirib bo'lmaydi
    r = await client.patch(f"/api/admin/users/{admin.id}", json={"role": "analyst"}, headers=ah)
    assert r.status_code == 409 and r.json()["code"] == "last_admin"
    r = await client.patch(f"/api/admin/users/{admin.id}", json={"is_active": False}, headers=ah)
    assert r.status_code == 409

    r = await client.patch(f"/api/admin/users/{other.id}", json={"role": "admin"}, headers=ah)
    assert r.json()["role"] == "admin"
    r = await client.patch(f"/api/admin/users/{admin.id}", json={"role": "analyst"}, headers=ah)
    assert r.status_code == 200 and r.json()["role"] == "analyst"

    # birinchi admin endi analyst — admin route'lari unga yopiq; yangi admin o'zini o'chira olmaydi (oxirgi admin)
    assert (await client.get("/api/admin/users", headers=ah)).status_code == 403
    r = await client.patch(f"/api/admin/users/{other.id}", json={"is_active": False}, headers=oh)
    assert r.status_code == 409
    assert (await client.patch("/api/admin/users/9999", json={"role": "admin"}, headers=oh)).status_code == 404


async def test_down_source_alert_raised_and_resolved(client, db, monkeypatch, make_user):
    _, admin_h = await make_user("boss@example.com", role="admin")
    _, analyst_h = await make_user("a@example.com", role="analyst")
    s = Source(name="Flaky", kind="rss", config={"url": "https://flaky.example/rss"}, interval_seconds=600,
               status="down", consecutive_failures=5, down_since=datetime.now(UTC) - timedelta(hours=4),
               last_error="HTTP 500")
    fresh = Source(name="Fresh down", kind="rss", config={"url": "https://f2.example/rss"}, interval_seconds=600,
                   status="down", down_since=datetime.now(UTC) - timedelta(minutes=30))
    db.add_all([s, fresh])
    await db.commit()

    assert await scheduler.raise_down_alerts(db) == 1
    assert await scheduler.raise_down_alerts(db) == 0  # takror yaratilmaydi
    body = (await client.get("/api/notifications", headers=admin_h)).json()
    assert len(body["system"]) == 1 and body["system"][0]["data"]["source"] == "Flaky"
    assert body["system"][0]["kind"] == "source_down" and body["unread"] >= 1
    assert (await client.get("/api/notifications", headers=analyst_h)).json()["system"] == []

    use_transport(monkeypatch, lambda req: httpx.Response(200, content=rss([("x", "https://flaky.example/1", ago(hours=1))])))
    await scheduler.run_source(s.id)
    alert = await db.scalar(select(AdminAlert).where(AdminAlert.source_id == s.id))
    await db.refresh(alert)
    assert alert.resolved_at is not None
    assert (await client.get("/api/notifications", headers=admin_h)).json()["system"] == []


async def test_event_facets(client, analyst_headers, db):
    src = await db.scalar(select(Source).where(Source.name == "UZCERT"))
    db.add_all([
        EventRecord(uid="a", source="UZCERT", source_id=src.id, category="vulnerability", title="t1",
                    url="https://x.example/1", summary="", lang="uz", countries=["UZ"], channel="news"),
        EventRecord(uid="b", source="UZCERT", source_id=src.id, category="vulnerability", title="t2",
                    url="https://x.example/2", summary="", lang="ru", countries=["UZ", "KZ"], channel="news",
                    severity="high"),
    ])
    await db.commit()
    f = (await client.get("/api/events/facets", headers=analyst_headers)).json()
    assert f["sources"] == [{"value": str(src.id), "label": "UZCERT", "count": 2}]
    assert {c["value"]: c["count"] for c in f["countries"]} == {"UZ": 2, "KZ": 1}
    assert {c["value"] for c in f["source_langs"]} == {"uz", "ru"}
    assert {c["value"]: c["count"] for c in f["severities"]} == {"info": 1, "high": 1}


async def test_event_facets_follow_current_filters(client, analyst_headers, db):
    # Fasetlar /api/events bilan bir xil filtrlar bilan sanaladi (standart — regional), har o'lchov o'z filtrisiz
    uz = await db.scalar(select(Source).where(Source.name == "UZCERT"))
    other = await db.scalar(select(Source).where(Source.name != "UZCERT").order_by(Source.id).limit(1))
    now = datetime.now(UTC)
    db.add_all([
        EventRecord(uid="r1", source="UZCERT", source_id=uz.id, category="vulnerability", title="r1",
                    url="https://x.example/r1", summary="", lang="uz", countries=["UZ"], channel="news",
                    severity="high", published=now - timedelta(hours=2)),
        EventRecord(uid="r2", source="UZCERT", source_id=uz.id, category="data_leak", title="r2",
                    url="https://x.example/r2", summary="", lang="ru", countries=["KZ"], channel="news",
                    published=now - timedelta(days=20)),
        EventRecord(uid="g1", source=other.name, source_id=other.id, category="vulnerability", title="g1",
                    url="https://x.example/g1", summary="", lang="en", channel="api", scope="global",
                    published=now - timedelta(hours=1)),
    ])
    await db.commit()

    async def facets(qs: str = "") -> dict:
        r = await client.get(f"/api/events/facets?{qs}", headers=analyst_headers)
        assert r.status_code == 200, r.text
        return r.json()

    def counts(items: list[dict], key: str = "value") -> dict:
        return {i[key]: i["count"] for i in items}

    f = await facets()
    assert counts(f["sources"], "label") == {"UZCERT": 2}  # global hodisa standart (regional) ko'rinishda yo'q
    assert counts(f["scopes"]) == {"regional": 2, "global": 1}  # ko'lam fasetining o'zi ko'lam filtrisiz
    assert counts((await facets("range=7d"))["categories"]) == {"vulnerability": 1}  # r2 — 20 kun oldin

    f = await facets("category=data_leak")
    assert counts(f["categories"]) == {"vulnerability": 1, "data_leak": 1}  # tanlangan o'lchov boshqalarni yashirmaydi
    assert counts(f["countries"]) == {"KZ": 1} and counts(f["source_langs"]) == {"ru": 1}  # boshqalari toraydi

    # Tanlangan manbaning joriy filtrlarda hodisasi yo'q — baribir nomi bilan, 0 bilan qoladi
    f = await facets(f"scope=global&source={uz.id}")
    assert {"value": str(uz.id), "label": "UZCERT", "count": 0} in f["sources"]
    assert counts(f["sources"], "label") == {other.name: 1, "UZCERT": 0}

    # Son ro'yxat bilan mos: facet'dagi raqam = shu variant tanlangandagi /api/events count
    n = counts((await facets("scope=all&range=7d"))["sources"])[str(uz.id)]
    listed = (await client.get(f"/api/events?scope=all&range=7d&source={uz.id}", headers=analyst_headers)).json()
    assert listed["count"] == n == 1
