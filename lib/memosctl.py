#!/usr/bin/env python3
"""memosctl — the single deterministic CLI facade for the memos plugin.

Every subcommand runs preflight first and prints one JSON envelope:

    {"env": {...}, "ok": true/false, "data": {...}}  (or "error": "...")

Commands (.md files) only ever talk to this. Internal modules (store/index/
search/review/gitsync/preflight) are implementation details. Also usable by a
human at the shell.

Run:  python3 lib/memosctl.py <cmd> [args]
"""

import sys
import json
import argparse
from datetime import datetime

import store
import index
import search as search_mod
import review as review_mod
import gitsync
import preflight

HELP_TOPICS = {
    "data-format": "data-format.md",
    "preflight": "preflight.md",
    "capture": "capture-conventions.md",
    "synthesis": "synthesis-guide.md",
}


def envelope(env, ok, data=None, error=None):
    out = {"env": env, "ok": ok}
    if data is not None:
        out["data"] = data
    if error is not None:
        out["error"] = error
    return out


def emit(obj):
    json.dump(obj, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def _today_counts():
    conn = index.connect()
    try:
        total = index.count(conn)
        today = datetime.now().astimezone().strftime("%Y-%m-%d")
        n = conn.execute(
            "SELECT COUNT(*) AS c FROM memos WHERE substr(created,1,10)=?", (today,)
        ).fetchone()["c"]
        return n, total
    finally:
        conn.close()


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #
def cmd_status(args):
    env = preflight.run("read")
    return envelope(env, True, {"memos_home": env["memos_home"]})


def cmd_add(args):
    env = preflight.run("write")
    if env["status"] in ("NEEDS_INIT", "NEEDS_RESTORE"):
        return envelope(env, False, error="not_initialized")

    content = (sys.stdin.read() if args.stdin else " ".join(args.content or "")).strip()
    if not content:
        return envelope(env, False, error="empty_content")

    memo_id, path, meta = store.create_memo(content, source="cli")

    # refresh the cache so counts include this memo
    conn = index.connect()
    index.ensure_fresh(conn)
    conn.close()
    today_count, total = _today_counts()

    pushed = None
    if gitsync.git_available() and gitsync.is_repo():
        gitsync.commit_all(f"add {memo_id}")
        remote = (store.read_config().get("remote") or "").strip()
        if remote:
            pushed = gitsync.push(best_effort=True)

    env = preflight.run("read")  # re-read for fresh count/queue state (no network on writes path already pulled)
    return envelope(env, True, {
        "id": memo_id,
        "tags": meta["tags"],
        "today_count": today_count,
        "total": total,
        "file": str(path),
        "push": pushed,
    })


def cmd_ask(args):
    env = preflight.run("read")
    if env["status"] in ("NEEDS_INIT", "NEEDS_RESTORE"):
        return envelope(env, False, error="not_initialized")
    query = " ".join(args.query or "")
    candidates = search_mod.search(query, limit=args.limit)
    return envelope(env, True, {"query": query, "count": len(candidates),
                                "candidates": candidates})


def cmd_search(args):  # alias of ask, for human/CLI use
    return cmd_ask(args)


def cmd_review(args):
    env = preflight.run("read")
    if env["status"] in ("NEEDS_INIT", "NEEDS_RESTORE"):
        return envelope(env, False, error="not_initialized")
    data = review_mod.review(mode=args.mode, tag=args.tag, limit=args.limit)
    return envelope(env, True, data)


def cmd_sync(args):
    env = preflight.run("read")
    if env["status"] in ("NEEDS_INIT", "NEEDS_RESTORE"):
        return envelope(env, False, error="not_initialized")
    result = {"committed": None, "pull": None, "push": None}
    if gitsync.git_available() and gitsync.is_repo():
        result["committed"] = gitsync.commit_all("sync")
        remote = (store.read_config().get("remote") or "").strip()
        if remote:
            result["pull"] = gitsync.pull_throttled(force=True)
            if result["pull"] == "conflict":
                env["status"] = "CONFLICT"
                env["git"]["conflicts"] = gitsync.conflicted_files()
                return envelope(env, False, result, error="conflict")
            # refresh cache after a pull may have changed files
            conn = index.connect(); index.ensure_fresh(conn); conn.close()
            result["push"] = gitsync.push(best_effort=True)
    env = preflight.run("read")
    return envelope(env, True, result)


def cmd_reindex(args):
    env = preflight.run("read")
    try:
        store.db_path().unlink()
    except OSError:
        pass
    conn = index.connect()
    index.ensure_fresh(conn)
    n = index.count(conn)
    conn.close()
    return envelope(env, True, {"reindexed": n})


def cmd_init(args):
    home = store.memos_home()
    if not gitsync.git_available():
        return envelope(preflight.run("read"), False, error="git_not_found")

    if args.restore:
        if not args.remote:
            return envelope(_blank(), False, error="restore_requires_remote")
        if any(home.iterdir()) if home.exists() else False:
            return envelope(_blank(), False, error="home_not_empty")
        res = gitsync.clone(args.remote, home)
        if res.returncode != 0:
            return envelope(_blank(), False, error="clone_failed",
                            data={"detail": res.stderr.strip()})
        if not store.config_path().exists():
            store.write_config(remote=args.remote)
        store.write_gitignore()
    else:
        home.mkdir(parents=True, exist_ok=True)
        store.memos_dir().mkdir(parents=True, exist_ok=True)
        store.write_config(remote=args.remote or "")
        store.write_gitignore()
        gitsync.init_repo(remote=args.remote or "")
        gitsync.commit_all("init memos")
        if args.remote:
            gitsync.push(best_effort=True)

    conn = index.connect()
    index.ensure_fresh(conn)
    n = index.count(conn)
    conn.close()
    env = preflight.run("read")
    return envelope(env, True, {
        "mode": "restore" if args.restore else "fresh",
        "memos_home": str(home),
        "remote": (store.read_config().get("remote") or "") or None,
        "count": n,
    })


def cmd_help(args):
    from pathlib import Path
    refs = Path(__file__).resolve().parent.parent / "references"
    topic = args.topic
    if not topic or topic not in HELP_TOPICS:
        print("Topics: " + ", ".join(sorted(HELP_TOPICS)))
        return None
    fp = refs / HELP_TOPICS[topic]
    print(fp.read_text(encoding="utf-8") if fp.exists() else f"(missing {fp})")
    return None


def _blank():
    return preflight._blank_env()


# --------------------------------------------------------------------------- #
# argparse
# --------------------------------------------------------------------------- #
def build_parser():
    p = argparse.ArgumentParser(prog="memosctl")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status").set_defaults(fn=cmd_status)

    a = sub.add_parser("add")
    a.add_argument("content", nargs="*")
    a.add_argument("--stdin", action="store_true", help="read content from stdin")
    a.set_defaults(fn=cmd_add)

    for name in ("ask", "search"):
        s = sub.add_parser(name)
        s.add_argument("query", nargs="*")
        s.add_argument("--limit", type=int, default=12)
        s.set_defaults(fn=cmd_ask if name == "ask" else cmd_search)

    r = sub.add_parser("review")
    r.add_argument("--mode", choices=["random", "onthisday", "tag"], default="random")
    r.add_argument("--tag", default=None)
    r.add_argument("--limit", type=int, default=5)
    r.set_defaults(fn=cmd_review)

    sub.add_parser("sync").set_defaults(fn=cmd_sync)
    sub.add_parser("reindex").set_defaults(fn=cmd_reindex)

    i = sub.add_parser("init")
    i.add_argument("--remote", default=None, help="git remote URL")
    i.add_argument("--restore", action="store_true", help="clone from --remote instead of fresh init")
    i.set_defaults(fn=cmd_init)

    h = sub.add_parser("help")
    h.add_argument("topic", nargs="?")
    h.set_defaults(fn=cmd_help)

    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        result = args.fn(args)
    except Exception as exc:  # never crash without an envelope
        import traceback
        emit({"env": _blank(), "ok": False, "error": "exception",
              "detail": str(exc), "trace": traceback.format_exc().splitlines()[-3:]})
        return 1
    if result is not None:
        emit(result)
        return 0 if result.get("ok") else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
