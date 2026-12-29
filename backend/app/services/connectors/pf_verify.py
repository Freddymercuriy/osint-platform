"""`_pf_verify` — ALTCHA proof-of-work darvozasi (PwnForums kabi .onion forumlar oldida).

Ba'zi .onion forumlar mehmonga sahifa o'rniga "Verify Humanity" darvozasini ko'rsatadi
(`/_pf_verify/...`, `<altcha-widget>`). Bu login ham, akkaunt ham emas — oddiy **proof-of-work**:
challenge berilgan `counter` ni topishi kerak, shunda

    PBKDF2/SHA-256(password = nonce || uint32_be(counter), salt, iterations = cost,
                   dkLen = keyLength)

natijasining boshidagi `keyPrefix` baytlari challenge'dagi qiymatga teng bo'ladi. Yechim
`POST /_pf_verify/verify` ga yuboriladi va sayt `pf_entry` cookie beradi (Max-Age ~8 soat).
Keyingi so'rovlar shu cookie bilan darvozasiz o'tadi.

Platforma buni Tor mijozi orqali avtomatik bajaradi (`pass_verify`): cookie `ctx.tor.client`
ning cookie savatida qoladi (mijoz jarayon davomida bitta). Login / parol / akkaunt yo'q,
User-Agent o'zgartirilmaydi, sayt so'ragan har bir so'rov orasidagi pauza (ONION_PAUSE_RANGE)
saqlanadi — `pass_verify` ham oddiy `tor.get/post` orqali yuradi.

Protokol manbasi: saytning o'z `/_pf_verify/static/check.js` (altcha widget, `solveChallenge`,
`PasswordBuffer`, `deriveBits` PBKDF2) va `entry.js` (challenge → verify → `{verified, redirect}`).
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import urlsplit

import httpx

from app.services.connectors.base import ConnectorError, RateLimited, SourceBlocked
from app.services.connectors.http import HttpFetcher, http_error_text, parse_retry_after

GATE_DIR = "/_pf_verify"
CHALLENGE_PATH = f"{GATE_DIR}/challenge"
VERIFY_PATH = f"{GATE_DIR}/verify"
COOKIE_NAME = "pf_entry"

# Counter odatda bir necha mingdan oshmaydi (kuzatilgan: 531..2438). Shift 4 yadroda ~6 ming urinish/s;
# 300 000 — mo'l zaxira, keyin tekshiruv baribir to'xtaydi (deadline) va SourceBlocked bo'ladi.
MAX_COUNTER = 300_000
SOLVE_TIMEOUT = 30.0
MAX_WORKERS = 4
_HASHES = {"PBKDF2/SHA-256": "sha256", "PBKDF2/SHA-384": "sha384", "PBKDF2/SHA-512": "sha512"}


# ---------------------------------------------------------------- aniqlash
def is_pf_verify_page(resp: httpx.Response) -> bool:
    """Javob `_pf_verify` darvozasi sahifasimi (HTML + ALTCHA widget)."""
    if "html" not in resp.headers.get("content-type", "").lower():
        return False
    body = resp.content[:20_000].lower()
    return b"/_pf_verify/" in body and b"altcha-widget" in body


# ---------------------------------------------------------------- proof-of-work
def solve_challenge(params: dict[str, Any], *, max_counter: int = MAX_COUNTER,
                    timeout: float = SOLVE_TIMEOUT, workers: int | None = None) -> dict[str, Any] | None:
    """Challenge `parameters` dan counter topadi → `{"counter", "derivedKey", "time"}` (widget formati).

    `counter` = 0, 1, 2, ... (big-endian uint32, nonce oxiriga qo'shiladi). Topilmasa (deadline yoki
    `max_counter`) — None.
    """
    algorithm = str(params.get("algorithm") or "")
    digest = _HASHES.get(algorithm)
    if digest is None:
        raise ConnectorError(f"_pf_verify: noma'lum algorithm ({algorithm[:32]!r})")
    try:
        cost = int(params["cost"])
        key_length = int(params.get("keyLength") or 32)
        nonce = bytes.fromhex(str(params["nonce"]))
        salt = bytes.fromhex(str(params["salt"]))
        prefix_hex = str(params["keyPrefix"]).lower()
        prefix = bytes.fromhex(prefix_hex)
    except (KeyError, TypeError, ValueError) as exc:
        raise ConnectorError("_pf_verify: challenge parametrlari noto'g'ri") from exc
    if not prefix or len(prefix) > key_length or not 1 <= cost <= 10_000_000:
        raise ConnectorError("_pf_verify: challenge parametrlari noto'g'ri")

    start = time.monotonic()
    stop = threading.Event()
    found: list[tuple[int, str]] = []

    def work(offset: int, step: int) -> None:
        counter = offset
        while counter < max_counter and not stop.is_set():
            if time.monotonic() - start > timeout:
                stop.set()
                return
            key = hashlib.pbkdf2_hmac(digest, nonce + counter.to_bytes(4, "big"), salt, cost, dklen=key_length)
            if key[: len(prefix)] == prefix:
                found.append((counter, key.hex()))
                stop.set()
                return
            counter += step

    count = max(1, min(workers or MAX_WORKERS, os.cpu_count() or 1))
    with ThreadPoolExecutor(max_workers=count) as pool:
        list(pool.map(lambda i: work(i, count), range(count)))
    if not found:
        return None
    counter, derived = found[0]
    return {"counter": counter, "derivedKey": derived, "time": round((time.monotonic() - start) * 1000, 2)}


# ---------------------------------------------------------------- darvozadan o'tish
def _check(resp: httpx.Response, step: str) -> None:
    code = resp.status_code
    if code == 429 or (code == 503 and resp.headers.get("retry-after")):
        raise RateLimited(f"_pf_verify/{step}: so'rovlar cheklandi (HTTP {code})", http_status=code,
                          retry_after=parse_retry_after(resp.headers.get("retry-after")))
    if code >= 400:
        raise ConnectorError(f"_pf_verify/{step}: {http_error_text(code)}", http_status=code)


def _has_cookie(tor: HttpFetcher) -> bool:
    return any(c.name == COOKIE_NAME for c in tor.client.cookies.jar)


async def pass_verify(tor: HttpFetcher, url: str) -> None:
    """Darvozadan o'tadi: challenge → yechim → verify; `pf_entry` cookie Tor mijozida qoladi.

    Xatolar: 429 → RateLimited; boshqa HTTP xato → ConnectorError; yechim topilmasa yoki sayt
    tekshiruvni rad etsa → SourceBlocked.
    """
    parts = urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    headers = {"Accept": "application/json, */*;q=0.5", "Origin": base, "Referer": f"{base}/"}

    resp = await tor.get(f"{base}{CHALLENGE_PATH}?next=%2F", headers=headers, raise_errors=False)
    _check(resp, "challenge")
    try:
        challenge = resp.json()
        params, signature = challenge["parameters"], challenge["signature"]
        if not isinstance(params, dict) or not isinstance(signature, str) or not signature:
            raise ValueError
    except (ValueError, KeyError, TypeError) as exc:
        raise SourceBlocked("_pf_verify: challenge javobi kutilgan shaklda emas",
                            http_status=resp.status_code) from exc

    solution = await asyncio.to_thread(solve_challenge, params)
    if solution is None:
        raise SourceBlocked("_pf_verify: proof-of-work yechilmadi (counter topilmadi)")

    payload = base64.b64encode(json.dumps(
        {"challenge": {"parameters": params, "signature": signature}, "solution": solution},
        separators=(",", ":"),
    ).encode()).decode()
    resp = await tor.post(f"{base}{VERIFY_PATH}", json={"payload": payload}, headers=headers, raise_errors=False)
    _check(resp, "verify")
    try:
        data = resp.json()
    except ValueError as exc:
        raise SourceBlocked("_pf_verify: verify javobi JSON emas", http_status=resp.status_code) from exc
    if not isinstance(data, dict) or data.get("verified") is not True:
        error = str(data.get("error") if isinstance(data, dict) else "")[:80]
        raise SourceBlocked(f"_pf_verify: tekshiruv rad etildi ({error or 'sabab yo`q'})",
                            http_status=resp.status_code)
    if not _has_cookie(tor):
        raise SourceBlocked("_pf_verify: verify o'tdi, lekin pf_entry cookie berilmadi",
                            http_status=resp.status_code)
