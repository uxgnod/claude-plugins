"""review.py — stateless revisit selection -> JSON candidates.

Modes: random / onthisday / tag. v1 is intentionally STATELESS — no "last
reviewed" timestamp — so there is nothing extra to sync across devices.
"""

import index
from search import _row  # reuse the compact candidate formatter


def _random(conn, limit):
    return [r["id"] for r in conn.execute(
        "SELECT id FROM memos ORDER BY RANDOM() LIMIT ?", (limit,))]


def _onthisday(conn, limit):
    # Same month-day as today, any earlier year. created is ISO 'YYYY-MM-DDThh...'.
    return [r["id"] for r in conn.execute(
        "SELECT id FROM memos WHERE substr(created,6,5)=strftime('%m-%d','now','localtime') "
        "ORDER BY created DESC LIMIT ?", (limit,))]


def _by_tag(conn, tag, limit):
    tag = (tag or "").lstrip("#")
    return [r["id"] for r in conn.execute(
        "SELECT m.id FROM memos m JOIN tags t ON t.memo_id=m.id "
        "WHERE t.tag=? OR t.tag LIKE ? ORDER BY RANDOM() LIMIT ?",
        (tag, tag + "/%", limit))]


def review(mode: str = "random", tag: str = None, limit: int = 5):
    conn = index.connect()
    index.ensure_fresh(conn)
    try:
        if mode == "onthisday":
            ids = _onthisday(conn, limit)
        elif mode == "tag":
            ids = _by_tag(conn, tag, limit)
        else:
            mode = "random"
            ids = _random(conn, limit)
        items = [r for r in (_row(conn, mid) for mid in ids) if r]
        return {"mode": mode, "items": items}
    finally:
        conn.close()
