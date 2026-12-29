"""Onion havolasidan forumni tanish: manzilni ajratish, lentani topish, MyBB bo'limlari va ulardan `config.feeds`.

Sof mantiq (baza yo'q). Qoidalar — `onion_feed` bilan bir xil (docs/connectors.md): faqat Tor mijozi, faqat lenta /
syndication manzillari (bosh sahifa va mavzu sahifalari emas), bitta tanishda ko'pi bilan `MAX_REQUESTS` so'rov;
403 / 429 / login / CAPTCHA — darhol to'xtash.

Ikki istisno:
- `_pf_verify` ALTCHA proof-of-work darvozasi (PwnForums) — login emas: `pf_verify.pass_verify` bilan yechiladi va
  probe qaytariladi (cookie mijozda qoladi, keyingi probe'lar darvozasiz o'tadi).
- MyBB mehmonga RSS'ni yopgan bo'lsa (403 "Board Message") — bosh sahifadagi `Latest Posts` olinadi
  (`engine="mybb_index"`, `feed_url`=bosh sahifa; mehmonga ochiq yagona ro'yxat).
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Protocol
from urllib.parse import urljoin, urlsplit

import feedparser
import httpx
from bs4 import BeautifulSoup

from app.services.connectors.base import AuthMissing, ConnectorError, SourceBlocked
from app.services.connectors.http import HttpFetcher, looks_like_challenge, raise_for_status
from app.services.connectors.onion_feed import _plain, is_personal_data, is_personal_entry, parse_mybb_index
from app.services.connectors.pf_verify import is_pf_verify_page, pass_verify

MAX_REQUESTS = 4
MAX_SECTIONS = 300
MAX_NAME = 64

_ONION = re.compile(
    r"(?:(?P<scheme>https?)://)?(?<![a-z0-9.-])(?P<host>(?:[a-z0-9-]+\.)*(?P<label>[a-z0-9]+)\.onion)"
    r"(?![a-z0-9-]|\.[a-z0-9])(?P<port>:\d{1,5})?(?P<path>/[^\s\"'<>()\[\]{}|`]*)?",
    re.IGNORECASE,
)
_FORUM_DIRS = {"forum", "forums", "board", "community", "bb"}  # "/forum" (oxirida "/" siz) — papka
_FEED_ENDINGS = (".rss", ".xml", "/rss", "/feed", "feed.php")


class OnionError(Exception):
    """API xato kodi; `reason` — i18n katalogidagi izoh kaliti, `message` — tayyor matn."""

    def __init__(self, code: str, reason: str | None = None, message: str = "", **params: str) -> None:
        super().__init__(reason or message or code)
        self.code, self.reason, self.message, self.params = code, reason, message, params


# ---------------------------------------------------------------- manzil
@dataclass
class Address:
    base: str  # forum papkasi: http://host/ yoki http://host/forum/
    host: str
    feed_url: str | None  # qo'yilgan havolaning o'zi lentaga o'xshasa


def is_v3_label(label: str) -> bool:
    """v3 manzil: base32(pubkey(32) + checksum(2) + 0x03); checksum = sha3_256(".onion checksum"+pubkey+ver)[:2]."""
    if len(label) != 56:
        return False
    try:
        raw = base64.b32decode(label.upper())
    except binascii.Error:
        return False
    pubkey, checksum, version = raw[:32], raw[32:34], raw[34:]
    return version == b"\x03" and hashlib.sha3_256(b".onion checksum" + pubkey + version).digest()[:2] == checksum


def _directory(path: str) -> str:
    """Havola yo'lidan forum papkasi (fayl, mavzu va lenta qismlari tashlanadi)."""
    parts = [p for p in path.split("/") if p]
    is_dir = path.endswith("/")
    for i, part in enumerate(parts):
        route = part == "forums" and i + 1 < len(parts) and not parts[i + 1].endswith(".php")  # XenForo yo'li
        if part in ("threads", "members", "whats-new") or route:
            parts, is_dir = parts[:i], True
            break
    if parts and not is_dir and parts[-1].lower() not in _FORUM_DIRS:
        parts.pop()
    elif parts and parts[-1].lower() in ("feed", "rss"):
        parts.pop()
    return "/" + "".join(f"{p}/" for p in parts)


def parse_address(text: str) -> Address:
    """Admin nusxalagan istalgan matndan bitta v3 .onion manzil."""
    matches = list(_ONION.finditer(text))
    if not matches:
        raise OnionError("onion_address_invalid", "onion_reason_missing")
    labels = list(dict.fromkeys(m["label"].lower() for m in matches))
    if len(labels) > 1:
        raise OnionError("onion_address_invalid", "onion_reason_multiple")
    if len(labels[0]) == 16:
        raise OnionError("onion_address_invalid", "onion_reason_v2")
    if not is_v3_label(labels[0]):
        raise OnionError("onion_address_invalid", "onion_reason_checksum")
    m = next((m for m in matches if len(m["path"] or "") > 1), matches[0])
    host = m["host"].lower()
    port = m["port"] if m["port"] and 0 < int(m["port"][1:]) < 65536 else ""
    root = f"{(m['scheme'] or 'http').lower()}://{host}{port}"
    target = (m["path"] or "/").split("#")[0].rstrip(".,;:!")
    path, _, query = target.partition("?")
    feed_url = None
    if path.rstrip("/").lower().endswith(_FEED_ENDINGS):
        feed_url = root + path + (f"?{query}" if query else "")
    return Address(base=root + _directory(path or "/"), host=host, feed_url=feed_url)


# ---------------------------------------------------------------- bo'limlar va tavsiya
@dataclass
class Section:
    id: str
    name: str
    group: str | None
    category: str | None
    selected: bool
    allowed: bool


def _words(*words: str) -> re.Pattern[str]:
    return re.compile("|".join(words))


# Tartib muhim: "Leaks Market" — sotuv. \b — "blogs", "epoch", "Photoshop" mos kelmasin
_SALE = _words("market", "access", "sell", r"\bshop", "auction")
_CREDENTIALS = _words("stealer", r"\blogs", "combo", "credential", "account", "password")
_LEAK = _words("database", "leak", "breach", "dump", "source code")
_MALWARE = _words("malware", "exploit", "vulnerab", "0day", "zero-day", "ransom", "botnet", r"\bpoc")
_CATEGORIES = ((_SALE, "darkweb-sale"), (_CREDENTIALS, "credentials"), (_LEAK, "leak"), (_MALWARE, None))
_NOT_SELECTED = _words(
    "removed", "discussion", "tutorial", "premium", r"\bvip", "archive", r"\bgame", "staff", "support", "lounge",
    "combo", r"\blead", r"\bexam", "service", "currency", "buyer",
)


def suggest(name: str) -> tuple[str | None, bool]:
    """(kategoriya, oldindan belgilansinmi) — bo'lim nomidan."""
    low = name.lower()
    if is_personal_data(low):
        return None, False
    for pattern, category in _CATEGORIES:
        if pattern.search(low):
            return category, not _NOT_SELECTED.search(low)
    return None, False


def parse_sections(select) -> list[Section]:
    """MyBB `select[name="forums[]"]`: ierarxiya matn boshidagi nbsp bilan (0, 4, 8 ta)."""
    rows: list[tuple[str, str, int]] = []
    for option in select.find_all("option"):
        value = str(option.get("value") or "").strip()
        if not re.fullmatch(r"[0-9]{1,9}", value):
            continue  # "all"
        raw = option.get_text()
        name = " ".join(raw.split())[:MAX_NAME]
        if name:
            rows.append((value, name, raw[:len(raw) - len(raw.lstrip())].count("\xa0") // 4))
    sections: list[Section] = []
    parents: list[str] = []  # joriy bo'limning yuqoridagi nomlari
    for i, (value, name, depth) in enumerate(rows):
        del parents[depth:]
        group = parents[0] if parents else None
        personal = any(is_personal_data(n) for n in (*parents, name))
        is_group = depth == 0 and i + 1 < len(rows) and rows[i + 1][2] > 0
        parents.append(name)
        if is_group:
            continue
        category, selected = (None, False) if personal else suggest(name)
        sections.append(Section(value, name, group, category, selected, not personal))
    return sections[:MAX_SECTIONS]


# ---------------------------------------------------------------- config.feeds
class SectionRef(Protocol):
    id: str
    name: str
    category: str | None


# kategoriya → (every_minutes, limit): sizishlar har yig'ishda, sekin bo'limlar kamroq
_PACE: dict[str | None, tuple[int, int]] = {
    "leak": (0, 30), "credentials": (120, 20), "darkweb-sale": (120, 20), "fraud": (180, 20), None: (720, 10),
}
_DEFAULT_PACE = (120, 20)
_ORDER = ("leak", "credentials", "darkweb-sale", "fraud")  # "Sinash" faqat birinchi lentani so'raydi


def build_feeds(address: str, sections: Iterable[SectionRef]) -> list[dict]:
    """Tanlangan bo'limlar — kategoriya bo'yicha bittadan `syndication.php` lentasi."""
    groups: dict[str | None, dict[str, str]] = {}
    for s in sections:
        if not re.fullmatch(r"[0-9]{1,9}", s.id):
            raise OnionError("config_invalid", "onion_reason_section_id")
        if is_personal_data(s.name):
            raise OnionError("config_invalid", "onion_reason_dox", name=s.name[:MAX_NAME])
        groups.setdefault(s.category or None, {}).setdefault(s.id, " ".join(s.name.split()))
    feeds = []
    for category in sorted(groups, key=lambda c: _ORDER.index(c) if c in _ORDER else len(_ORDER) + (c is None)):
        ids = groups[category]
        every, limit = _PACE.get(category, _DEFAULT_PACE)
        feeds.append({
            "url": f"{address}syndication.php?fid={','.join(ids)}&limit={limit}", "category": category,
            "section": " / ".join(ids.values())[:MAX_NAME], "every_minutes": every,
        })
    return feeds


# ---------------------------------------------------------------- tanish (Tor so'rovlari)
@dataclass
class Discovery:
    engine: str
    site: str | None
    sections: list[Section] = field(default_factory=list)
    feed_url: str | None = None
    samples: list[str] = field(default_factory=list)


_ACCEPT = "text/html, application/rss+xml, application/atom+xml, application/xml;q=0.9, */*;q=0.5"
_LOGIN_URL = re.compile(r"log-?in|sign-?in|register|member\.php|ucp\.php|captcha|queue|ddos", re.IGNORECASE)
_LOGIN_TITLE = re.compile(r"\blog ?-?in\b|\bsign ?-?in\b")
_LOGIN_TEXT = re.compile(
    r"not logged in|do not have permission|must be logged[ -]in|must (log ?in|be registered)|"
    r"please log ?in|login required"
)


def _is_wall(resp: httpx.Response, soup: BeautifulSoup) -> bool:
    """Login / CAPTCHA / navbat sahifasimi (MyBB'da har sahifada yashirin login oynasi bor — matni ham tekshiriladi)."""
    if looks_like_challenge(resp):
        return True
    title = soup.title.get_text().lower() if soup.title else ""
    if "captcha" in title or "queue" in title or soup.select_one('input[name*="captcha" i]'):
        return True
    if not soup.select_one('input[type="password" i]'):
        return False
    return bool(_LOGIN_TITLE.search(title) or _LOGIN_TEXT.search(soup.get_text(" ").lower()))


def _same_page(a: str, b: str) -> bool:
    """Redirect faqat sxema yoki oxirgi "/" ni o'zgartirganmi."""
    x, y = urlsplit(a), urlsplit(b)
    return (x.hostname, x.path.rstrip("/"), x.query) == (y.hostname, y.path.rstrip("/"), y.query)


def _feed_engine(url: str) -> str:
    path = urlsplit(url).path.lower()
    if path.endswith("feed.php"):
        return "phpbb"
    return "xenforo" if path.endswith(".rss") and "forums/" in path else "rss"


def _read(resp: httpx.Response, engine: str, url: str) -> Discovery | None:
    """Javobdan forum: MyBB bo'lim tanlash sahifasi yoki lenta; mos kelmasa None; to'siq sahifasi — xato."""
    head = resp.content.lstrip()[:200].lower()
    is_html = "html" in resp.headers.get("content-type", "").lower() or head.startswith((b"<!doctype html", b"<html"))
    if engine != "mybb":
        parsed = feedparser.parse(resp.content)
        if parsed.version and not head.startswith((b"<!doctype html", b"<html")):
            titles = [_plain(e.get("title"), 200) for e in parsed.entries if not is_personal_entry(e)]
            return Discovery(engine=engine, site=_plain(parsed.feed.get("title"), MAX_NAME) or None, feed_url=url,
                             samples=[t for t in titles if t][:3])
    if not is_html:
        return None
    soup = BeautifulSoup(resp.content, "html.parser")
    select = soup.select_one('select[name="forums[]"]') if engine == "mybb" else None
    sections = parse_sections(select) if select else []
    if sections:
        title = " ".join(soup.title.get_text().split()) if soup.title else ""
        return Discovery(engine="mybb", site=title.rsplit(" - ", 1)[0][:MAX_NAME] or None, sections=sections)
    if _is_wall(resp, soup):
        raise OnionError("onion_blocked", "onion_reason_login")
    return None


def _mybb_no_permission(resp: httpx.Response) -> bool:
    """MyBB "Board Message: not logged in / do not have permission" sahifasimi (mehmonga RSS yopiq)."""
    if "html" not in resp.headers.get("content-type", "").lower():
        return False
    body = resp.content[:200_000].lower()  # MyBB sahifasida bu matn ~80 KB da bo'ladi
    return b"mybb" in body and (b"board message" in body or b"do not have permission" in body)


def _read_index(resp: httpx.Response, url: str) -> Discovery | None:
    """MyBB bosh sahifasi (mehmonda `Latest Posts` / oxirgi mavzular) — `mybb_index` discovery."""
    soup = BeautifulSoup(resp.content, "html.parser")
    if soup.select_one(".latestposts .lp-item") is None and soup.select_one("td.forums__last-post") is None:
        return None
    title = " ".join(soup.title.get_text().split()) if soup.title else ""
    site = title.rsplit(" - ", 1)[0][:MAX_NAME] or None
    items = parse_mybb_index(resp.content, {"category": None, "url": url}, site or "", urlsplit(url).hostname or "")
    return Discovery(engine="mybb_index", site=site, feed_url=url, samples=[it.title for it in items][:3])


async def _discover_index(tor: HttpFetcher, address: Address) -> Discovery | None:
    """RSS mehmonga yopiq MyBB: bosh sahifani oladi (darvoza chiqsa — yechib, bir marta qayta so'raydi)."""
    url = address.base
    for attempt in (0, 1):
        try:
            resp = await tor.get(url, headers={"Accept": _ACCEPT}, expect_html=True, follow_redirects=False,
                                 raise_errors=False)
        except ConnectorError:
            return None
        if is_pf_verify_page(resp):
            if attempt:
                return None
            try:
                await pass_verify(tor, url)
            except ConnectorError:
                return None
            continue
        if resp.status_code != 200 or "html" not in resp.headers.get("content-type", "").lower():
            return None
        return await asyncio.to_thread(_read_index, resp, url)
    return None


async def discover(tor: HttpFetcher, address: Address) -> Discovery:
    """Lentani topadi: qo'yilgan havola → MyBB → XenForo → phpBB → `feed/`; birinchi topilganida to'xtaydi.

    `_pf_verify` darvozasi chiqsa yechiladi; MyBB mehmonga RSS'ni yopgan bo'lsa — bosh sahifadagi `Latest Posts`
    (`mybb_index`).
    """
    probes: dict[str, str] = {}
    if address.feed_url:
        probes[address.feed_url] = _feed_engine(address.feed_url)
    for path, engine in (("misc.php?action=syndication", "mybb"), ("forums/-/index.rss", "xenforo"),
                         ("feed.php", "phpbb"), ("feed/", "rss")):
        probes.setdefault(address.base + path, engine)

    queue = list(probes.items())
    answered = False  # kamida bitta 5xx bo'lmagan javob
    last_error = ""
    sent = 0
    gated = False  # `_pf_verify` darvozasi bir marta yechiladi
    mybb_denied = False  # MyBB javob berdi, lekin mehmonga ruxsat yo'q (RSS yopiq)
    while queue and sent < MAX_REQUESTS:
        url, engine = queue.pop(0)
        sent += 1
        try:
            # redirect'ga ergashilmaydi: bosh sahifa / login so'ralib qolmasin va so'rovlar soni oshmasin
            resp = await tor.get(url, headers={"Accept": _ACCEPT}, expect_html=True, follow_redirects=False,
                                 raise_errors=False)
            if is_pf_verify_page(resp):
                if gated:
                    raise OnionError("onion_blocked", "onion_reason_login")
                await pass_verify(tor, url)  # SourceBlocked / ConnectorError — pastda
                gated = True
                queue.insert(0, (url, engine))  # darvozadan keyin shu probe qaytariladi
                continue
            raise_for_status(resp, expect_html=True)
        except (SourceBlocked, AuthMissing) as exc:
            if isinstance(exc, SourceBlocked) and exc.http_status == 403 and _mybb_no_permission(resp):
                mybb_denied = True  # MyBB, lekin mehmon uchun yopiq — bosh sahifadagi ro'yxatni ko'ramiz
                break
            raise OnionError("onion_blocked", message=str(exc)) from exc
        except ConnectorError as exc:
            last_error = str(exc)
            if exc.http_status is None and sent == 1:
                raise OnionError("onion_unreachable", message=last_error) from exc
            answered = answered or (exc.http_status is not None and exc.http_status < 500)
            continue
        answered = True
        if resp.is_redirect:
            target = urljoin(url, resp.headers.get("location", ""))
            if _same_page(url, target) and target != url:
                queue.insert(0, (target, engine))
            elif _LOGIN_URL.search(urlsplit(target)._replace(scheme="", netloc="").geturl()):
                raise OnionError("onion_blocked", "onion_reason_login")
            continue
        found = await asyncio.to_thread(_read, resp, engine, url)
        if found:
            return found
    if mybb_denied:
        found = await _discover_index(tor, address)
        if found:
            return found
    if not answered:
        raise OnionError("onion_unreachable", message=last_error)
    raise OnionError("onion_feed_not_found")
