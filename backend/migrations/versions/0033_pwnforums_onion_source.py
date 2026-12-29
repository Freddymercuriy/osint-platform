"""PwnForums (.onion) manbasi — `_pf_verify` ALTCHA darvozasi yechiladi, bosh sahifadagi `Latest Posts`

PwnForums (MyBB) mehmonga sahifa o'rniga `_pf_verify` ALTCHA v2 proof-of-work darvozasini ko'rsatadi, RSS
(`misc.php?action=syndication`) esa mehmon uchun 403. Platforma darvozani o'zi yechadi (`pf_verify.pass_verify` —
login emas, hisob yo'q) va mehmonga ochiq yagona ro'yxatni oladi: bosh sahifadagi `Latest Posts` +
bo'limlarning oxirgi mavzulari (`engine="mybb_index"`, `feed_url` = bosh sahifa). Metadata: sarlavha, havola,
vaqt, bo'lim, muallif taxallusi; post matni / mavzu sahifalari (mehmonga 403) olinmaydi. Doxes bo'limi olinmaydi.

Revision ID: 0033_pwnforums_onion_source
Revises: 0032_kz_official_sources
Create Date: 2026-12-28
"""
import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0033_pwnforums_onion_source"
down_revision: str | None = "0032_kz_official_sources"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NAME = "PwnForums (Tor)"
BASE = "http://pwnfrm7rbf6kyerigxi677lcz5ifmoagdbqqknwdu2by27wfdst5qmqd.onion/"
CONFIG = {
    "site": "PwnForums",
    "feeds": [{"url": BASE, "category": None, "every_minutes": 0}],
    "repost_memory": 500,
    "max_requests_per_day": 80,
}
NOTES = ("Tor orqali (TOR_PROXY_URL, docker-compose `tor` xizmati). `_pf_verify` ALTCHA proof-of-work darvozasi "
         "avtomatik yechiladi (login emas). Faqat mavzu sarlavhalari — post matni, fayllar, mavzu sahifalari "
         "olinmaydi; RSS mehmonga yopiq — bosh sahifadagi `Latest Posts` (mybb_index). Doxes bo'limi yo'q.")


def upgrade() -> None:
    op.get_bind().execute(sa.text(
        "insert into sources (name, kind, config, lang, scope, region_filter, cyber_filter, translate, "
        "interval_seconds, jitter_pct, backfill_days, enabled, status, reliability, notes) values (:name, "
        "'onion_feed', cast(:config as jsonb), 'en', 'global', false, false, true, 3600, 20, 3, true, 'never_run', "
        "'underground', :notes) on conflict (name) do nothing"
    ), {"name": NAME, "config": json.dumps(CONFIG), "notes": NOTES})


def downgrade() -> None:
    # Hodisalar qoladi (events.source_id → NULL), manba yozuvi va uning tarixi (source_runs) o'chadi
    op.get_bind().execute(sa.text("delete from sources where name = :name and kind = 'onion_feed'"), {"name": NAME})
