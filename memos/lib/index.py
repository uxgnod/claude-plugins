"""index.py — derived SQLite cache (never committed to git; rebuildable from md).

Tables: memos, tags, links, meta, and memos_fts (FTS5). The corpus_signature
(file count + max mtime) is a cheap change detector: if it differs from the one
stored in meta, or schema_version changed, we rebuild. v1 rebuilds the whole
cache on any change — thousands of memos rebuild in well under a second, which
matches the design's tolerance ("有变化就整体重建也无感").

FTS5 uses the 'trigram' tokenizer: substring matching that works for CJK as well
as Latin text. Falls back gracefully if the SQLite build lacks FTS5/trigram.
"""

import sqlite3
import hashlib

import store


def content_hash(content: str) -> str:
    return hashlib.sha1(content.encode("utf-8")).hexdigest()


def corpus_signature() -> str:
    files = list(store.iter_memo_files())
    if not files:
        return "0:0"
    max_mtime = max(f.stat().st_mtime_ns for f in files)
    return f"{len(files)}:{max_mtime}"


def connect() -> sqlite3.Connection:
    store.index_dir().mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(store.db_path()))
    conn.row_factory = sqlite3.Row
    return conn


def _fts_available(conn) -> bool:
    try:
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS memos_fts "
                     "USING fts5(id UNINDEXED, content, tags, tokenize='trigram')")
        return True
    except sqlite3.OperationalError:
        return False


def _init_schema(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS memos(
            id TEXT PRIMARY KEY, created TEXT, updated TEXT, source TEXT,
            content TEXT, content_hash TEXT, file_path TEXT);
        CREATE TABLE IF NOT EXISTS tags(memo_id TEXT, tag TEXT);
        CREATE TABLE IF NOT EXISTS links(src_id TEXT, dst_id TEXT);
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE INDEX IF NOT EXISTS idx_tags_tag ON tags(tag);
        CREATE INDEX IF NOT EXISTS idx_tags_memo ON tags(memo_id);
        """
    )
    return _fts_available(conn)


def _get_meta(conn, key):
    row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row["value"] if row else None


def _set_meta(conn, key, value):
    conn.execute(
        "INSERT INTO meta(key,value) VALUES(?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)),
    )


def _full_rebuild(conn, has_fts):
    conn.execute("DELETE FROM memos")
    conn.execute("DELETE FROM tags")
    conn.execute("DELETE FROM links")
    if has_fts:
        conn.execute("DELETE FROM memos_fts")
    for path in store.iter_memo_files():
        meta, body = store.read_memo(path)
        mid = meta.get("id")
        if not mid:
            continue
        tags = meta.get("tags") or []
        links = meta.get("links") or []
        conn.execute(
            "INSERT OR REPLACE INTO memos(id,created,updated,source,content,content_hash,file_path)"
            " VALUES(?,?,?,?,?,?,?)",
            (mid, meta.get("created"), meta.get("updated"), meta.get("source"),
             body, content_hash(body), str(path)),
        )
        for t in tags:
            conn.execute("INSERT INTO tags(memo_id,tag) VALUES(?,?)", (mid, t))
        for dst in links:
            conn.execute("INSERT INTO links(src_id,dst_id) VALUES(?,?)", (mid, dst))
        if has_fts:
            conn.execute("INSERT INTO memos_fts(id,content,tags) VALUES(?,?,?)",
                         (mid, body, " ".join(tags)))
    _set_meta(conn, "schema_version", store.SCHEMA_VERSION)
    _set_meta(conn, "corpus_signature", corpus_signature())
    _set_meta(conn, "fts", "1" if has_fts else "0")


def ensure_fresh(conn) -> bool:
    """Rebuild the cache if schema_version or corpus_signature changed.

    Returns whether FTS is available. Raises sqlite3.DatabaseError if the db is
    corrupt — preflight catches that, deletes the file, and calls again.
    """
    has_fts = _init_schema(conn)
    stale = (
        _get_meta(conn, "schema_version") != str(store.SCHEMA_VERSION)
        or _get_meta(conn, "corpus_signature") != corpus_signature()
        or _get_meta(conn, "fts") != ("1" if has_fts else "0")
    )
    if stale:
        _full_rebuild(conn, has_fts)
    conn.commit()
    return has_fts


def count(conn) -> int:
    return conn.execute("SELECT COUNT(*) AS c FROM memos").fetchone()["c"]
