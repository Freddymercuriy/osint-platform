"""Vision: describe_image (MockTransport, tarmoqsiz) va vision matnli xabarning item bo'lishi."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace

import httpx
import pytest

from app.core.config import settings
from app.services import vision
from app.services.connectors.telegram_user import _apply_vision, messages_to_items
from app.services.telegram_user import ChatInfo, TgMessage


@pytest.fixture(autouse=True)
def _cfg(monkeypatch):
    monkeypatch.setattr(settings, "llm_filter_provider", "ollama")
    monkeypatch.setattr(settings, "llm_filter_base_url", "http://ollama.test")


def _t(text: str, seen: list | None = None):
    def h(req: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(json.loads(req.content))
        return httpx.Response(200, json={"message": {"content": text}})
    return httpx.MockTransport(h)


async def test_text_returned():
    seen: list = []
    out = await vision.describe_image(b"img", transport=_t("Uzcard bazasi sizdi\n1 mln yozuv", seen))
    assert out == "Uzcard bazasi sizdi\n1 mln yozuv"
    assert seen[0]["think"] is False and seen[0]["messages"][0]["images"]


@pytest.mark.parametrize("raw", ["NONE", " none. ", ""])
async def test_none(raw):
    assert await vision.describe_image(b"img", transport=_t(raw)) is None


async def test_other_provider_no_call(monkeypatch):
    monkeypatch.setattr(settings, "llm_filter_provider", "anthropic")
    seen: list = []
    assert await vision.describe_image(b"img", transport=_t("x", seen)) is None
    assert not seen


async def test_http_error_fail_open():
    t = httpx.MockTransport(lambda r: httpx.Response(500))
    assert await vision.describe_image(b"img", transport=t) is None


async def test_vision_text_becomes_item(monkeypatch):
    monkeypatch.setattr(settings, "tg_vision_enabled", True)
    monkeypatch.setattr(settings, "tg_vision_attach_image", True)

    async def fake(data, *, source_lang=""):
        return "Humo bazasi sizdi\nTafsilot" if data == b"yes" else None
    monkeypatch.setattr(vision, "describe_image", fake)
    chat = ChatInfo(1, "Chat", "chat", "channel")
    now = datetime.now(UTC)
    msgs = [TgMessage(chat, 1, "", now, has_photo=True, photo_bytes=b"yes"),
            TgMessage(chat, 2, "", now, has_photo=True, photo_bytes=b"no")]
    out = await _apply_vision(msgs, "uz")
    assert [m.msg_id for m in out] == [1]
    items = messages_to_items(out, [], [], global_scope=True)
    assert len(items) == 1 and items[0].title == "Humo bazasi sizdi" and items[0].image == b"yes"
