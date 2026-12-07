"""Vision: rasm-asosiy Telegram postlarni lokal Ollama (native `/api/chat`, `images`) bilan matnga aylantirish.

Faqat `llm_filter_provider == "ollama"`. Fail-open: o'chiq / sozlanmagan / xato / foydasiz rasm — `None`.
Rasm baytlari va base64 log'ga tushmaydi.
"""

from __future__ import annotations

import base64
import logging

import httpx

from app.core.config import settings

log = logging.getLogger(__name__)

TIMEOUT = 90.0
MAX_OUT = 1500

PROMPT = (
    "This image comes from a cybersecurity / OSINT Telegram source. If it contains useful OSINT information "
    "(a data leak sample, breach announcement, credentials or database screenshot, facts, infographic, "
    "threat report), transcribe and summarize it as short, precise plain TEXT: first line a one-line headline, "
    "then the key facts (names of organizations, counts, dates, what leaked). Write in the language seen in the "
    "image (Uzbek if Uzbek). Do not reproduce passwords, full card numbers or personal data. "
    "If the image is merely decorative, a meme, advertising, or meaningless with no OSINT value, "
    "reply with exactly: NONE"
)


async def describe_image(image_bytes: bytes, *, source_lang: str = "",
                         transport: httpx.AsyncBaseTransport | None = None) -> str | None:
    if (settings.llm_filter_provider or "").lower() != "ollama":
        return None
    base = (settings.llm_filter_base_url or "").rstrip("/")
    if not base or not image_bytes:
        return None
    prompt = PROMPT + (f" Source language hint: {source_lang}." if source_lang else "")
    payload = {
        "model": settings.llm_filter_model, "stream": False, "think": False,
        "options": {"temperature": 0, "num_predict": 400},
        "messages": [{"role": "user", "content": prompt, "images": [base64.b64encode(image_bytes).decode()]}],
    }
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=TIMEOUT, transport=transport) as client:
            resp = await client.post(f"{base}/api/chat", json=payload)
        resp.raise_for_status()
        text = ((resp.json().get("message") or {}).get("content") or "").strip()
    except Exception as e:  # noqa: BLE001 — fail-open
        log.warning("vision: xato (%s)", type(e).__name__)
        return None
    if not text or text.strip(" .\n*`\"'").upper() == "NONE":
        return None
    return text[:MAX_OUT]
