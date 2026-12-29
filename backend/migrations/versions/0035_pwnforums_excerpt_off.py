"""PwnForums (.onion) — `post_excerpt` o'chiriladi (mavzu sahifasi mehmonga 403, login kerak)

0034 da PwnForums manbasida `post_excerpt` yoqilgan edi, lekin jonli tekshiruvda (2026-12-29) aniqlandi: PwnForums
mavzu sahifasini (`Thread-...`) mehmonga **HTTP 403** qaytaradi — "You are not logged in or registered. Please
login". Ya'ni post matni faqat ro'yxatdan o'tgan foydalanuvchiga ochiq, platforma esa login / akkaunt ishlatmaydi.
Shuning uchun parcha jismonan olinmaydi; yoqilgan holda har yig'ishda bitta behuda 403 so'rov ketadi (forum bizni
probing deb hisoblashi mumkin). `post_excerpt` o'chiriladi — faqat mehmonga ochiq metadata (sarlavha/bo'lim/
muallif/vaqt) qoladi. `onion_feed` ulagichidagi `post_excerpt` xususiyati kodda qoladi (login talab qilmaydigan,
mavzu sahifalari mehmonga ochiq forumlar uchun).

Revision ID: 0035_pwnforums_excerpt_off
Revises: 0034_pwnforums_post_excerpt
Create Date: 2026-12-29
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0035_pwnforums_excerpt_off"
down_revision: str | None = "0034_pwnforums_post_excerpt"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NAME = "PwnForums (Tor)"
NOTES = ("Tor orqali (TOR_PROXY_URL, docker-compose `tor` xizmati). `_pf_verify` ALTCHA proof-of-work darvozasi "
         "avtomatik yechiladi (login emas). Faqat mavzu sarlavhalari — mavzu sahifalari mehmonga 403 (login kerak), "
         "shuning uchun post matni, fayllar, mavzu sahifalari olinmaydi; RSS mehmonga yopiq — bosh sahifadagi "
         "`Latest Posts` (mybb_index). Doxes bo'limi yo'q.")


def upgrade() -> None:
    op.get_bind().execute(sa.text(
        "update sources set config = (config - 'post_excerpt') - 'excerpt_chars', notes = :notes "
        "where name = :name and kind = 'onion_feed'"
    ), {"name": NAME, "notes": NOTES})


def downgrade() -> None:
    op.get_bind().execute(sa.text(
        "update sources set config = config || '{\"post_excerpt\": true, \"excerpt_chars\": 280}'::jsonb "
        "where name = :name and kind = 'onion_feed'"
    ), {"name": NAME})
