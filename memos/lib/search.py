"""search.py — FTS + tag + recency recall -> compact JSON candidates.

Feeds /memos:ask (and later /memos:find). Returns at most `limit` candidates,
each a small dict the agent can read without ever cat-ing the whole corpus.
"""

import sqlite3

import index

EXCERPT_CHARS = 240


def _excerpt(content: str) -> str:
    s = " ".join((content or "").split())
    return s if len(s) <= EXCERPT_CHARS else s[:EXCERPT_CHARS] + "…"


def _row(conn, mid):
    r = conn.execute(
        "SELECT id, created, content FROM memos WHERE id=?", (mid,)
    ).fetchone()
    if not r:
        return None
    tags = [t["tag"] for t in conn.execute("SELECT tag FROM tags WHERE memo_id=?", (mid,))]
    return {"id": r["id"], "created": r["created"], "tags": tags,
            "excerpt": _excerpt(r["content"])}


def _fts_ids(conn, query, limit):
    q = '"' + query.replace('"', '""') + '"'
    try:
        cur = conn.execute(
            "SELECT id FROM memos_fts WHERE memos_fts MATCH ? "
            "ORDER BY bm25(memos_fts) LIMIT ?",
            (q, limit),
        )
        return [r["id"] for r in cur]
    except sqlite3.OperationalError:
        return []


def _like_ids(conn, query, limit):
    like = f"%{query}%"
    cur = conn.execute(
        "SELECT DISTINCT m.id FROM memos m "
        "LEFT JOIN tags t ON t.memo_id = m.id "
        "WHERE m.content LIKE ? OR t.tag LIKE ? "
        "ORDER BY m.created DESC LIMIT ?",
        (like, like, limit),
    )
    return [r["id"] for r in cur]


def _tag_ids(conn, tag, limit):
    cur = conn.execute(
        "SELECT m.id FROM memos m JOIN tags t ON t.memo_id = m.id "
        "WHERE t.tag = ? OR t.tag LIKE ? ORDER BY m.created DESC LIMIT ?",
        (tag, tag + "/%", limit),
    )
    return [r["id"] for r in cur]


def search(query: str, limit: int = 12):
    query = (query or "").strip()
    conn = index.connect()
    index.ensure_fresh(conn)
    try:
        ordered = []
        if query.startswith("#"):
            ordered = _tag_ids(conn, query[1:], limit)
        if not ordered:
            ordered = _fts_ids(conn, query, limit)
            if len(ordered) < limit:
                for mid in _like_ids(conn, query, limit):
                    if mid not in ordered:
                        ordered.append(mid)
        results = []
        for mid in ordered[:limit]:
            row = _row(conn, mid)
            if row:
                results.append(row)
        return results
    finally:
        conn.close()
