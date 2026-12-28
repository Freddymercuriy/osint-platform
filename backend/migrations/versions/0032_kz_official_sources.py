"""Qozog'iston: bloklangan sts.kz va KZ-CERT manbalari ishga tushirildi

Ikkalasi 2026-11-14 da "blocked" holatida, o'chiq qo'shilgan edi. 2026-12-28 tekshiruvi:
- sts.kz (Davlat texnika xizmati) platformaning oddiy so'roviga ochiq — captcha chiqmadi. Yangiliklar sahifasi server
  tomonda tayyorlanadi, eski selektorlar esa sanani topmasdi. `html_list`, 6 soatda bir so'rov; captcha qaytsa — manba
  yana "blocked" bo'ladi, chetlab o'tilmaydi.
- kz-cert.kz → cert.gov.kz endi 403 bermaydi, lekin sahifa faqat JavaScript bilan to'ladi, lentasi yo'q. Hujjatlanmagan
  ichki JSON ishlatilmaydi: rasmiy ogohlantirishlar Google News'dan (`site:cert.gov.kz`) olinadi. Google ba'zi
  yozuvlarga maqola sarlavhasi o'rniga sayt nomini qo'yadi — ular `skip_titles` bilan tashlanadi.
- "Google News: KZ-CERT / STS" so'rovida tashkilot nomi noto'g'ri edi ("Служба технической безопасности").

`stale_after_days` — kuzatilgan eng uzun tanaffusdan kattaroq (sts.kz — 56 kun, cert.gov.kz — 15 kun).
Birinchi yig'ish — baseline (eski yozuvlar ogohlantirish bermaydi). Admin o'zgartirgan yozuvga tegilmaydi.

Revision ID: 0032_kz_official_sources
Revises: 0031_slow_feed_thresholds
Create Date: 2026-12-28
"""
import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0032_kz_official_sources"
down_revision: str | None = "0031_slow_feed_thresholds"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STS = "Kazakhstan STS (sts.kz)"
KZ_CERT = "KZ-CERT (kz-cert.kz)"
MENTIONS = "Google News: KZ-CERT / STS"

# nomi → (eski, yangi); har biri: tur, config, interval, izoh
BLOCKED = {
    STS: (
        ("html_list",
         {"url": "https://sts.kz/ru/news", "item": "a[href*='/ru/news/']", "title": "self", "link": "self",
          "date": "time", "default_countries": ["KZ"]}, 21600,
         "Bir necha so'rovdan keyin 'Firewall Captcha' — chetlab o'tilmaydi. Google News orqali kuzatiladi."),
        ("html_list",
         {"url": "https://sts.kz/ru/news", "item": "article", "title": "h5", "link": "h5 a", "date": "time",
          "summary": "[class*='Description']", "default_countries": ["KZ"], "stale_after_days": 90}, 21600,
         "Yangiliklar sahifasi (server-rendered), 6 soatda bir so'rov. Captcha chiqsa — chetlab o'tilmaydi, manba "
         "'blocked' bo'ladi."),
    ),
    KZ_CERT: (
        ("rss", {"url": "https://kz-cert.kz/", "default_countries": ["KZ"]}, 21600,
         "HTTP 403. cert.gov.kz — JS ilova, ochiq lenta yo'q (hujjatlanmagan ichki JSON ishlatilmaydi). "
         "Google News orqali kuzatiladi."),
        ("google_news",
         {"query": "site:cert.gov.kz when:14d",
          "skip_titles": ["KZ-CERT Служба реагирования на компьютерные инциденты"],
          "default_countries": ["KZ"], "stale_after_days": 45}, 3600,
         "cert.gov.kz — JS ilova, ochiq lenta yo'q (hujjatlanmagan ichki JSON ishlatilmaydi): rasmiy ogohlantirishlar "
         "Google News (site:cert.gov.kz) orqali; saytning o'ziga so'rov yuborilmaydi."),
    ),
}
_QUERY = '("KZ-CERT" OR "cert.gov.kz" OR {} OR "КЦОКБ" OR "cert.gov.kg") when:14d'
OLD_QUERY = _QUERY.format('"Служба технической безопасности"')
NEW_QUERY = _QUERY.format('"Государственная техническая служба" OR "Государственной технической службы"')

SWAP_SQL = (
    "update sources set kind = :kto, config = cast(:cto as jsonb), interval_seconds = :ito, notes = :notes, "
    "enabled = :on, status = :status, next_run_at = case when :on then now() end, baseline_done = false, "
    "state = '{}'::jsonb, etag = null, last_modified = null, last_error = null, last_http_status = null, "
    "consecutive_failures = 0, down_since = null, retry_after_seconds = null, last_outcome = null, updated_at = now() "
    "where name = :name and kind = :kfrom and config = cast(:cfrom as jsonb) "
    # yoqishda — faqat hali "bloklangan" deb o'chiq turgan yozuv (admin o'zi yoqqan / o'chirgan bo'lsa tegilmaydi)
    "and (not :on or (not enabled and status = 'blocked'))"
)
QUERY_SQL = (
    "update sources set config = jsonb_set(config, '{query}', to_jsonb(cast(:new as text))), baseline_done = false, "
    "updated_at = now() where name = :name and kind = 'google_news' and config->>'query' = :old"
)


def swap_params(name: str, src: tuple, dst: tuple, enable: bool) -> dict:
    return {"name": name, "kfrom": src[0], "cfrom": json.dumps(src[1]), "kto": dst[0], "cto": json.dumps(dst[1]),
            "ito": dst[2], "notes": dst[3], "on": enable, "status": "never_run" if enable else "blocked"}


def upgrade() -> None:
    conn = op.get_bind()
    for name, (old, new) in BLOCKED.items():
        conn.execute(sa.text(SWAP_SQL), swap_params(name, old, new, True))
    conn.execute(sa.text(QUERY_SQL), {"name": MENTIONS, "old": OLD_QUERY, "new": NEW_QUERY})


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text(QUERY_SQL), {"name": MENTIONS, "old": NEW_QUERY, "new": OLD_QUERY})
    for name, (old, new) in BLOCKED.items():
        conn.execute(sa.text(SWAP_SQL), swap_params(name, new, old, False))
