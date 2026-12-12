"""Telegram xabar matnidan hodisa sarlavhasi va "shovqin"ni ajratish (ikkala Telegram konnektori uchun umumiy).

Shovqin — hodisa emas, saqlanmaydi:
  * bot buyrug'i: `/s evisa.e-gov.kg`, `/start@bot` (OSINT guruhlarida qidiruv so'rovlari "Yuqori / sizib chiqish"
    hodisasi bo'lib tushardi);
  * guruh botining kutib olish xabari: "Hey there X, and welcome to Y! How are you?" (73 ta shunday hodisa bor edi).

Sarlavha — birinchi mazmunli qator, lekin:
  * bezak qatorlari (━━━, faqat emoji) o'tkaziladi;
  * kanal banneri — kanal nomini takrorlaydigan qisqa birinchi qator ("🕷 mu6tx Bugs Alerts") o'tkaziladi
    (1 841 ta hodisaning sarlavhasi bir xil banner edi);
  * CVE ogohlantirish formatida (`CVE ID: …` + `Description: …`) — `CVE-…: tavsif`.
"""

from __future__ import annotations

import re

_COMMAND = re.compile(r"^/[a-z][a-z0-9_]{0,31}(?:@\w+)?(?:\s|$)", re.IGNORECASE)
# Salomlashish so'zi bilan boshlanadi ("Hey there X, and welcome to …") — "Welcome to 2027: …" kabi yangilik emas
_GREETING_START = re.compile(
    r"^\W*(?:hey|hi|hello|привет|здравствуй\w*|salom|assalomu alaykum)\b", re.IGNORECASE,
)
_WELCOME = re.compile(r"welcome to|добро пожаловать|xush kelibsiz", re.IGNORECASE)
# Yoki to'g'ridan-to'g'ri guruhga taklif: "Welcome to the group", "Добро пожаловать в чат", "Guruhga xush kelibsiz"
_WELCOME_TO_GROUP = re.compile(
    r"welcome to (?:the |our )?(?:group|chat|community)\b"
    r"|добро пожаловать в (?:наш[уа]? )?(?:групп|чат|сообществ)"
    r"|(?:guruh|chat|kanal)\w*\s+xush kelibsiz",
    re.IGNORECASE,
)
_CVE = re.compile(r"\bCVE-\d{4}-\d{4,}\b", re.IGNORECASE)
_DESCRIPTION = re.compile(r"(?:description|описание|tavsif)\s*:\s*(\S.*)", re.IGNORECASE)
_HAS_WORD = re.compile(r"[^\W_]")
COMMAND_MAX = 200  # bundan uzun "/..." matn — buyruq emas, oddiy post bo'lishi mumkin
GREETING_MAX = 300
BANNER_SLACK = 15  # banner = kanal nomi + qisqa qo'shimcha (emoji, "mu6tx" kabi taxallus)


def is_noise(text: str) -> bool:
    """Bot buyrug'i yoki guruhga kirganlarni kutib olish xabari — hodisa emas."""
    t = (text or "").strip()
    if not t:
        return False
    if len(t) <= COMMAND_MAX and _COMMAND.match(t):
        return True
    if len(t) > GREETING_MAX or not _WELCOME.search(t):
        return False
    return bool(_GREETING_START.match(t)) or bool(_WELCOME_TO_GROUP.search(t))


def _norm(s: str) -> str:
    return re.sub(r"[\W_]+", " ", s.lower()).strip()


def _is_banner(line: str, chat_title: str | None) -> bool:
    name = _norm(chat_title or "")
    norm = _norm(line)
    return bool(name) and name in norm and len(norm) <= len(name) + BANNER_SLACK


def pick_title(lines: list[str], chat_title: str | None, limit: int = 140) -> str:
    """Xabar qatorlaridan sarlavha (`limit` belgigacha, kesilsa "...")."""
    text = "\n".join(lines)
    cve, desc = _CVE.search(text), _DESCRIPTION.search(text)
    if cve and desc:
        title = f"{cve.group(0).upper()}: {desc.group(1).strip()}"
    else:
        meaningful = [ln.strip() for ln in lines if _HAS_WORD.search(ln)]
        while len(meaningful) > 1 and _is_banner(meaningful[0], chat_title):
            meaningful.pop(0)
        title = meaningful[0] if meaningful else (lines[0].strip() if lines else "")
    return title[:limit] + ("..." if len(title) > limit else "")
