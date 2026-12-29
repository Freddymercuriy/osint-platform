"""HTTP qatlami: xostlar bo'yicha navbat va pauza, shartli so'rovlar, holat kodlarini xatolarga aylantirish,
SSRF himoyasi.

- Bir xostga bir vaqtda bitta so'rov; ketma-ket so'rovlar orasida tasodifiy 1–4 s pauza. Ba'zi xostlarga uzunroq
  (`HOST_PAUSE_RANGE`: Google News bir IP'dan qisqa vaqtdagi ketma-ket so'rovlarni 429 bilan cheklaydi — bir nechta
  Google News manbasi bir paytga to'g'ri kelsa ham so'rovlar 20–40 s oraliq bilan ketadi). 429 dan keyin shu xostga
  keyingi so'rov kamida `RATE_LIMIT_COOLDOWN` (yoki Retry-After) o'tgach. Navbatda kutilgan vaqt `GATE_WAIT` ga
  yoziladi — manbaning tezligi (latency) o'z xushmuomalaligimiz bilan buzilmasin.
- `If-None-Match` / `If-Modified-Since` — manba ETag / Last-Modified bergan bo'lsa; 304 → "o'zgarmagan".
- 401 → AuthMissing; 403 / challenge sahifasi → SourceBlocked; 429 / 503+Retry-After → RateLimited.
- Har so'rovdan oldin (redirect'lar ham) xost DNS orqali tekshiriladi: xususiy, loopback, link-local va
  boshqa ichki manzillarga so'rov yuborilmaydi (admin kiritgan URL server ichkarisiga yo'l bo'lmasligi uchun).

User-Agent ochiq aytadi: bu platformaning o'quvchisi (brauzerga o'xshatilmaydi).

Tor (`HttpFetcher.create_tor`) — alohida mijoz, faqat `.onion` (v3) xostlarga, redirect'lar ham tekshiriladi:
oddiy saytlar Tor chiqish tugunlari orqali so'ralmaydi, `.onion` esa oddiy mijozda (DNS'ga ham) hech qachon.
"""

from __future__ import annotations

import asyncio
import ipaddress
import random
import re
import socket
import time
from contextvars import ContextVar
from email.utils import parsedate_to_datetime
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx

from app.services.connectors.base import (
    AuthMissing,
    ConfigError,
    ConnectorError,
    RateLimited,
    SourceBlocked,
)

USER_AGENT = "Mozilla/5.0 (compatible; OSINT-Platform/2.0; +https://github.com/Freddymercuriy/osint-platform)"
TIMEOUT = httpx.Timeout(20.0, connect=10.0)
MAX_BYTES = 25 * 1024 * 1024

# Bir xostga ketma-ket so'rovlar orasidagi pauza (s). Testlar 0 qiladi (unda xostga xos pauza va 429 tanaffusi ham yo'q).
PAUSE_RANGE: tuple[float, float] = (1.0, 4.0)
HOST_PAUSE_RANGE: dict[str, tuple[float, float]] = {"news.google.com": (20.0, 40.0)}
RATE_LIMIT_COOLDOWN: tuple[float, float] = (90.0, 300.0)  # 429 dan keyin xostga: kamida / ko'pi bilan (Retry-After bilan)
# Tor: zanjir qurish + yashirin servis sekin (bitta so'rov 2–25 s); yashirin saytga so'rovlar orasida uzunroq pauza
ONION_TIMEOUT = httpx.Timeout(90.0, connect=60.0)
ONION_PAUSE_RANGE: tuple[float, float] = (10.0, 30.0)  # forum bizni bot deb to'smasin (onion_feed qoidalari)
_ONION_HOST = re.compile(r"(?:[a-z0-9-]+\.)*[a-z2-7]{56}\.onion")  # faqat v3 manzil (v2 — 2021 dan ishlamaydi)
# Joriy vazifa (masalan bitta manba yig'ilishi) xost navbatida kutgan soniyalar — [jami]; None — sanalmaydi
GATE_WAIT: ContextVar[list[float] | None] = ContextVar("gate_wait", default=None)

_CHALLENGE_MARKERS = (
    "cf-browser-verification", "challenge-platform", "cf_chl_", "just a moment...", "attention required!",
    "g-recaptcha", "h-captcha", "hcaptcha.com", "captcha-delivery", "ddos-guard", "please enable javascript and cookies",
    # JS proof-of-work tekshiruvi (`__js_p_` cookie, `get_jhash`) — MDH hostinglarida keng tarqalgan (kz.kursiv.media)
    "get_jhash(", "__js_p_",
    "firewall captcha",  # sts.kz: qisqa vaqtda ko'p so'rovdan keyin
    # ALTCHA proof-of-work darvozasi (`_pf_verify`, <altcha-widget>) — PwnForums kabi .onion forumlar;
    # onion_feed / onion_discover uni `pf_verify.pass_verify` bilan yechadi, qolganlar uchun — to'siq
    "_pf_verify/", "altcha-widget",
)
# Challenge sahifalari ko'pincha boshida katta base64 rasm (spinner) saqlaydi — belgilar 6 KB dan keyin qolmasin
_DATA_URI = re.compile(r"data:[\w.+/-]+;base64,[\w+/=\s]+", re.IGNORECASE)


# ---------------------------------------------------------------- SSRF
class BlockedAddress(ConfigError):
    pass


def _resolve(host: str) -> list[str]:
    return list({ai[4][0] for ai in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)})


# Testlar almashtiradi (tarmoqsiz)
RESOLVER = _resolve

# Muvaffaqiyatli DNS javoblari qisqa muddat keshlanadi (har so'rovda qayta resolve qilinmasin)
DNS_TTL = 300.0
_dns_cache: dict[str, tuple[list[str], float]] = {}


def _is_public(ip: str) -> bool:
    addr = ipaddress.ip_address(ip.split("%", 1)[0])
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return not (
        addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_multicast
        or addr.is_reserved or addr.is_unspecified or not addr.is_global
    )


async def assert_public_url(url: str) -> None:
    """URL sxemasi http(s) va xost faqat ommaviy manzillarga resolve bo'lishi kerak."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise BlockedAddress(f"Faqat http(s) URL ruxsat etilgan: {url[:120]}")
    host = parts.hostname
    if host.lower().rstrip(".").endswith(".onion"):
        # Oddiy mijoz .onion'ni DNS'ga ham so'ramaydi (manzil tizim resolveriga sizmasin) — faqat Tor mijozi
        raise BlockedAddress(f".onion manzil faqat Tor orqali (onion_feed): {host[:80]}")
    cached = _dns_cache.get(host)
    if cached and cached[1] > time.monotonic():
        ips = cached[0]
    else:
        try:
            ips = [host] if _is_ip(host) else await asyncio.to_thread(RESOLVER, host)
        except OSError as exc:
            raise ConnectorError(f"DNS: {host} topilmadi ({exc})") from exc
        if ips:
            _dns_cache[host] = (ips, time.monotonic() + DNS_TTL)
    if not ips:
        raise ConnectorError(f"DNS: {host} topilmadi")
    bad = [ip for ip in ips if not _is_public(ip)]
    if bad:
        raise BlockedAddress(f"Ichki/xususiy manzil taqiqlangan: {host} → {', '.join(sorted(bad))}")


def is_onion_url(url: str) -> bool:
    """http(s) va xost — v3 .onion manzil (yoki uning subdomeni)."""
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(_ONION_HOST.fullmatch((parts.hostname or "").lower()))


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


# ---------------------------------------------------------------- xostlar navbati
class _HostGate:
    __slots__ = ("lock", "ready_at")

    def __init__(self) -> None:
        self.lock = asyncio.Lock()
        self.ready_at = 0.0


_gates: dict[str, _HostGate] = {}


def _gate(host: str) -> _HostGate:
    gate = _gates.get(host)
    if gate is None:
        gate = _gates[host] = _HostGate()
    return gate


def reset_gates() -> None:
    _gates.clear()
    _dns_cache.clear()


# Sayt tomonidagi server xatolari — admin va Events banneri uchun tushunarli izoh (kod "HTTP NNN" ko'rinishida qoladi)
SERVER_ERRORS = {
    500: "sayt serverida ichki xato",
    502: "sayt shlyuzi (proxy) noto'g'ri javob oldi",
    503: "sayt vaqtincha ishlamayapti",
    504: "sayt shlyuzi serverdan javob kutib qoldi",
    520: "Cloudflare: sayt serveri noma'lum xato qaytardi",
    521: "Cloudflare: sayt serveri ulanishni rad etdi (o'chiq)",
    522: "Cloudflare: sayt serveri javob bermadi (ulanish vaqti tugadi)",
    523: "Cloudflare: sayt serveriga yo'l topilmadi",
    524: "Cloudflare: sayt serveri javobi kechikdi",
    525: "Cloudflare: sayt serveri bilan SSL ulanishi o'rnatilmadi",
    526: "Cloudflare: sayt serverining SSL sertifikati yaroqsiz",
}


def http_error_text(code: int) -> str:
    """'HTTP 522 — Cloudflare: sayt serveri javob bermadi (...)'; noma'lum kod — 'HTTP 418'."""
    note = SERVER_ERRORS.get(code)
    return f"HTTP {code} — {note}" if note else f"HTTP {code}"


# ---------------------------------------------------------------- yordamchilar
def parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    value = value.strip()
    if value.isdigit():
        return float(value)
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max(0.0, (when - datetime.now(UTC)).total_seconds())


def looks_like_challenge(resp: httpx.Response) -> bool:
    if resp.headers.get("cf-mitigated", "").lower() == "challenge":
        return True
    ctype = resp.headers.get("content-type", "")
    if "html" not in ctype:
        return False
    head = _DATA_URI.sub("data:", resp.text[:65_536])[:6000].lower()
    return any(m in head for m in _CHALLENGE_MARKERS)


def raise_for_status(resp: httpx.Response, expect_html: bool = False) -> None:
    """Holat kodi / challenge sahifasini manba xatosiga aylantiradi."""
    code = resp.status_code
    if code == 401:
        raise AuthMissing("Kalit rad etildi yoki talab qilinadi (HTTP 401)", http_status=code)
    if code == 429 or (code == 503 and resp.headers.get("retry-after")):
        raise RateLimited(f"So'rovlar cheklandi (HTTP {code})", http_status=code,
                          retry_after=parse_retry_after(resp.headers.get("retry-after")))
    if code == 403 or (code in (503, 520, 521, 522, 523) and looks_like_challenge(resp)):
        why = "challenge/CAPTCHA sahifasi" if looks_like_challenge(resp) else "kirish taqiqlandi"
        raise SourceBlocked(f"Manba blokladi: {why} (HTTP {code})", http_status=code)
    if code >= 400:
        raise ConnectorError(http_error_text(code), http_status=code)
    if not expect_html and code == 200 and looks_like_challenge(resp):
        raise SourceBlocked("Manba blokladi: challenge/CAPTCHA sahifasi qaytdi", http_status=code)


class HttpFetcher:
    """Ulagichlar ishlatadigan HTTP mijoz (bitta jarayonda bitta `httpx.AsyncClient`)."""

    def __init__(self, client: httpx.AsyncClient, ssrf_guard: bool = True,
                 pause_range: tuple[float, float] | None = None) -> None:
        self.client = client
        self.ssrf_guard = ssrf_guard
        # None — umumiy PAUSE_RANGE (begona saytlarga xushmuomalalik); o'z servislarimiz uchun (0, 0)
        self.pause_range = pause_range
        self.requests = 0
        self.last_status: int | None = None

    @classmethod
    def create(cls, transport: httpx.AsyncBaseTransport | None = None, ssrf_guard: bool = True,
               pause_range: tuple[float, float] | None = None) -> HttpFetcher:
        holder: dict[str, HttpFetcher] = {}

        async def _check(request: httpx.Request) -> None:
            if holder["self"].ssrf_guard:
                await assert_public_url(str(request.url))

        client = httpx.AsyncClient(
            timeout=TIMEOUT,
            headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"},
            follow_redirects=True,
            max_redirects=5,
            transport=transport,
            event_hooks={"request": [_check]},
        )
        fetcher = cls(client, ssrf_guard=ssrf_guard, pause_range=pause_range)
        holder["self"] = fetcher
        return fetcher

    @classmethod
    def create_tor(cls, proxy_url: str, transport: httpx.AsyncBaseTransport | None = None) -> HttpFetcher:
        """Tor SOCKS proksi orqali mijoz — faqat .onion (v3) xostlarga, har so'rov va redirect'da tekshiriladi.

        `transport` (testlar) berilsa proksi ishlatilmaydi. Muhitdagi HTTP(S)_PROXY hisobga olinmaydi
        (`trust_env=False`) — so'rov Tor'dan boshqa yo'l bilan ketmasin.
        """

        async def _onion_only(request: httpx.Request) -> None:
            if not is_onion_url(str(request.url)):
                raise BlockedAddress(f"Tor mijozi faqat .onion manzillarga: {(request.url.host or '?')[:80]}")

        client = httpx.AsyncClient(
            timeout=ONION_TIMEOUT,
            headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"},
            follow_redirects=True,
            max_redirects=5,
            proxy=None if transport is not None else proxy_url,
            transport=transport,
            trust_env=False,
            event_hooks={"request": [_onion_only]},
        )
        return cls(client, ssrf_guard=False)

    async def aclose(self) -> None:
        await self.client.aclose()

    async def request(
        self,
        method: str,
        url: str,
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        expect_html: bool = False,
        allow_not_modified: bool = False,
        raise_errors: bool = True,
        **kwargs,
    ) -> httpx.Response:
        host = urlsplit(url).hostname or ""
        headers = dict(kwargs.pop("headers", None) or {})
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified
        gate = _gate(host)
        polite = self.pause_range is None and PAUSE_RANGE[1] > 0  # begona sayt (o'z servisimiz / test emas)
        async with gate.lock:
            wait = gate.ready_at - time.monotonic()
            if wait > 0:
                await asyncio.sleep(wait)
                acc = GATE_WAIT.get()
                if acc is not None:
                    acc[0] += wait
            try:
                resp = await self.client.request(method, url, headers=headers, **kwargs)
            except httpx.TimeoutException as exc:
                raise ConnectorError(f"Vaqt tugadi: {host}") from exc
            except ConfigError:
                raise
            except httpx.HTTPError as exc:
                raise ConnectorError(f"Ulanish xatosi: {host}: {type(exc).__name__}") from exc
            finally:
                lo, hi = PAUSE_RANGE if self.pause_range is None else self.pause_range
                if polite and host in HOST_PAUSE_RANGE:
                    lo, hi = HOST_PAUSE_RANGE[host]
                elif polite and host.endswith(".onion"):
                    lo, hi = ONION_PAUSE_RANGE
                gate.ready_at = time.monotonic() + (random.uniform(lo, hi) if hi > 0 else 0)
            if polite and resp.status_code == 429:  # xost cheklov qo'ydi — boshqa manbalar ham darhol urinmasin
                asked = parse_retry_after(resp.headers.get("retry-after")) or 0.0
                pause = min(max(asked, RATE_LIMIT_COOLDOWN[0]), RATE_LIMIT_COOLDOWN[1])
                gate.ready_at = max(gate.ready_at, time.monotonic() + pause)
        self.requests += 1
        self.last_status = resp.status_code
        length = resp.headers.get("content-length")
        if length and length.isdigit() and int(length) > MAX_BYTES:
            raise ConnectorError(f"Javob juda katta ({int(length) // 1024 // 1024} MB)", http_status=resp.status_code)
        if resp.status_code == 304 and allow_not_modified:
            return resp
        if raise_errors:
            raise_for_status(resp, expect_html=expect_html)
        return resp

    async def get(self, url: str, **kwargs) -> httpx.Response:
        return await self.request("GET", url, **kwargs)

    async def post(self, url: str, **kwargs) -> httpx.Response:
        return await self.request("POST", url, **kwargs)
