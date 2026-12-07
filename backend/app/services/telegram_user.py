"""Foydalanuvchining o'z Telegram akkaunti orqali (MTProto, Telethon) o'qish.

Login bir marta `scripts/tg_login.py` bilan interaktiv qilinadi — session fayli
`settings.tg_session_path` ga saqlanadi. Bu fayl akkauntga TO'LIQ kirish beradi:
hech qachon git'ga qo'shilmaydi va hech kimga berilmaydi.

Maxfiylik: guruhlardagi xabar yuboruvchilarning ismi/telefoni saqlanmaydi va
ko'rsatilmaydi — faqat xabar matni (filtrdan o'tganlari) va havola.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from telethon import TelegramClient
from telethon.tl.types import Channel, Chat

from app.core.config import settings

log = logging.getLogger("osint.telegram")

_client: TelegramClient | None = None
_lock = asyncio.Lock()


class TelegramNotConfigured(RuntimeError):
    pass


def is_configured() -> bool:
    return bool(settings.tg_api_id and settings.tg_api_hash)


def session_exists() -> bool:
    return Path(settings.tg_session_path + ".session").exists()


async def get_client() -> TelegramClient:
    """Ulangan va avtorizatsiyadan o'tgan klientni qaytaradi (yagona nusxa)."""
    global _client
    if not is_configured():
        raise TelegramNotConfigured("TG_API_ID / TG_API_HASH .env da sozlanmagan")
    async with _lock:
        if _client is None:
            Path(settings.tg_session_path).parent.mkdir(parents=True, exist_ok=True)
            _client = TelegramClient(
                settings.tg_session_path, settings.tg_api_id, settings.tg_api_hash
            )
        if not _client.is_connected():
            await _client.connect()
        if not await _authorized(_client):
            # Telethon natijani keshlaydi: bitta vaqtinchalik RPC xatosi ham jarayon umri davomida "login
            # qilinmagan" bo'lib qolardi. Mijozni tashlab yuboramiz — keyingi urinish sessiyani qayta tekshiradi.
            try:
                await _client.disconnect()
            finally:
                _client = None
            raise TelegramNotConfigured(
                "Telegram akkaunti login qilinmagan yoki sessiya bekor qilingan — "
                "scripts/tg_login.py ni ishga tushiring"
            )
        return _client


async def _authorized(client: TelegramClient) -> bool:
    """Sessiya haqiqiymi (is_user_authorized o'rniga — RPC xato turini logga yozish uchun)."""
    from telethon import errors, functions

    try:
        await client(functions.updates.GetStateRequest())
        return True
    except errors.RPCError as exc:
        log.warning("Telegram sessiyasi tekshiruvi: %s", type(exc).__name__)
        return False


@dataclass
class ChatInfo:
    id: int
    title: str
    username: str | None
    kind: str  # "channel" | "group"
    archived: bool = False  # Telegram "Arxiv" papkasida (folder 1)


@dataclass
class TgMessage:
    chat: ChatInfo
    msg_id: int
    text: str
    date: datetime | None
    has_photo: bool = False
    vision_image: bytes | None = None  # vision foydali deb topgan rasm — hodisaga biriktiriladi
    photo_bytes: bytes | None = None  # faqat tg_vision_enabled va rasm-asosiy post; log'ga tushmaydi

    @property
    def url(self) -> str:
        if self.chat.username:
            return f"https://t.me/{self.chat.username}/{self.msg_id}"
        # Yopiq chat — havola faqat a'zolar uchun ishlaydi
        internal = str(abs(self.chat.id))
        if internal.startswith("100"):
            internal = internal[3:]
        return f"https://t.me/c/{internal}/{self.msg_id}"


def _entity_kind(ent) -> str | None:
    """"channel" | "group"; shaxsiy suhbatlar (user/bot) — None (o'qilmaydi)."""
    if isinstance(ent, Channel):
        return "group" if ent.megagroup else "channel"
    if isinstance(ent, Chat):
        return "group"
    return None


def _chat_info(dialog, archived: bool = False) -> ChatInfo | None:
    ent = dialog.entity
    kind = _entity_kind(ent)
    if kind is None:
        return None
    return ChatInfo(
        id=dialog.id,
        title=dialog.name or "?",
        username=getattr(ent, "username", None),
        kind=kind,
        archived=archived,
    )


ARCHIVE_FOLDER = 1  # Telegram arxivni har doim folder 1 ga qo'yadi; 0 — asosiy ro'yxat


async def iter_chat_dialogs(client, *, main: bool = True, archive: bool = True, full: bool = False):
    """(dialog, ChatInfo) — kanal va guruhlar: asosiy ro'yxat (`TG_DIALOG_LIMIT`) va Arxiv papkasi
    (`TG_ARCHIVE_LIMIT`), takrorsiz. Shaxsiy suhbatlar va botlar o'tkazib yuboriladi.
    `full` — chegarasiz (admin chat tanlash ro'yxati uchun; ~100 dialog / so'rov)."""
    seen: set[int] = set()
    main_limit, archive_limit = (None, None) if full else (settings.tg_dialog_limit, settings.tg_archive_limit)
    folders = ([(0, main_limit)] if main else []) + ([(ARCHIVE_FOLDER, archive_limit)] if archive else [])
    for folder, limit in folders:
        async for d in client.iter_dialogs(limit=limit, folder=folder):
            info = _chat_info(d, archived=folder == ARCHIVE_FOLDER)
            if info is None or info.id in seen:
                continue
            seen.add(info.id)
            yield d, info


_all_chats: list[ChatInfo] = []
_all_chats_at: float = 0.0
_ALL_CHATS_TTL = 300  # forma qayta ochilganda Telegram'ga yana bir necha GetDialogs yuborilmasin


async def list_chats(*, full: bool = False, refresh: bool = False) -> list[ChatInfo]:
    """Kanal va guruhlar. `full` — butun ro'yxat (yig'uvchi chegarasi `TG_DIALOG_LIMIT` emas), 5 daqiqa keshlanadi."""
    global _all_chats, _all_chats_at
    import time

    client = await get_client()
    if not full:
        return [info async for _, info in iter_chat_dialogs(client)]
    if refresh or not _all_chats or time.monotonic() - _all_chats_at >= _ALL_CHATS_TTL:
        _all_chats = [info async for _, info in iter_chat_dialogs(client, full=True)]
        _all_chats_at = time.monotonic()
    return _all_chats


async def list_archived_chats() -> list[ChatInfo]:
    """Faqat Arxiv papkasidagi kanal/guruhlar."""
    client = await get_client()
    return [info async for _, info in iter_chat_dialogs(client, main=False)]


def chat_matches(info: ChatInfo, keys: list[str]) -> bool:
    """Chat username yoki ID bo'yicha ro'yxatda bormi."""
    return (info.username or "").lower() in {k.lower() for k in keys} or str(info.id) in keys


def _selected(info: ChatInfo, wanted: list[str]) -> bool:
    return True if not wanted else chat_matches(info, wanted)


VISION_MAX_PHOTOS = 15  # bitta yurishda ko'pi bilan shuncha rasm yuklanadi
VISION_MAX_BYTES = 6 * 1024 * 1024
VISION_CAPTION_MAX = 20  # shundan qisqa izohli rasm — "rasm-asosiy" post


async def _to_message(client, info: ChatInfo, m, budget: list[int]) -> TgMessage | None:
    """Xabarni TgMessage qiladi; vision yoqilgan bo'lsa rasm-asosiy postning rasmini yuklaydi (`budget[0]` — qolgan
    yuklashlar soni). Yuklash xatosi yurishni buzmaydi."""
    text = m.message or ""
    if not (settings.tg_vision_enabled and getattr(m, "photo", None) and len(text.strip()) < VISION_CAPTION_MAX):
        return TgMessage(info, m.id, text, m.date) if text else None
    data: bytes | None = None
    size = getattr(getattr(m, "file", None), "size", None)
    if budget[0] > 0 and not (size and size > VISION_MAX_BYTES):
        budget[0] -= 1
        try:
            data = await client.download_media(m, file=bytes)
        except Exception:  # noqa: BLE001 — rasm yuklanmasa, post avvalgidek (rasmsiz) qaraladi
            data = None
        if data and len(data) > VISION_MAX_BYTES:
            data = None
    if not text and not data:
        return None
    return TgMessage(info, m.id, text, m.date, has_photo=True, photo_bytes=data or None)


async def fetch_messages() -> list[TgMessage]:
    """Tanlangan kanal/guruhlardan so'nggi xabarlarni o'qiydi."""
    client = await get_client()
    wanted = settings.tg_chats_list
    out: list[TgMessage] = []
    budget = [VISION_MAX_PHOTOS]
    async for d, info in iter_chat_dialogs(client, archive=settings.tg_monitor_archived or bool(wanted)):
        if not _selected(info, wanted):
            continue
        try:
            async for m in client.iter_messages(d.entity, limit=settings.tg_messages_per_chat):
                if (tm := await _to_message(client, info, m, budget)) is not None:
                    out.append(tm)
        except Exception:
            continue  # ruxsat yo'q / flood-wait — shu chatni o'tkazib yuboramiz
    return out


# chat kaliti → (entity, ChatInfo). Dialoglar ro'yxati bir soatda bir marta olinadi (har chat uchun GetDialogs
# chaqirilmasin — Telegram limitlari).
_dialog_cache: dict[str, tuple[object, ChatInfo]] = {}
_dialog_cache_at: float = 0.0
_DIALOG_TTL = 3600


async def _dialog_map(force: bool = False) -> dict[str, tuple[object, ChatInfo]]:
    global _dialog_cache, _dialog_cache_at
    import time

    if not force and _dialog_cache and time.monotonic() - _dialog_cache_at < _DIALOG_TTL:
        return _dialog_cache
    client = await get_client()
    out: dict[str, tuple[object, ChatInfo]] = {}
    async for d, info in iter_chat_dialogs(client):  # arxivdagi chatlar ham (manbasi bo'lsa — o'qiladi)
        out[str(info.id)] = (d.entity, info)
        if info.username:
            out[info.username.lower()] = (d.entity, info)
    _dialog_cache, _dialog_cache_at = out, time.monotonic()
    return out


async def _resolve_joined_chat(key: str) -> tuple[object, ChatInfo] | None:
    """Dialoglar ro'yxatining birinchi `TG_DIALOG_LIMIT` tasida yo'q chat. Telegram ro'yxatni oxirgi xabar sanasi
    bo'yicha tartiblaydi — kam yoziladigan kanal (yangi qo'shilgan bo'lsa ham) pastda qoladi. Username / ID bo'yicha
    to'g'ridan-to'g'ri aniqlanadi (avval sessiya keshidan); akkaunt a'zo bo'lmasa yoki bu shaxsiy suhbat / bot
    bo'lsa — None."""
    from telethon import errors, utils

    client = await get_client()
    try:
        peer = await client.get_input_entity(int(key) if key.lstrip("-").isdigit() else key)
        ent = await client.get_entity(peer)
    except (ValueError, errors.UsernameInvalidError, errors.UsernameNotOccupiedError, errors.ChannelPrivateError):
        return None
    kind = _entity_kind(ent)
    if kind is None or getattr(ent, "left", False) or getattr(ent, "deactivated", False):
        return None
    return ent, ChatInfo(id=utils.get_peer_id(ent), title=utils.get_display_name(ent) or "?",
                         username=getattr(ent, "username", None), kind=kind)


async def fetch_chat_messages(chat: str, limit: int, min_id: int = 0) -> list[TgMessage]:
    """Bitta kanal/guruhdan so'nggi xabarlar (`min_id` dan keyingilari). `chat` — username yoki ID (-100...).

    Faqat akkaunt a'zo bo'lgan chatlar (dialoglar ichidan) o'qiladi — begona chatga qo'shilish yo'q.
    """
    key = chat.strip().lstrip("@").lower()
    found = (await _dialog_map()).get(key)
    if found is None:
        found = (await _dialog_map(force=True)).get(key)
    if found is None and (found := await _resolve_joined_chat(key)) is not None:
        _dialog_cache[key] = _dialog_cache[str(found[1].id)] = found  # keyingi yig'ishlar keshdan (TTL gacha)
    if found is None:
        raise ValueError(f"Chat topilmadi yoki akkaunt a'zo emas: {chat}")
    entity, info = found
    client = await get_client()
    out: list[TgMessage] = []
    budget = [VISION_MAX_PHOTOS]
    async for m in client.iter_messages(entity, limit=limit, min_id=min_id):
        if (tm := await _to_message(client, info, m, budget)) is not None:
            out.append(tm)
    return out
