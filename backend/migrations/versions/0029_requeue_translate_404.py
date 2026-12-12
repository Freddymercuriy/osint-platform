"""Tarjima: eski API (404) tufayli `failed` bo'lgan qatorlar qayta navbatga

DeepCore tarjima servisi API'ni `/v1/*` ga ko'chirgan, klient esa eski `/translate/batch` ga murojaat qilib 404 olgan —
~7 900 qator `failed` ("Tarjima servisi: HTTP 404 (/translate/batch)") bo'lib qoldi. Xato matnda emas, klientda edi
(endi tuzatilgan), shuning uchun bu qatorlar `pending` ga qaytariladi: token sozlangach o'zi tarjima qilinadi
("Xatolarni qayta urinish" ni bosish shart emas). Token sozlanmaguncha worker ularga tegmaydi — UI "hali tarjima
qilinmagan" deb ko'rsatadi. Boshqa sabab bilan `failed` bo'lganlar o'zgarmaydi.

Revision ID: 0029_requeue_translate_404
Revises: 0028_kursiv_google_news
Create Date: 2026-12-12
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0029_requeue_translate_404"
down_revision: str | None = "0028_kursiv_google_news"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Testda ham shu so'rov ishlatiladi (tests/test_translator_nllb.py)
REQUEUE_SQL = (
    "update event_translations set status = 'pending', attempts = 0, next_attempt_at = null, error = null "
    "where status = 'failed' and error like 'Tarjima servisi: HTTP 404 (/translate/batch)%'"
)


def upgrade() -> None:
    op.get_bind().execute(sa.text(REQUEUE_SQL))


def downgrade() -> None:
    pass  # ma'lumot tuzatish: qaytarib bo'lmaydi va kerak ham emas
