"""Kursiv.media (KZ): RSS bot-tekshiruvi bilan yopildi — Google News'ga (site:kz.kursiv.media) o'tkazildi

2026-12-11 dan `kz.kursiv.media/feed/` RSS o'rniga JS proof-of-work tekshiruv sahifasini qaytaradi (`__js_p_` cookie,
`get_jhash`; HTTP 200, text/html) — manba "down" (SAXParseException) bo'lib qoldi. Tekshiruvni chetlab o'tish qoidaga
zid, shuning uchun manba `google_news` (`site:kz.kursiv.media`, rus nashri) orqali o'qiladi — saytning o'ziga murojaat
qilinmaydi (0026 dagi Daryo.uz (RU) kabi). Havolalar boshqa (news.google.com) bo'lgani uchun birinchi yig'ish — baseline.
Admin config'ni o'zgartirgan bo'lsa — tegilmaydi.

Revision ID: 0028_kursiv_google_news
Revises: 0027_remove_checks
Create Date: 2026-12-12
"""
import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0028_kursiv_google_news"
down_revision: str | None = "0027_remove_checks"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NAME = "Kursiv.media (KZ)"
OLD = ("rss", {"url": "https://kz.kursiv.media/feed/"}, 600)
NEW = ("google_news", {"query": "site:kz.kursiv.media when:7d"}, 1800)
NOTE = ("kz.kursiv.media RSS 2026-12-11 dan JS bot-tekshiruvi (proof-of-work) qaytaradi — Google News "
        "(site:kz.kursiv.media, rus nashri) orqali; saytning o'ziga so'rov yuborilmaydi.")


def _swap(kind_from: str, cfg_from: dict, interval_from: int, kind_to: str, cfg_to: dict, interval_to: int,
          notes: str) -> None:
    op.get_bind().execute(sa.text(
        "update sources set kind = :kto, config = cast(:cto as jsonb), notes = :notes, "
        "interval_seconds = case when interval_seconds = :ifrom then :ito else interval_seconds end, "
        "baseline_done = false, state = '{}'::jsonb, etag = null, last_modified = null, "
        "status = case when enabled then 'never_run' else status end, last_error = null, last_http_status = null, "
        "consecutive_failures = 0, down_since = null, retry_after_seconds = null, last_outcome = null, "
        "next_run_at = null, updated_at = now() "  # scheduler bir interval ichida tarqatib rejalashtiradi
        "where name = :name and kind = :kfrom and config = cast(:cfrom as jsonb)"
    ), {"name": NAME, "kfrom": kind_from, "cfrom": json.dumps(cfg_from), "kto": kind_to, "cto": json.dumps(cfg_to),
        "ifrom": interval_from, "ito": interval_to, "notes": notes})


def upgrade() -> None:
    _swap(*OLD, *NEW, NOTE)


def downgrade() -> None:
    _swap(*NEW, *OLD, "")
