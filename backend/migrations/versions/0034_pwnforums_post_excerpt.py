"""PwnForums (.onion) — mavzuning birinchi postidan qisqa parcha olinsin (`post_excerpt`)

Egasi qarori (2026-12-29): PwnForums mavzularida faqat sarlavha emas, muallif yozgan narsadan ham QISQA parcha
ko'rinsin. `onion_feed` ulagichiga `post_excerpt` qo'shildi — yoqilsa, har YANGI mavzuning birinchi posti ochilib
(qo'shimcha so'rov, kunlik limitga hisoblanadi) `excerpt_chars` (default 280) belgili parcha `summary` ga yoziladi.
Iqtiboslar, kod bloklari va imzo tashlanadi; Doxes / shaxsiy ma'lumot bo'limining mavzulari hech qachon ochilmaydi.

Bu yerda PwnForums manbasida `post_excerpt` yoqiladi (parcha uzunligi — default 280).

Revision ID: 0034_pwnforums_post_excerpt
Revises: 0033_pwnforums_onion_source
Create Date: 2026-12-29
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0034_pwnforums_post_excerpt"
down_revision: str | None = "0033_pwnforums_onion_source"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NAME = "PwnForums (Tor)"
NOTES = ("Tor orqali (TOR_PROXY_URL, docker-compose `tor` xizmati). `_pf_verify` ALTCHA proof-of-work darvozasi "
         "avtomatik yechiladi (login emas). Mavzu sarlavhalari bosh sahifadan (`Latest Posts`, mybb_index); har "
         "yangi mavzuning birinchi postidan QISQA parcha (280 belgi) ham olinadi (`post_excerpt`). Fayllar, rasmlar "
         "va Doxes bo'limi olinmaydi.")
OLD_NOTES = ("Tor orqali (TOR_PROXY_URL, docker-compose `tor` xizmati). `_pf_verify` ALTCHA proof-of-work darvozasi "
             "avtomatik yechiladi (login emas). Faqat mavzu sarlavhalari — post matni, fayllar, mavzu sahifalari "
             "olinmaydi; RSS mehmonga yopiq — bosh sahifadagi `Latest Posts` (mybb_index). Doxes bo'limi yo'q.")


def upgrade() -> None:
    op.get_bind().execute(sa.text(
        "update sources set config = config || '{\"post_excerpt\": true, \"excerpt_chars\": 280}'::jsonb, "
        "notes = :notes where name = :name and kind = 'onion_feed'"
    ), {"name": NAME, "notes": NOTES})


def downgrade() -> None:
    op.get_bind().execute(sa.text(
        "update sources set config = (config - 'post_excerpt') - 'excerpt_chars', notes = :notes "
        "where name = :name and kind = 'onion_feed'"
    ), {"name": NAME, "notes": OLD_NOTES})
