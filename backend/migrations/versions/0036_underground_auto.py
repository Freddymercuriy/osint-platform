"""Yashirin manbali postlar qo'lda tasdiqlanmaydi — `auto` kanalda qotib qolganlari bo'shatiladi

`auto` rejimdagi kanalda yagona manbasi yashirin kanal (dark web forumi, yopiq TG chat) bo'lgan post
`awaiting_approval` bo'lardi, lekin tasdiqlash oqimi (review chat) yozilmagan edi — bunday postlar abadiy qotib
qolardi (masalan, DarkForums'dagi "Kazakhstan Database", 2026-12-31). Egasi qarori (2027-01-01): tasdiqlash olib
tashlandi, planner ularni darhol navbatga qo'yadi (`planner.py`). Bu migratsiya mavjudlarini tuzatadi: 6 soatdan
eskilari — `expired / stale` (tezkor xabar eskirgan, planner'dagi `EXPIRE` bilan bir xil), qolganlari — `queued`.
`review` rejimidagi kanallarga tegilmaydi.

Revision ID: 0036_underground_auto
Revises: 0035_pwnforums_excerpt_off
Create Date: 2027-01-01
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0036_underground_auto"
down_revision: str | None = "0035_pwnforums_excerpt_off"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_AUTO_STUCK = ("from channel_destinations d where d.id = p.destination_id and d.mode = 'auto' "
               "and p.status = 'awaiting_approval'")

# Tartib muhim: avval eskilari, keyin qolgani. Testda ham shu so'rovlar (tests/test_publisher_feed.py)
FIX_SQL = (
    "update channel_posts p set status = 'expired', skip_reason = 'stale', updated_at = now() "
    f"{_AUTO_STUCK} and p.created_at < now() - interval '6 hours'",
    f"update channel_posts p set status = 'queued', updated_at = now() {_AUTO_STUCK}",
)


def upgrade() -> None:
    bind = op.get_bind()
    for sql in FIX_SQL:
        bind.execute(sa.text(sql))


def downgrade() -> None:
    pass  # ma'lumot tuzatish: qotib qolgan holatni tiklash kerak emas
