"""Admin: onion havolasini oson qo'shish — forumni tanish, manba yaratish, manzilni ko'chirish.

Tarmoq mantig'i — `services/connectors/onion_discover.py`; manba `admin_sources.create_source` orqali yaratiladi.
"""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit, urlunsplit

from fastapi import APIRouter, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.admin_sources import SourceIn, SourceOut, _get, _out, _validate, create_source
from app.api.deps import AdminUser, DbSession
from app.core import ratelimit
from app.core.errors import ApiError, api_error
from app.core.i18n import current_lang, t
from app.models import Source
from app.services.connectors.http import is_onion_url
from app.services.connectors.onion_discover import OnionError, build_feeds, discover, parse_address
from app.services.events import scheduler

router = APIRouter(prefix="/api/admin/onion", tags=["admin"])

KIND = "onion_feed"
DISCOVER_LIMIT, DISCOVER_WINDOW = 5, 600
NOTES = ("Tor orqali (TOR_PROXY_URL, docker-compose `tor` xizmati). Faqat mavzu sarlavhalari — post matni, fayllar, "
         "mavzu sahifalari olinmaydi. Shaxsiy ma'lumot (Dox) bo'limlari ataylab yo'q. `_pf_verify` ALTCHA "
         "proof-of-work darvozasi avtomatik yechiladi (login emas); boshqa login / CAPTCHA — chetlab o'tilmaydi "
         "(blocked). RSS mehmonga yopiq bo'lsa — bosh sahifadagi `Latest Posts` (mybb_index).")
_STATUS = {"onion_address_invalid": 422, "onion_unreachable": 502, "onion_blocked": 502,
           "onion_feed_not_found": 404, "config_invalid": 422}


class DiscoverIn(BaseModel):
    url: str = Field(min_length=1, max_length=2000)


class ExistingOut(BaseModel):
    id: int
    name: str
    enabled: bool
    status: str
    address: str


class SectionOut(BaseModel):
    id: str
    name: str
    group: str | None
    category: str | None
    selected: bool
    allowed: bool


class DiscoverOut(BaseModel):
    address: str
    engine: str | None = None
    site: str | None = None
    name: str | None = None
    existing: ExistingOut | None = None
    match: str | None = None  # same_address | same_site
    sections: list[SectionOut] = Field(default_factory=list)
    feed_url: str | None = None
    samples: list[str] = Field(default_factory=list)


class SectionIn(BaseModel):
    id: str = Field(max_length=16)
    name: str = Field(min_length=1, max_length=200)
    category: str | None = Field(None, max_length=32)


class OnionSourceIn(BaseModel):
    address: str = Field(min_length=1, max_length=2000)
    name: str = Field(min_length=2, max_length=128)
    site: str | None = Field(None, max_length=64)
    sections: list[SectionIn] = Field(default_factory=list, max_length=100)
    feed_url: str | None = Field(None, max_length=2000)


# ---------------------------------------------------------------- yordamchilar
def _api(exc: OnionError) -> ApiError:
    message = t(exc.reason, current_lang(), **exc.params) if exc.reason else exc.message
    return api_error(_STATUS[exc.code], exc.code, message=message)


def _invalid(reason: str) -> ApiError:
    return _api(OnionError("config_invalid", reason))


def _host(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def _feed_urls(source: Source) -> list[str]:
    return [str(f.get("url") or "") for f in (source.config or {}).get("feeds") or [] if isinstance(f, dict)]


async def _onion_sources(db) -> list[Source]:
    return list((await db.scalars(select(Source).where(Source.kind == KIND).order_by(Source.id))).all())


def _with_host(sources: list[Source], host: str) -> Source | None:
    return next((s for s in sources if any(_host(u) == host for u in _feed_urls(s))), None)


def _existing(source: Source) -> ExistingOut:
    urls = _feed_urls(source)
    try:
        address = parse_address(urls[0]).base
    except (IndexError, OnionError):  # qo'lda kiritilgan g'alati manzil
        address = f"{urlsplit(urls[0]).scheme}://{urlsplit(urls[0]).netloc}/" if urls else ""
    return ExistingOut(id=source.id, name=source.name, enabled=source.enabled, status=source.status, address=address)


async def _free_name(db, site: str) -> str:
    taken = set((await db.scalars(select(Source.name))).all())
    name, n = f"{site} (Tor)", 1
    while name in taken:
        n += 1
        name = f"{site} (Tor) {n}"
    return name


# ---------------------------------------------------------------- endpoint'lar
@router.post("/discover", response_model=DiscoverOut)
async def discover_forum(data: DiscoverIn, admin: AdminUser, db: DbSession) -> DiscoverOut:
    """Havoladan forumni taniydi. Manzil allaqachon ulangan bo'lsa — tarmoqqa chiqmasdan aytadi."""
    try:
        address = parse_address(data.url)
    except OnionError as exc:
        raise _api(exc) from exc
    same = _with_host(await _onion_sources(db), address.host)
    if same is not None:
        return DiscoverOut(address=address.base, existing=_existing(same), match="same_address")
    tor = scheduler._tor_http()  # umumiy nusxa: xost navbati va pauza saqlanadi
    if tor is None:
        raise api_error(status.HTTP_503_SERVICE_UNAVAILABLE, "tor_not_configured")
    ratelimit.check("onion-discover", str(admin.id), DISCOVER_LIMIT, DISCOVER_WINDOW)
    await db.commit()  # Tor daqiqalab javob beradi — bazaga ulanish ushlab turilmaydi
    try:
        found = await discover(tor, address)
    except OnionError as exc:
        raise _api(exc) from exc

    out = DiscoverOut(address=address.base, engine=found.engine, site=found.site, feed_url=found.feed_url,
                      samples=found.samples, sections=[SectionOut(**s.__dict__) for s in found.sections])
    if found.site:
        out.name = await _free_name(db, found.site)
        site = found.site.casefold()
        other = next((s for s in await _onion_sources(db)
                      if str((s.config or {}).get("site") or "").casefold() == site
                      and all(_host(u) != address.host for u in _feed_urls(s))), None)
        if other is not None:
            out.existing, out.match = _existing(other), "same_site"
    return out


@router.post("/sources", response_model=SourceOut, status_code=status.HTTP_201_CREATED)
async def create_onion_source(data: OnionSourceIn, admin: AdminUser, db: DbSession) -> SourceOut:
    if bool(data.sections) == bool(data.feed_url):
        raise _invalid("onion_reason_one_of")
    try:
        address = parse_address(data.address)
        if data.feed_url:
            if not is_onion_url(data.feed_url) or _host(data.feed_url) != address.host:
                raise OnionError("config_invalid", "onion_reason_feed_url")
            # butun sayt — bitta lenta: kategoriya klassifikatordan, har yig'ishda
            feeds = [{"url": data.feed_url, "category": None, "every_minutes": 0}]
        else:
            feeds = build_feeds(address.base, data.sections)
    except OnionError as exc:
        raise _api(exc) from exc
    taken = _with_host(await _onion_sources(db), address.host)
    if taken is not None:
        raise api_error(status.HTTP_409_CONFLICT, "onion_address_taken", name=taken.name)
    config = {"feeds": feeds, "repost_memory": 500, "max_requests_per_day": 80}
    if data.site:
        config["site"] = data.site
    source = SourceIn(
        name=data.name, kind=KIND, config=config, lang="en", scope="global", region_filter=False,
        cyber_filter=False, translate=True, interval_seconds=3600, jitter_pct=20, backfill_days=3,
        reliability="underground", notes=NOTES,
    )
    return await create_source(source, admin, db)


@router.post("/sources/{source_id}/address", response_model=SourceOut)
async def move_address(source_id: int, data: DiscoverIn, _: AdminUser, db: DbSession) -> SourceOut:
    """Forum manzilini almashtirgan: lentalarda faqat sxema va xost o'zgaradi; ko'rilgan mavzular saqlanadi."""
    s = await _get(db, source_id)
    if s.kind != KIND:
        raise _invalid("onion_reason_not_onion")
    try:
        address = parse_address(data.url)
    except OnionError as exc:
        raise _api(exc) from exc
    taken = _with_host([o for o in await _onion_sources(db) if o.id != s.id], address.host)
    if taken is not None:
        raise api_error(status.HTTP_409_CONFLICT, "onion_address_taken", name=taken.name)
    new = urlsplit(address.base)
    feeds = [{**f, "url": urlunsplit(urlsplit(f["url"])._replace(scheme=new.scheme, netloc=new.netloc))}
             for f in s.config.get("feeds") or []]
    if feeds != s.config.get("feeds"):
        config = {**s.config, "feeds": feeds}
        await _validate(s.kind, config)
        s.config = config
        # `seen` va `budget` qoladi (aks holda eski mavzular qayta yig'iladi), lentalar esa darhol navbatda
        s.state = {k: v for k, v in (s.state or {}).items() if k != "fetched_at"}
        s.etag = s.last_modified = None
        s.consecutive_failures = 0
        s.down_since = s.retry_after_seconds = None
        if s.enabled:
            s.next_run_at = datetime.now(UTC) + timedelta(seconds=random.uniform(5, 60))
        await db.commit()
        await db.refresh(s)
    return (await _out(db, [s]))[0]
