"""store.py — markdown truth-source I/O for memos.

Owns: $MEMOS_HOME resolution, id generation, frontmatter parse/serialize,
inline #tag extraction, memo file read/write, config/.local.json access.

Stdlib only — no PyYAML, no third-party deps — so the plugin runs anywhere
python3 does. The frontmatter/config dialect handled here is a constrained
subset (scalars + simple inline lists), documented in references/data-format.md.

storage_mode in v1 is always "standalone": memos live flat under
$MEMOS_HOME/memos/YYYY/MM/. layout.py will generalize this in v1.1 (Obsidian).
"""

import os
import re
import secrets
from datetime import datetime
from pathlib import Path

SCHEMA_VERSION = 1
DEFAULT_SOURCE = "cli"

# Inline tag: "#产品/灵感", "#笔记法". Allows "/" for hierarchy and CJK; stops at
# whitespace or another "#". Must be preceded by start-of-string or whitespace so
# that "C#" inside a word is not picked up.
TAG_RE = re.compile(r"(?:^|\s)#([^\s#]+)")

FRONT_ORDER = ["id", "created", "updated", "tags", "source", "links", "concepts"]


# --------------------------------------------------------------------------- #
# Path resolution (standalone storage_mode)
# --------------------------------------------------------------------------- #
def memos_home() -> Path:
    """$MEMOS_HOME, default ~/.memos. This is the git repo root for memo data."""
    return Path(os.environ.get("MEMOS_HOME", str(Path.home() / ".memos"))).expanduser()


def memos_dir() -> Path:
    return memos_home() / "memos"


def index_dir() -> Path:
    return memos_home() / "index"


def db_path() -> Path:
    return index_dir() / "memos.db"


def config_path() -> Path:
    return memos_home() / "config.yaml"


def gitignore_path() -> Path:
    return memos_home() / ".gitignore"


def local_state_path() -> Path:
    return memos_home() / ".local.json"


# --------------------------------------------------------------------------- #
# ids, timestamps, tags
# --------------------------------------------------------------------------- #
def new_id() -> str:
    """6 hex chars, e.g. '7f3a9c'."""
    return secrets.token_hex(3)


def now_dt() -> datetime:
    return datetime.now().astimezone()


def iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def extract_tags(text: str):
    """Inline #tags in order of appearance, de-duplicated. Content is left intact."""
    out = []
    for m in TAG_RE.finditer(text or ""):
        t = m.group(1).rstrip("#/.,;:!?，。；：！？)）]】")
        if t and t not in out:
            out.append(t)
    return out


# --------------------------------------------------------------------------- #
# frontmatter (constrained YAML subset)
# --------------------------------------------------------------------------- #
def _parse_value(val: str):
    val = val.strip()
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [x.strip() for x in inner.split(",") if x.strip()]
    return val


def _dump_value(v):
    if isinstance(v, list):
        return "[" + ", ".join(str(x) for x in v) + "]"
    return str(v)


def parse_frontmatter(raw: str):
    """Return (meta dict, body str). meta values are scalars or lists."""
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, raw
    meta = {}
    i = 1
    while i < len(lines) and lines[i].strip() != "---":
        line = lines[i]
        if ":" in line:
            key, _, val = line.partition(":")
            meta[key.strip()] = _parse_value(val)
        i += 1
    body = "\n".join(lines[i + 1:]) if i < len(lines) else ""
    if body.startswith("\n"):
        body = body[1:]
    return meta, body


def dump_frontmatter(meta: dict) -> str:
    keys = [k for k in FRONT_ORDER if k in meta] + [k for k in meta if k not in FRONT_ORDER]
    out = ["---"]
    for k in keys:
        out.append(f"{k}: {_dump_value(meta[k])}")
    out.append("---")
    return "\n".join(out)


# --------------------------------------------------------------------------- #
# memo files
# --------------------------------------------------------------------------- #
def file_for(memo_id: str, created: datetime) -> Path:
    sub = memos_dir() / f"{created:%Y}" / f"{created:%m}"
    name = f"{created:%Y%m%d-%H%M%S}-{memo_id[:4]}.md"
    return sub / name


def create_memo(content: str, tags=None, source=DEFAULT_SOURCE, links=None):
    """Write a new memo md file. Returns (id, path, meta)."""
    created = now_dt()
    memo_id = new_id()
    all_tags = []
    for t in (tags or []) + extract_tags(content):
        if t not in all_tags:
            all_tags.append(t)
    meta = {
        "id": memo_id,
        "created": iso(created),
        "updated": iso(created),
        "tags": all_tags,
        "source": source,
        "links": links or [],
    }
    path = file_for(memo_id, created)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_frontmatter(meta) + "\n" + content.rstrip("\n") + "\n", encoding="utf-8")
    return memo_id, path, meta


def read_memo(path):
    meta, body = parse_frontmatter(Path(path).read_text(encoding="utf-8"))
    return meta, body


def iter_memo_files():
    base = memos_dir()
    if not base.exists():
        return
    yield from sorted(base.rglob("*.md"))


# --------------------------------------------------------------------------- #
# config.yaml + .local.json
# --------------------------------------------------------------------------- #
def read_config() -> dict:
    p = config_path()
    if not p.exists():
        return {}
    cfg = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.rstrip()
        if not line or line.lstrip().startswith("#") or ":" not in line:
            continue
        if line[0] in " \t":  # ignore nested keys in v1
            continue
        key, _, val = line.partition(":")
        cfg[key.strip()] = _parse_value(val)
    return cfg


def write_config(remote: str = "", storage_mode: str = "standalone"):
    lines = [
        f"schema_version: {SCHEMA_VERSION}",
        f"storage_mode: {storage_mode}",
        f"remote: {remote or ''}",
    ]
    config_path().write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_gitignore():
    gitignore_path().write_text("index/\n.local.json\n", encoding="utf-8")


def read_local() -> dict:
    import json
    p = local_state_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}


def write_local(state: dict):
    import json
    local_state_path().write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
