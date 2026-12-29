"""`_pf_verify` ALTCHA proof-of-work darvozasi: aniqlash, PBKDF2 solver va verify oqimi (tarmoqsiz)."""

from __future__ import annotations

import base64
import hashlib
import json

import httpx
import pytest

from app.services.connectors.base import ConnectorError, RateLimited, SourceBlocked
from app.services.connectors.http import HttpFetcher
from app.services.connectors.pf_verify import is_pf_verify_page, pass_verify, solve_challenge
from tests.helpers import GATE_HTML, pf_challenge

HOST = "a" * 50 + "bcdefg" + ".onion"  # v3 shaklidagi (o'ylab topilgan) manzil
BASE = f"http://{HOST}"
HTML = {"content-type": "text/html; charset=UTF-8"}


def _tor(handler) -> HttpFetcher:
    return HttpFetcher.create_tor("socks5h://tor:9050", transport=httpx.MockTransport(handler))


# ---------------------------------------------------------------- aniqlash
def test_is_pf_verify_page():
    gate = httpx.Response(200, content=GATE_HTML, headers=HTML)
    assert is_pf_verify_page(gate)
    plain = httpx.Response(200, content=b"<html><body><h1>Forum</h1></body></html>", headers=HTML)
    assert not is_pf_verify_page(plain)
    script = httpx.Response(200, content=b"/_pf_verify/ altcha-widget", headers={"content-type": "application/javascript"})
    assert not is_pf_verify_page(script)  # HTML emas — darvoza sahifasi emas


# ---------------------------------------------------------------- solver
def test_solve_challenge_finds_counter():
    ch = pf_challenge(7)
    sol = solve_challenge(ch["parameters"], max_counter=200, timeout=10)
    assert sol is not None and sol["counter"] == 7
    expected = hashlib.pbkdf2_hmac("sha256", bytes.fromhex(ch["parameters"]["nonce"]) + (7).to_bytes(4, "big"),
                                   bytes.fromhex(ch["parameters"]["salt"]), ch["parameters"]["cost"], dklen=32)
    assert sol["derivedKey"] == expected.hex()
    assert sol["derivedKey"].startswith(ch["parameters"]["keyPrefix"])
    assert sol["time"] >= 0


def test_solve_challenge_gives_up():
    ch = pf_challenge(9)
    assert solve_challenge(ch["parameters"], max_counter=5, timeout=10) is None  # counter 9 maydondan tashqarida


def test_solve_challenge_rejects_unknown_algorithm():
    ch = pf_challenge(1)
    ch["parameters"]["algorithm"] = "SCRYPT/X"
    with pytest.raises(ConnectorError):
        solve_challenge(ch["parameters"])


# ---------------------------------------------------------------- verify oqimi
async def test_pass_verify_posts_solution_and_keeps_cookie():
    ch = pf_challenge(5)
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        path = req.url.path
        if path == "/_pf_verify/challenge":
            return httpx.Response(200, json=ch)
        if path == "/_pf_verify/verify":
            body = json.loads(req.content)
            data = json.loads(base64.b64decode(body["payload"]))
            assert data["challenge"] == {"parameters": ch["parameters"], "signature": ch["signature"]}
            assert data["solution"]["counter"] == 5
            assert data["solution"]["derivedKey"].startswith(ch["parameters"]["keyPrefix"])
            return httpx.Response(200, json={"verified": True, "redirect": "/"},
                                  headers={"set-cookie": "pf_entry=test-cookie; Max-Age=28800; Path=/"})
        return httpx.Response(404)

    tor = _tor(handler)
    await pass_verify(tor, f"{BASE}/Thread-Example")
    assert [r.url.path for r in seen] == ["/_pf_verify/challenge", "/_pf_verify/verify"]
    assert seen[0].url.params.get("next") == "/"
    assert seen[1].headers.get("origin") == BASE
    assert any(c.name == "pf_entry" and c.value == "test-cookie" for c in tor.client.cookies.jar)


async def test_pass_verify_rejected_solution_is_blocked():
    ch = pf_challenge(5)

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/_pf_verify/challenge":
            return httpx.Response(200, json=ch)
        return httpx.Response(200, json={"verified": False, "error": "Invalid solution."})

    with pytest.raises(SourceBlocked, match="rad etildi"):
        await pass_verify(_tor(handler), BASE)


async def test_pass_verify_without_cookie_is_blocked():
    ch = pf_challenge(2)

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/_pf_verify/challenge":
            return httpx.Response(200, json=ch)
        return httpx.Response(200, json={"verified": True, "redirect": "/"})  # Set-Cookie yo'q

    with pytest.raises(SourceBlocked, match="pf_entry"):
        await pass_verify(_tor(handler), BASE)


async def test_pass_verify_rate_limited():
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"retry-after": "120"})

    with pytest.raises(RateLimited):
        await pass_verify(_tor(handler), BASE)


async def test_pass_verify_server_error():
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(500)

    with pytest.raises(ConnectorError):
        await pass_verify(_tor(handler), BASE)
