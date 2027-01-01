"""LLM-filtr: javob parsi, fail-open holatlar. Tarmoqsiz (httpx.MockTransport)."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest

from app.core.config import settings
from app.services.publisher import llm_filter
from app.services.publisher.render import EventView


@pytest.fixture(autouse=True)
def _cfg(monkeypatch):
    monkeypatch.setattr(settings, "llm_filter_enabled", True)
    monkeypatch.setattr(settings, "anthropic_api_key", "sk-ant-test-secret")
    monkeypatch.setattr(settings, "llm_filter_min_score", 50)


def _view() -> EventView:
    return EventView(id=1, title="T", summary="S", url=None, when=datetime.now(UTC), band="high", countries=[],
                     scope="global", category_slug="leak", category_name="Leak", sector=None, source="x",
                     reliability="media", also_sources=["y"])


def _transport(text: str, status: int = 200, seen: list | None = None):
    def h(req: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(req)
        return httpx.Response(status, json={"content": [{"type": "text", "text": text}]})
    return httpx.MockTransport(h)


async def test_drop():
    seen: list = []
    t = _transport('Here: {"decision":"drop","score":10,"reason":"ad"}', seen=seen)
    r = await llm_filter.judge(_view(), "txt", channel_lang="uz", transport=t)
    assert r == {"decision": "drop", "score": 10, "reason": "ad"}
    assert seen[0].headers["x-api-key"] == "sk-ant-test-secret"
    assert json.loads(seen[0].content)["model"] == settings.llm_filter_model


async def test_garbage_returns_none():
    assert await llm_filter.judge(_view(), "t", channel_lang="uz", transport=_transport("nope")) is None
    assert await llm_filter.judge(_view(), "t", channel_lang="uz", transport=_transport("{bad json}")) is None
    assert await llm_filter.judge(_view(), "t", channel_lang="uz", transport=_transport("x", status=500)) is None


def _openai_transport(content: str, status: int = 200, seen: list | None = None):
    def h(req: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(req)
        return httpx.Response(status, json={"choices": [{"message": {"content": content}}]})
    return httpx.MockTransport(h)


async def test_openai_provider_strips_think(monkeypatch):
    """openai provayder (Ollama/DeepSeek): choices[].message.content, <think> tozalanadi."""
    monkeypatch.setattr(settings, "llm_filter_provider", "openai")
    monkeypatch.setattr(settings, "llm_filter_base_url", "http://host.docker.internal:11434/v1")
    seen: list = []
    t = _openai_transport('<think>reasoning...</think>{"decision":"keep","score":80,"reason":"leak"}', seen=seen)
    r = await llm_filter.judge(_view(), "txt", channel_lang="uz", transport=t)
    assert r == {"decision": "keep", "score": 80, "reason": "leak"}
    assert seen[0].url.path.endswith("/chat/completions")


async def test_ollama_provider(monkeypatch):
    """ollama provayder: native /api/chat, message.content."""
    monkeypatch.setattr(settings, "llm_filter_provider", "ollama")
    monkeypatch.setattr(settings, "llm_filter_base_url", "http://host.docker.internal:11434")
    seen: list = []

    def h(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json={"message": {"content": '{"decision":"keep","score":90,"reason":"leak"}'}})

    r = await llm_filter.judge(_view(), "txt", channel_lang="uz", transport=httpx.MockTransport(h))
    assert r == {"decision": "keep", "score": 90, "reason": "leak"}
    assert seen[0].url.path.endswith("/api/chat")
    assert json.loads(seen[0].content)["think"] is False


async def test_openai_no_base_url_makes_no_call(monkeypatch):
    def boom(req):
        raise AssertionError("base_url yo'q — chaqirilmasligi kerak")
    monkeypatch.setattr(settings, "llm_filter_provider", "openai")
    monkeypatch.setattr(settings, "llm_filter_base_url", None)
    assert await llm_filter.judge(_view(), "t", channel_lang="uz", transport=httpx.MockTransport(boom)) is None


async def test_disabled_or_no_key_makes_no_call(monkeypatch):
    def boom(req):
        raise AssertionError("tarmoq chaqirilmasligi kerak")
    t = httpx.MockTransport(boom)
    monkeypatch.setattr(settings, "llm_filter_enabled", False)
    assert await llm_filter.judge(_view(), "t", channel_lang="uz", transport=t) is None
    monkeypatch.setattr(settings, "llm_filter_enabled", True)
    monkeypatch.setattr(settings, "anthropic_api_key", None)
    assert await llm_filter.judge(_view(), "t", channel_lang="uz", transport=t) is None


def test_prompt_says_untranslated_post_without_summary_is_normal():
    # Tarjimasi kechikkan post (asl tilda, xulosasiz) — LLM uni "placeholder, mazmuni yo'q" deb tashlab yuborardi
    # ("Хакеры атаковали банковскую систему…" va yana ~20 ta haqiqiy yangilik, 2026-12)
    v = _view()
    v.translated, v.summary = False, ""
    p = llm_filter._build_prompt(v, "txt", "uz")
    assert "Translated: no" in p and "judge by the title" in p
    assert "Translated: yes" in llm_filter._build_prompt(_view(), "txt", "uz")


def test_system_prompt_is_lenient():
    s = llm_filter.SYSTEM.lower()
    assert "when in doubt whether the subject is cyber-related, keep" in s
    assert "a title alone is enough" in s
    assert "added automatically" in s  # sarlavha/kategoriya/heshteg postni mavzuga aylantirmaydi
    assert "lower the score" not in s or "never lower the score" in s  # takrorlar stories.py da — ball tushmaydi
