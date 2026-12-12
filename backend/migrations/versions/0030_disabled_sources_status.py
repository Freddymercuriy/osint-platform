"""O'chiq manbalar: sog'lik holati (ok / degraded / down / never_run) emas — `disabled`

O'chiq manba qo'lda "Ishga tushirish" qilinganda scheduler unga sog'lik holatini yozardi (endi `_keep_disabled`
yozmaydi): "NewsNow: Cyber Attacks" o'chiq bo'lsa ham "OK", CERT.TJ — "Yomonlashgan" bo'lib sanalardi, "O'chirilgan"
hisoblagichi esa kam chiqardi. O'chiq manbada holat faqat sababni bildiradi — `auth_missing` (kalit yo'q), `blocked`
(sayt bloklaydi) — yoki `disabled`; bu ikki sabab saqlanadi, qolganlari `disabled` bo'ladi.

Revision ID: 0030_disabled_sources_status
Revises: 0029_requeue_translate_404
Create Date: 2026-12-12
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0030_disabled_sources_status"
down_revision: str | None = "0029_requeue_translate_404"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Testda ham shu so'rov ishlatiladi (tests/test_scheduler.py)
FIX_SQL = (
    "update sources set status = 'disabled', next_run_at = null, down_since = null "
    "where enabled = false and status in ('ok', 'degraded', 'down', 'never_run')"
)


def upgrade() -> None:
    op.get_bind().execute(sa.text(FIX_SQL))


def downgrade() -> None:
    pass  # ma'lumot tuzatish: avvalgi (noto'g'ri) holatni tiklash kerak emas
