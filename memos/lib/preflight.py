"""preflight.py — per-command environment self-check, run before every subcommand.

Auto-fixes the safe things silently (rebuild a stale/corrupt db; throttled pull on
read commands). Surfaces the three statuses that need a human decision
(NEEDS_INIT / NEEDS_RESTORE / CONFLICT) and the soft OFFLINE state. Returns the
`env` block of the JSON envelope.
"""

import sqlite3

import store
import index
import gitsync


def _blank_env():
    return {
        "status": "READY",
        "memos_home": str(store.memos_home()),
        "git": {"repo": False, "remote": None, "behind": None,
                "last_pull": None, "push_queued": False},
        "db": {"present": False, "fresh": False, "count": 0},
    }


def _refresh_db(env):
    """Ensure the cache is fresh; rebuild from scratch if the file is corrupt."""
    try:
        conn = index.connect()
        index.ensure_fresh(conn)
        env["db"]["count"] = index.count(conn)
        conn.close()
    except sqlite3.DatabaseError:
        try:
            store.db_path().unlink()
        except OSError:
            pass
        conn = index.connect()
        index.ensure_fresh(conn)
        env["db"]["count"] = index.count(conn)
        conn.close()
    env["db"]["present"] = True
    env["db"]["fresh"] = True


def run(kind: str = "read") -> dict:
    """kind: 'read' (may pull) or 'write' (never blocks on network)."""
    env = _blank_env()

    # NEEDS_INIT — data home not set up yet.
    if not store.config_path().exists():
        env["status"] = "NEEDS_INIT"
        return env

    cfg = store.read_config()
    remote = (cfg.get("remote") or "").strip() or None
    env["git"]["remote"] = remote
    env["git"]["repo"] = gitsync.is_repo()

    # NEEDS_RESTORE — config points at a remote but no memos exist locally
    # (typical on a fresh machine right after install).
    if remote and not any(store.iter_memo_files()) and not gitsync.is_repo():
        env["status"] = "NEEDS_RESTORE"
        return env

    _refresh_db(env)

    st = store.read_local()
    env["git"]["last_pull"] = st.get("last_pull")
    env["git"]["push_queued"] = bool(st.get("push_queued"))

    # Read commands: throttled best-effort pull. Writes never touch the network
    # here — they commit locally and push best-effort in the command itself.
    if kind == "read" and gitsync.is_repo() and remote:
        res = gitsync.pull_throttled()
        if res == "conflict":
            env["status"] = "CONFLICT"
            env["git"]["conflicts"] = gitsync.conflicted_files()
        elif res == "offline":
            env["status"] = "OFFLINE"
        elif res == "pulled":
            _refresh_db(env)
            env["git"]["behind"] = 0
        elif res in ("skipped", "noupstream"):
            env["git"]["behind"] = 0

    return env
