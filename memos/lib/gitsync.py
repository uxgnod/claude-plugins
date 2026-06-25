"""gitsync.py — git operations on the memo DATA repo at $MEMOS_HOME.

This is NOT the plugin code repo. It is the user's personal note repo (~/.memos),
created by `init`. Writes always succeed locally first; push is best-effort and
queued when offline ("绝不因为没网而记不下东西").

All commands run with `git -C $MEMOS_HOME`. Network failures are detected and
reported as "offline" rather than raised.
"""

import subprocess
import time

import store

PULL_THROTTLE_SECONDS = 180


def _git(args):
    return subprocess.run(
        ["git", "-C", str(store.memos_home())] + args,
        capture_output=True, text=True,
    )


def git_available() -> bool:
    try:
        return subprocess.run(["git", "--version"], capture_output=True).returncode == 0
    except FileNotFoundError:
        return False


def is_repo() -> bool:
    if not (store.memos_home() / ".git").exists():
        return False
    return _git(["rev-parse", "--is-inside-work-tree"]).returncode == 0


def has_upstream() -> bool:
    return _git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"]).returncode == 0


# --------------------------------------------------------------------------- #
# setup
# --------------------------------------------------------------------------- #
def init_repo(remote: str = ""):
    home = store.memos_home()
    home.mkdir(parents=True, exist_ok=True)
    _git(["init", "-b", "main"])
    if remote:
        _git(["remote", "remove", "origin"])
        _git(["remote", "add", "origin", remote])


def clone(remote: str, dest):
    dest = str(dest)
    return subprocess.run(["git", "clone", remote, dest], capture_output=True, text=True)


# --------------------------------------------------------------------------- #
# commit / push / pull
# --------------------------------------------------------------------------- #
def commit_all(message: str):
    """Stage everything and commit. Returns commit sha or None if nothing changed."""
    _git(["add", "-A"])
    status = _git(["status", "--porcelain"])
    if not status.stdout.strip():
        return None
    res = _git(["commit", "-m", message])
    if res.returncode != 0:
        return None
    return _git(["rev-parse", "HEAD"]).stdout.strip()


def _looks_offline(text: str) -> bool:
    t = (text or "").lower()
    return any(s in t for s in (
        "could not resolve host", "connection refused", "could not read from remote",
        "network is unreachable", "operation timed out", "timed out", "no route to host",
        "unable to access", "failed to connect",
    ))


def push(best_effort: bool = True) -> str:
    """Push to origin. Returns 'pushed' | 'offline' | 'noupstream' | 'failed'."""
    if not has_upstream():
        res = _git(["push", "-u", "origin", "HEAD"])
    else:
        res = _git(["push"])
    if res.returncode == 0:
        _mark(last_push=True, queued=False)
        return "pushed"
    if _looks_offline(res.stderr):
        _mark(queued=True)
        return "offline"
    if best_effort:
        _mark(queued=True)
        return "failed"
    return "failed"


def pull_throttled(force: bool = False) -> str:
    """Returns 'pulled' | 'skipped' | 'offline' | 'conflict' | 'noupstream'."""
    if not has_upstream():
        return "noupstream"
    st = store.read_local()
    last = st.get("last_pull_epoch", 0)
    if not force and (time.time() - last) < PULL_THROTTLE_SECONDS:
        return "skipped"
    res = _git(["pull", "--no-edit", "--no-rebase"])
    if res.returncode == 0:
        _mark(last_pull=True)
        return "pulled"
    blob = (res.stdout + res.stderr)
    if "CONFLICT" in blob or "Merge conflict" in blob:
        return "conflict"
    if _looks_offline(blob):
        return "offline"
    return "offline"


def conflicted_files():
    res = _git(["diff", "--name-only", "--diff-filter=U"])
    return [l for l in res.stdout.splitlines() if l.strip()]


# --------------------------------------------------------------------------- #
# local state timestamps
# --------------------------------------------------------------------------- #
def _mark(last_pull=False, last_push=False, queued=None):
    st = store.read_local()
    now = store.iso(store.now_dt())
    if last_pull:
        st["last_pull"] = now
        st["last_pull_epoch"] = int(time.time())
    if last_push:
        st["last_push"] = now
    if queued is not None:
        st["push_queued"] = queued
    store.write_local(st)
