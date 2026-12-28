"""Kam yozadigan manbalar: "eskirgan lenta" chegarasi o'z chastotasiga mos (`config.stale_after_days`)

Umumiy qoida — eng yangi element 14 kundan eski bo'lsa "degraded" (`scheduler.STALE_DAYS`). Ikki manba sog'lom holatda
ham bundan siyrak yozadi va doim "Beqaror" bo'lib turardi (lentalar 2026-12-28 da o'lchandi):
- Bitdefender Labs — nashrlar orasida 66 kungacha tanaffus (2026-03 … 2026-11, 15 ta maqola) → 90 kun;
- KG-CERT (KCOKB) — 301 kungacha (2026-02-02 → 2026-11-30) → 365 kun.
Chegara qoladi, faqat kengroq: lenta haqiqatan to'xtasa baribir "degraded" bo'ladi. Admin o'zi qiymat qo'ygan bo'lsa —
tegilmaydi. Holat qo'lda yozilmaydi: manba navbatga qo'yiladi, holatni keyingi haqiqiy yig'ish belgilaydi.

Revision ID: 0031_slow_feed_thresholds
Revises: 0030_disabled_sources_status
Create Date: 2026-12-28
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0031_slow_feed_thresholds"
down_revision: str | None = "0030_disabled_sources_status"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

THRESHOLDS = {"Bitdefender Labs": 90, "KG-CERT (KCOKB)": 365}

# Testda ham shu so'rovlar ishlatiladi (tests/test_scheduler.py)
SET_SQL = (
    "update sources set config = config || jsonb_build_object('stale_after_days', cast(:days as int)), "
    "next_run_at = case when enabled then now() else next_run_at end, updated_at = now() "
    "where name = :name and not config ? 'stale_after_days'"
)
UNSET_SQL = (
    "update sources set config = config - 'stale_after_days', updated_at = now() "
    "where name = :name and config -> 'stale_after_days' = to_jsonb(cast(:days as int))"
)


def _run(sql: str) -> None:
    for name, days in THRESHOLDS.items():
        op.get_bind().execute(sa.text(sql), {"name": name, "days": days})


def upgrade() -> None:
    _run(SET_SQL)


def downgrade() -> None:
    _run(UNSET_SQL)
