"""Tor (.onion) saytlarining RSS / Atom lentalari — darknet forumlarining yangi mavzulari (MyBB
`syndication.php`, phpBB `feed.php`, XenForo `.rss` ...) yoki, mehmonga RSS yopiq bo'lsa, MyBB bosh sahifasi
(`Latest Posts` va bo'limlarning oxirgi mavzulari — faqat mehmonga ochiq HTML).

Qoidalar (docs/connectors.md, egasi qarori 2026-11-20):
- `.onion` faqat shu ulagich orqali, faqat admin qo'shgan manbalar (ro'yxat — `sources` jadvali), faqat Tor orqali
  (`ctx.tor`, TOR_PROXY_URL) va faqat v3 manzillar; lentalar va mavzu havolalari bitta .onion xostda.
- Metadata: mavzu sarlavhasi, havolasi, vaqti, bo'lim nomi, muallif taxallusi (aktor). Fayllar, rasmlar va
  avatarlar OLINMAYDI. Post matni odatda olinmaydi, lekin admin `post_excerpt` ni yoqsa — mavzuning birinchi
  postidan QISQA parcha (`excerpt_chars`, default 280 belgi) olinadi va `summary` ga yoziladi. Parcha qisqa
  kesiladi (platforma sizgan ma'lumotning oynasiga aylanmasin); Doxes / shaxsiy ma'lumot bo'limining mavzulari
  esa hech qachon ochilmaydi (matni ham, havolasi ham olinmaydi).
- Login / akkaunt — yo'q. `_pf_verify` ALTCHA proof-of-work darvozasi (PwnForums) avtomatik yechiladi
  (`pf_verify.pass_verify`: challenge → PBKDF2 counter → verify → `pf_entry` cookie mijozda qoladi). Boshqa
  challenge / login sahifasi — `SourceBlocked` (chetlab o'tilmaydi).

Bloklanmaslik qoidalari (xushmuomalalik — niqoblanish EMAS; forum bizni bot deb to'smasligi uchun):
  1. Kam so'rov: har lenta o'z hajmiga mos tezlikda (`every_minutes` — sizishlar har yig'ishda, sekin bo'limlar
     soatlab bir marta), sahifa kichik (`limit=` 10–30, butun arxiv emas).
  2. Kunlik qat'iy limit (`max_requests_per_day`, default 80; UTC kuni): admin interval / "Hozir yig'ish" ni
     ko'p bossa ham forumga undan ortiq so'rov ketmaydi — qolgan lentalar keyingi kunga.
  3. Bir vaqtda bitta so'rov, orasida 10–30 s pauza (`http.ONION_PAUSE_RANGE`; xost navbati).
  4. "Sinash" (dry-run) — faqat birinchi lenta.
  5. 403 / 429 / challenge / login sahifasi — darhol to'xtaydi (qolgan lentalar so'ralmaydi), manba blocked /
     degraded, scheduler kutishni o'zi uzaytiradi (≤ 6 soat, Retry-After hurmat qilinadi).
  6. Asosan lenta: rasmlar va fayllar ochilmaydi. `post_excerpt` yoqilganda yangi mavzularning birinchi posti
     ochiladi (har biri — qo'shimcha 1 so'rov, kunlik limitga hisoblanadi; limit tugasa qolgan matnlar olinmaydi,
     xost navbati va 10–30 s pauza baribir saqlanadi; Doxes bo'limi ochilmaydi).
  7. Niqob yo'q: User-Agent ochiq (platforma nomi), Tor zanjiri ataylab almashtirilmaydi, login / akkaunt yo'q.
     `_pf_verify` proof-of-work darvozasi yechiladi (hisob talab qilmaydi — login emas), `pf_entry` cookie
     mijozda saqlanadi. Mehmon sessiyasi cookie'lari ham mijozda qoladi — har so'rov yangi sessiya ochmaydi.

config:
  feeds — 1..10 ta: [{"url": "http://<v3>.onion/syndication.php?fid=10&limit=30",
                      "category": "leak" | null (null — klassifikator), "section": "Databases",
                      "every_minutes": 120 (0 / yo'q — har yig'ishda)}]
          url — RSS/Atom lenta yoki MyBB bosh sahifasi (`http://<v3>.onion/`): mehmon uchun RSS yopiq bo'lsa
          (PwnForums) — `Latest Posts` va bo'limlardagi oxirgi mavzular shu sahifadan olinadi.
  site  — ko'rsatiladigan forum nomi ("DarkForums"); bo'sh — manba nomi
  post_excerpt — true bo'lsa yangi mavzuning birinchi postidan qisqa parcha olinadi (default false)
  excerpt_chars — parcha uzunligi, belgi (0..1000, default 280; `post_excerpt` yoqilganda)
  repost_memory — bir xil sarlavha bilan qayta e'lon qilingan mavzularni eslab qolish soni (default 500)
  max_requests_per_day — kunlik so'rov limiti (1..500, default 80)

state: `seen` (sarlavha xeshlari), `fetched_at` {lenta url: oxirgi muvaffaqiyatli so'rov, ISO},
`budget` {"day": "YYYY-MM-DD", "count": N}.

Spam: forumlarda bir xil reklama mavzusi har kuni qayta ochiladi (sarlavha bir xil, havola boshqa) — normallashgan
sarlavha xeshi `state.seen` da saqlanadi va takrori olinmaydi.

Bo'lim nomi (yozuv tegi) "dox" bo'lgan mavzular olinmaydi. Yangi forum ulash — `onion_discover.py`.
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import re
from calendar import timegm
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qsl, urldefrag, urlencode, urljoin, urlsplit, urlunsplit

import feedparser
from bs4 import BeautifulSoup

from app.services.connectors.base import (
    ConfigError,
    Connector,
    ConnectorError,
    FetchContext,
    FetchResult,
    RateLimited,
    RawItem,
    SourceBlocked,
    SourceView,
    register,
)
from app.services.connectors.http import is_onion_url, raise_for_status
from app.services.connectors.pf_verify import is_pf_verify_page, pass_verify

MAX_FEEDS = 10
MAX_ITEMS_PER_FEED = 100
DEFAULT_MEMORY = 500
DEFAULT_DAILY_REQUESTS = 80
DEFAULT_EXCERPT_CHARS = 280  # `post_excerpt` yoqilganda birinchi post parchasi uzunligi (butun post emas)
MAX_EXCERPT_CHARS = 1000
DRY_RUN_BODY_LIMIT = 3  # "Sinash" da ko'pi bilan shuncha mavzu matni ochiladi (forumga yuk bermaslik uchun)
# Manba intervali jitter bilan (±20%) keladi — lenta `every_minutes` ning 75% o'tgan bo'lsa "navbatda" hisoblanadi
DUE_TOLERANCE = 0.75


def _now() -> datetime:  # testlar almashtiradi
    return datetime.now(UTC)
_SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,31}")
_TAGS = re.compile(r"<[^>]+>")
_NORM = re.compile(r"[\W_]+", re.UNICODE)


def _host(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def _plain(text: str | None, limit: int) -> str:
    """HTML teglarsiz, entity'lar ochilgan, bo'shliqlari yig'ilgan satr."""
    text = html.unescape(_TAGS.sub(" ", text or ""))
    return " ".join(text.split())[:limit]


def is_personal_data(name: str) -> bool:
    """Xususiy shaxslar ma'lumoti bo'limi (Doxes ...) — qo'shilmaydi va butun sayt lentasidan ham olinmaydi."""
    return "dox" in name.lower()


def is_personal_entry(entry) -> bool:
    """Lentadagi yozuvning bo'lim nomi (`category` teglari) shaxsiy ma'lumot bo'limimi."""
    return any(is_personal_data(str(tag.get("term") or "")) for tag in entry.get("tags") or [])


def title_key(title: str) -> str:
    """Qayta e'lonlarni tanish uchun: kichik harf, faqat harf / raqam (emoji, tinish belgisi farq qilmaydi)."""
    norm = _NORM.sub(" ", title.lower()).strip()
    return hashlib.sha1(norm.encode()).hexdigest()[:16]


def _published(e) -> datetime | None:
    tm = getattr(e, "published_parsed", None) or getattr(e, "updated_parsed", None)
    return datetime.fromtimestamp(timegm(tm), tz=UTC) if tm else None


# ---------------------------------------------------------------- MyBB bosh sahifasi (mehmon uchun ochiq)
_MYBB_DATE_FORMATS = ("%m-%d-%Y, %I:%M %p", "%m-%d-%Y, %I:%M:%S %p", "%m-%d-%Y, %H:%M", "%m-%d-%Y")
_THREAD_HREF = re.compile(r"Thread-|showthread\.php\?tid=", re.IGNORECASE)


def _mybb_time(text: str | None) -> datetime | None:
    """MyBB sanasi: "12-28-2026, 09:23 AM" (forum vaqti — UTC, sayt footeridagi "Current time" bilan)."""
    value = " ".join((text or "").split()).upper()
    for fmt in _MYBB_DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


def _thread_url(href: str, base: str, host: str) -> str | None:
    """Mavzu havolasi (boshqa xost / boshqa sahifa bo'lsa None); `?action=lastpost` tashlanadi."""
    parts = urlsplit(urldefrag(urljoin(base, (href or "").strip()))[0])
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "action"]
    link = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))
    if not is_onion_url(link) or _host(link) != host or not _THREAD_HREF.search(link):
        return None
    return link


def _index_item(*, title: str, url: str, section: str, author: str | None, published: datetime | None,
                tag: str, feed: dict, site: str) -> RawItem | None:
    title = _plain(title, 300)
    if not title or not url or is_personal_data(section):
        return None  # Doxes / shaxsiy ma'lumot bo'limi — olinmaydi
    extra = {"forum": site, "section": section, "author": author, "title_key": title_key(title), "tag": tag or None}
    return RawItem(
        title=title, url=url,
        summary=f"{site} · {section}" if section else site,  # post matni EMAS
        published=published, category=feed.get("category") or None, channel="forum", actor=author,
        extra={k: v for k, v in extra.items() if v},
    )


def parse_mybb_index(content: bytes, feed: dict, site: str, host: str) -> list[RawItem]:
    """MyBB bosh sahifasi: `Latest Posts` widget'i va bo'limlarning oxirgi mavzulari (mehmonga ochiq HTML).

    Har yozuv: sarlavha, havola, vaqt (`span[title]`), muallif taxallusi, bo'lim nomi. Post matni, avatar,
    fayllar olinmaydi. RSS mehmon uchun yopiq bo'lgan forumlarda (PwnForums) — yagona ochiq ro'yxat.
    """
    soup = BeautifulSoup(content, "html.parser")
    base = str(feed.get("url") or f"http://{host}/")  # nisbiy havolalar sahifa manziliga nisbatan
    section_of: dict[str, str] = {}
    for tr in soup.select("tr"):
        name_el = tr.select_one("a.forums__forum-name")
        link_el = tr.select_one("td.forums__last-post a[href]")
        if name_el is None or link_el is None:
            continue
        url = _thread_url(str(link_el.get("href") or ""), base, host)
        name = _plain(name_el.get_text(" ", strip=True), 64)
        if url and name:
            section_of.setdefault(url, name)
    default_section = str(feed.get("section") or "").strip()
    items: list[RawItem] = []
    seen: set[str] = set()

    for node in soup.select(".latestposts .lp-item"):
        link_el = node.select_one("a.lp-title[href]")
        if link_el is None:
            continue
        url = _thread_url(str(link_el.get("href") or ""), base, host)
        if not url or url in seen:
            continue
        tag_el = link_el.select_one("span[class]")  # "DATABASE", "SOURCE CODE" kabi teg — sarlavha emas
        tag = _plain(tag_el.get_text(" ", strip=True), 32) if tag_el is not None else ""
        if tag_el is not None:
            tag_el.extract()
        meta = node.select_one(".lp-meta")
        author = published = None
        if meta is not None:
            user_el = meta.select_one("a[href*='User-']")
            author = (_plain(user_el.get_text(" ", strip=True), 64) or None) if user_el is not None else None
            time_el = meta.select_one("span[title]")
            published = _mybb_time(str(time_el.get("title") or "")) if time_el is not None else None
        item = _index_item(title=link_el.get_text(" ", strip=True), url=url,
                           section=section_of.get(url) or default_section, author=author, published=published,
                           tag=tag, feed=feed, site=site)
        if item is not None:
            seen.add(url)
            items.append(item)

    for tr in soup.select("tr"):  # `Latest Posts` da ko'rinmagan bo'limlar — oxirgi mavzu qatorlaridan
        name_el = tr.select_one("a.forums__forum-name")
        link_el = tr.select_one("td.forums__last-post a[href]")
        if name_el is None or link_el is None:
            continue
        url = _thread_url(str(link_el.get("href") or ""), base, host)
        if not url or url in seen:
            continue
        td = link_el.find_parent("td") or tr
        time_el = td.select_one("span[title]")
        user_el = td.select_one("a[href*='User-']")
        item = _index_item(title=str(link_el.get("title") or "").strip() or link_el.get_text(" ", strip=True),
                           url=url, section=_plain(name_el.get_text(" ", strip=True), 64) or default_section,
                           author=(_plain(user_el.get_text(" ", strip=True), 64) or None) if user_el is not None else None,
                           published=_mybb_time(str(time_el.get("title") or "")) if time_el is not None else None,
                           tag="", feed=feed, site=site)
        if item is not None:
            seen.add(url)
            items.append(item)
    return items[:MAX_ITEMS_PER_FEED]


def parse_feed(content: bytes, feed: dict, site: str, host: str) -> list[RawItem]:
    head = content.lstrip()[:256].lower()
    if head.startswith((b"<!doctype html", b"<html")):
        return parse_mybb_index(content, feed, site, host)  # HTML — MyBB bosh sahifasi (RSS o'rniga)
    parsed = feedparser.parse(content)
    section = str(feed.get("section") or "").strip()
    category = feed.get("category") or None
    items: list[RawItem] = []
    for e in parsed.entries[:MAX_ITEMS_PER_FEED]:
        if is_personal_entry(e):
            continue  # butun sayt lentasida ham shaxsiy ma'lumot mavzulari olinmaydi
        title = _plain(getattr(e, "title", ""), 300)
        link = urldefrag(str(getattr(e, "link", "") or "").strip())[0]
        if not title or not is_onion_url(link) or _host(link) != host:
            continue  # boshqa xostga / oddiy saytga havola — olinmaydi
        author = _plain(getattr(e, "author", ""), 64) or None
        extra = {"forum": site, "section": section, "author": author, "title_key": title_key(title)}
        items.append(RawItem(
            title=title, url=link,
            summary=f"{site} · {section}" if section else site,  # post matni EMAS (sizgan ma'lumot namunasi bo'lishi mumkin)
            published=_published(e), category=category, channel="forum", actor=author,
            extra={k: v for k, v in extra.items() if v},
        ))
    return items


# ---------------------------------------------------------------- mavzuning birinchi posti (qisqa parcha)
# Iqtiboslar (blockquote / quote), kod bloklari, imzo va tahrir izohi tashlanadi — muallif o'zi yozgan matn qoladi.
_BODY_DROP = "blockquote, .quote, .codeblock, .code, .code_header, cite, script, style, .edited_div, .signature"


def parse_thread_body(content: bytes, limit: int) -> str:
    """MyBB `showthread` sahifasidan birinchi postning matnini QISQA parcha qilib qaytaradi (`limit` belgi).

    Faqat `.post_body` (muallifning o'z matni); iqtiboslar, kod bloklari, imzo tashlanadi. Topilmasa — bo'sh satr
    (metadata summary saqlanadi). Fayl / rasm / havola yuklab olinmaydi.
    """
    if limit <= 0:
        return ""
    soup = BeautifulSoup(content, "html.parser")
    body = soup.select_one("div.post_body") or soup.select_one("[id^='pid_']")
    if body is None:
        return ""
    for junk in body.select(_BODY_DROP):
        junk.extract()
    return _plain(body.get_text(" ", strip=True), limit)


@register
class OnionFeedConnector(Connector):
    kind = "onion_feed"
    title = "Tor (.onion) RSS lentasi — darknet forum mavzulari"
    config_fields = ("site",)  # `feeds` — obyektlar ro'yxati, JSON'da qoladi
    uses_tor = True
    slow_ms = 180_000  # 5 ta lenta Tor orqali: har biri 2–25 s

    def validate_config(self, config: dict) -> None:
        config = config or {}
        feeds = config.get("feeds")
        if not isinstance(feeds, list) or not 1 <= len(feeds) <= MAX_FEEDS:
            raise ConfigError(f"config.feeds — 1..{MAX_FEEDS} ta lenta ro'yxati bo'lishi kerak")
        hosts = set()
        for i, feed in enumerate(feeds):
            if not isinstance(feed, dict):
                raise ConfigError(f"config.feeds[{i}] — obyekt bo'lishi kerak")
            url = str(feed.get("url") or "")
            if not is_onion_url(url):
                raise ConfigError(f"config.feeds[{i}].url — faqat http(s)://<v3-manzil>.onion (Tor) bo'lishi mumkin")
            hosts.add(_host(url))
            cat = feed.get("category")
            if cat is not None and not (isinstance(cat, str) and _SLUG.fullmatch(cat)):
                raise ConfigError(f"config.feeds[{i}].category — kategoriya slug'i yoki null")
            sec = feed.get("section")
            if sec is not None and not (isinstance(sec, str) and len(sec) <= 64):
                raise ConfigError(f"config.feeds[{i}].section — ≤ 64 belgili satr")
            every = feed.get("every_minutes")
            if every is not None and not (isinstance(every, int) and not isinstance(every, bool) and 0 <= every <= 10080):
                raise ConfigError(f"config.feeds[{i}].every_minutes — 0..10080 (daqiqa)")
        if len(hosts) != 1:
            raise ConfigError("config.feeds — hamma lentalar bitta .onion saytdan bo'lishi kerak")
        site = config.get("site")
        if site is not None and not (isinstance(site, str) and len(site) <= 64):
            raise ConfigError("config.site — ≤ 64 belgili satr")
        mem = config.get("repost_memory", DEFAULT_MEMORY)
        if not isinstance(mem, int) or isinstance(mem, bool) or not 0 <= mem <= 5000:
            raise ConfigError("config.repost_memory — 0..5000")
        cap = config.get("max_requests_per_day", DEFAULT_DAILY_REQUESTS)
        if not isinstance(cap, int) or isinstance(cap, bool) or not 1 <= cap <= 500:
            raise ConfigError("config.max_requests_per_day — 1..500")
        excerpt = config.get("post_excerpt", False)
        if not isinstance(excerpt, bool):
            raise ConfigError("config.post_excerpt — true yoki false")
        chars = config.get("excerpt_chars", DEFAULT_EXCERPT_CHARS)
        if not isinstance(chars, int) or isinstance(chars, bool) or not 0 <= chars <= MAX_EXCERPT_CHARS:
            raise ConfigError(f"config.excerpt_chars — 0..{MAX_EXCERPT_CHARS}")

    def target_urls(self, source: SourceView) -> list[str]:
        # .onion DNS'da yo'q — SSRF (ommaviy IP) tekshiruvi qo'llanmaydi; xost validate_config'da (faqat v3 .onion)
        # va har so'rovda Tor mijozida tekshiriladi
        return []

    @staticmethod
    def _due(feed: dict, fetched_at: dict, now: datetime) -> bool:
        every = int(feed.get("every_minutes") or 0)
        last = fetched_at.get(feed["url"])
        if not every or not last:
            return True
        try:
            prev = datetime.fromisoformat(last)
        except (TypeError, ValueError):
            return True
        return now - prev >= timedelta(minutes=every * DUE_TOLERANCE)

    async def fetch(self, ctx: FetchContext) -> FetchResult:
        cfg = ctx.source.config
        self.validate_config(cfg)
        if ctx.tor is None:  # scheduler buni oldinroq AuthMissing qiladi; bu — himoya
            raise ConnectorError("Tor mijozi berilmagan")
        site = str(cfg.get("site") or ctx.source.name)[:64]
        memory = int(cfg.get("repost_memory", DEFAULT_MEMORY))
        cap = int(cfg.get("max_requests_per_day", DEFAULT_DAILY_REQUESTS))
        excerpt = bool(cfg.get("post_excerpt", False))
        excerpt_chars = int(cfg.get("excerpt_chars", DEFAULT_EXCERPT_CHARS))
        prev_state = dict(ctx.source.state or {})
        now = _now()
        today = now.date().isoformat()

        if ctx.dry_run:
            # "Sinash": faqat birinchi lenta; holat (xotira, jadval, limit) ishlatilmaydi va saqlanmaydi
            plan, known, seen_before, fetched_at, used = [cfg["feeds"][0]], set(), [], {}, 0
        else:
            seen_before = list(prev_state.get("seen") or [])
            known = set(seen_before)
            fetched_at = dict(prev_state.get("fetched_at") or {})
            budget = prev_state.get("budget") or {}
            used = int(budget.get("count") or 0) if budget.get("day") == today else 0
            plan = [f for f in cfg["feeds"] if self._due(f, fetched_at, now)]

        items: list[RawItem] = []
        status: int | None = None
        failures: list[ConnectorError] = []
        done = 0
        capped = False
        for feed in plan:
            if not ctx.dry_run and used >= cap:
                capped = True  # kunlik limit — qolgan lentalar ertaga (xato emas)
                break
            url = feed["url"]
            used += 1
            accept = {"Accept": "application/rss+xml, application/xml;q=0.9, text/html;q=0.9, */*;q=0.5"}
            try:
                resp = await ctx.tor.get(url, headers=accept, raise_errors=False)
                if is_pf_verify_page(resp):
                    # ALTCHA proof-of-work darvozasi (PwnForums): yechim → `pf_entry` cookie mijozda qoladi
                    await pass_verify(ctx.tor, url)
                    resp = await ctx.tor.get(url, headers=accept, raise_errors=False)
                if is_pf_verify_page(resp):
                    raise SourceBlocked("Manba blokladi: _pf_verify darvozasidan o'tilmadi",
                                        http_status=resp.status_code)
                raise_for_status(resp)
            except SourceBlocked:
                raise  # 403 / 429 / challenge — qolgan lentalarni ham so'rab o'tirmaymiz
            except ConnectorError as exc:  # bitta lenta (vaqt tugadi) — qolganlari baribir yig'iladi
                failures.append(exc)
                continue
            status = resp.status_code
            ctype = resp.headers.get("content-type", "").lower()
            got = await asyncio.to_thread(parse_feed, resp.content, feed, site, _host(url))
            if not got and "html" in ctype:
                raise SourceBlocked("Lenta o'rniga notanish HTML sahifa qaytdi (login / to'siq?)",
                                    http_status=status)
            items.extend(got)
            fetched_at[url] = now.isoformat()
            done += 1
        if failures and done == 0:
            raise failures[0]

        fresh: list[RawItem] = []
        batch: set[str] = set()
        for it in items:
            key = it.extra["title_key"]
            if key in known or key in batch:
                continue  # qayta e'lon qilingan reklama / bir xil mavzu
            batch.add(key)
            fresh.append(it)

        # `post_excerpt`: yangi mavzularning birinchi postidan qisqa parcha (har biri — qo'shimcha so'rov,
        # kunlik limitga hisoblanadi). Doxes / shaxsiy bo'lim ochilmaydi; blok belgisida ortiq so'ralmaydi.
        excerpts = 0
        if excerpt and excerpt_chars > 0 and fresh:
            accept = {"Accept": "text/html, */*;q=0.5"}
            for it in fresh:
                if is_personal_data(it.extra.get("section") or ""):
                    continue  # himoya: shaxsiy ma'lumot bo'limining mavzusi ochilmaydi
                if ctx.dry_run:
                    if excerpts >= DRY_RUN_BODY_LIMIT:
                        break  # "Sinash" — bir nechta namuna yetarli
                elif used >= cap:
                    capped = True  # kunlik limit — qolgan mavzu matnlari ertaga
                    break
                used += 1
                try:
                    resp = await ctx.tor.get(it.url, headers=accept, raise_errors=False)
                    if is_pf_verify_page(resp):  # cookie eskirgan bo'lsa — darvozani qayta yechamiz
                        await pass_verify(ctx.tor, it.url)
                        resp = await ctx.tor.get(it.url, headers=accept, raise_errors=False)
                    if is_pf_verify_page(resp):
                        break  # darvozadan o'tilmadi — ortiq mavzu ochmaymiz (metadata qoladi)
                    raise_for_status(resp)
                except (SourceBlocked, RateLimited):
                    break  # 403 / 429 / challenge — ortiq so'ramaymiz, yig'ilgan metadata saqlanadi
                except ConnectorError:
                    continue  # bu mavzu matni olinmadi (vaqt tugadi) — keyingisiga o'tamiz
                text = await asyncio.to_thread(parse_thread_body, resp.content, excerpt_chars)
                if text:
                    it.summary = text  # post matni (qisqa) — metadata o'rniga
                    it.extra["excerpt"] = text
                    excerpts += 1

        total = len(cfg["feeds"])
        note = f"lentalar: {done}/{total}"
        if len(plan) < total:
            note += " (qolganlari hali navbatda emas)"
        if capped:
            note += f"; kunlik so'rov limiti ({cap}) tugadi — qolgan lentalar ertaga"
        if excerpt:
            note += f"; matn parchasi: {excerpts}"
        if failures:
            note += f"; {len(failures)} ta lenta xato: {failures[0]}"[:300]
        if ctx.dry_run:
            return FetchResult(fresh, status, note=note)
        new_keys = list(dict.fromkeys(it.extra["title_key"] for it in fresh))
        seen = (new_keys + seen_before)[:memory] if memory else []
        known_urls = {f["url"] for f in cfg["feeds"]}
        state = {**prev_state, "seen": seen, "budget": {"day": today, "count": used},
                 "fetched_at": {u: t for u, t in fetched_at.items() if u in known_urls}}
        return FetchResult(fresh, status, state=state, note=note)
