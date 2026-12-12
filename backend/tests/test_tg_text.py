"""Telegram matnidan sarlavha va shovqin (bot buyrug'i, kutib olish xabari) — ikkala TG konnektori uchun."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.services.connectors.telegram_public import parse_channel
from app.services.connectors.telegram_user import messages_to_items
from app.services.connectors.tg_text import is_noise, pick_title
from app.services.telegram_user import ChatInfo, TgMessage

BUG_ALERT = (
    "🕷 mu6tx Bugs Alerts\n━━━━━━━━━━━━━━━━━━━━━\n🚨 New Vulnerability!\n🆔 CVE ID: CVE-2026-9020\n"
    "📊 Severity: 🟠 HIGH\n📈 CVSS Score: 8.8\n📝 Description: The Simple User Registration plugin for WordPress is "
    "vulnerable to Privilege Escalation in all versions up to, and including, 6.1"
)


@pytest.mark.parametrize("text", [
    "/s evisa.e-gov.kg",
    "/s https://evisa.e-gov.kg",
    "/start@SearchBot",
    "Hey there S.\u200bOliver, and welcome to Hacking Maniacs PRO! How are you?",
    "Hey there Tsukiyomi, and welcome to Breachforums Databases v2! How are you?",
    "Привет, Иван! Добро пожаловать в чат.",
    "Salom, Aziz! Guruhga xush kelibsiz.",
    "Welcome to the group, John!",
    "Добро пожаловать в нашу группу!",
])
def test_noise_is_detected(text):
    assert is_noise(text)


@pytest.mark.parametrize("text", [
    "Welcome to 2027: ransomware groups hit 3 banks in Kazakhstan, data of 1M customers leaked",  # salomlashuv emas
    "Добро пожаловать в 2027: хакерская группа атаковала банк",
    "Hacker forum leaks database of uz.example — 2M rows, see /s/details for samples" + " x" * 120,  # buyruq emas
    "/" + "a" * 300,  # uzun matn — buyruq emas
    "",
])
def test_regular_posts_are_not_noise(text):
    assert not is_noise(text)


def test_cve_alert_title_uses_id_and_description():
    title = pick_title(BUG_ALERT.split("\n"), "Bugs Alerts", limit=140)
    assert title.startswith("CVE-2026-9020: The Simple User Registration plugin for WordPress")
    assert len(title) <= 143 and title.endswith("...")


def test_channel_banner_and_decoration_lines_are_skipped():
    lines = ["🔥 Kiber Xabarlar 🔥", "━━━━━━", "Bankka DDoS hujumi: ilova 3 soat ishlamadi", "Batafsil ..."]
    assert pick_title(lines, "Kiber Xabarlar") == "Bankka DDoS hujumi: ilova 3 soat ishlamadi"


def test_headline_mentioning_the_channel_is_kept():
    # Kanal nomi sarlavha ichida, lekin bu banner emas (uzun) — tashlanmaydi
    lines = ["Kun.uz: Toshkentdagi provayder ma'lumotlar bazasi sizib chiqqani tasdiqlandi", "Tafsilotlar ..."]
    assert pick_title(lines, "Kun.uz").startswith("Kun.uz: Toshkentdagi provayder")
    assert pick_title(["Bugs Alerts"], "Bugs Alerts") == "Bugs Alerts"  # yagona qator — baribir sarlavha


def _msg(text: str, msg_id: int, title: str = "Bugs Alerts", kind: str = "channel") -> TgMessage:
    return TgMessage(chat=ChatInfo(id=-100123, title=title, username="BugAlerts", kind=kind), msg_id=msg_id,
                     text=text, date=datetime(2026, 12, 12, 13, tzinfo=UTC))


def test_telegram_user_items_skip_noise_and_get_real_titles():
    msgs = [
        _msg(BUG_ALERT, 1),
        _msg("/s evisa.e-gov.kg", 2, title="Hexvior OSINT", kind="group"),
        _msg("Hey there Sura, and welcome to Breachforums Databases v2! How are you?", 3,
             title="Breachforums Databases v2", kind="group"),
    ]
    items = messages_to_items(msgs, [], [], global_scope=True)
    assert [i.title[:14] for i in items] == ["CVE-2026-9020:"]


def test_telegram_public_parse_skips_commands_and_banner():
    html = """
    <div class="tgme_widget_message" data-post="kiber/10"><div class="tgme_widget_message_text">/s evisa.e-gov.kg</div>
      <a class="tgme_widget_message_date"><time datetime="2026-12-12T10:00:00+00:00"></time></a></div>
    <div class="tgme_widget_message" data-post="kiber/11"><div class="tgme_widget_message_text">🔥 Kiber Xabarlar<br/>
      Bankka DDoS hujumi: ilova 3 soat ishlamadi<br/>Tafsilotlar keyinroq.</div>
      <a class="tgme_widget_message_date"><time datetime="2026-12-12T11:00:00+00:00"></time></a></div>
    """
    items = parse_channel(html, "Kiber Xabarlar")
    assert [(i.url, i.title) for i in items] == [
        ("https://t.me/kiber/11", "Bankka DDoS hujumi: ilova 3 soat ishlamadi"),
    ]
