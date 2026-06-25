# Data format — the cross-environment, cross-version contract

This is the most important file in the system. The markdown frontmatter is the
**wire protocol**: the only thing every environment and version must agree on. It
must stay backward compatible. The SQLite db is a derived view and may change
freely (bump `schema_version` to force a rebuild).

## Memo file

Path: `$MEMOS_HOME/memos/YYYY/MM/<YYYYMMDD-HHMMSS-xxxx>.md`
(`xxxx` = first 4 chars of the id). One file = one memo = one unique id, which is
why merge conflicts are rare.

```markdown
---
id: 7f3a9c
created: 2026-06-24T14:30:12+08:00
updated: 2026-06-24T14:30:12+08:00
tags: [产品/灵感, 笔记法]
source: cli
links: []
---
今天想到 memos 其实就是个"渐进式披露"的笔记盒……
```

### Frontmatter fields

| field     | type            | notes                                                        |
| --------- | --------------- | ------------------------------------------------------------ |
| `id`      | string (6 hex)  | stable, unique. Citations and links reference this.          |
| `created` | ISO 8601 + tz   | never changes.                                               |
| `updated` | ISO 8601 + tz   | bumped on edit.                                              |
| `tags`    | inline list     | `[a, b]`. Hierarchical with `/` (e.g. `产品/灵感`).           |
| `source`  | string          | `cli`, etc.                                                  |
| `links`   | inline list     | ids of related memos. Empty `[]` by default.                |
| `concepts`| inline list     | **reserved for v2 semantic layer. Not written in v1.**       |

The parser is a constrained YAML subset (scalars + `[a, b]` inline lists) — do not
introduce block lists, multiline scalars, or nested maps in frontmatter.

## Data home layout

```
$MEMOS_HOME/                 # git repo root for memo data (NOT the plugin)
├── memos/YYYY/MM/*.md       # truth source, git-tracked
├── config.yaml              # git-tracked: schema_version, storage_mode, remote
├── .gitignore               # git-tracked: ignores index/ and .local.json
├── index/memos.db           # derived cache, NEVER committed, rebuildable
└── .local.json              # per-machine state (last_pull/last_push), NEVER committed
```

## SQLite schema (derived cache)

- `memos(id, created, updated, source, content, content_hash, file_path)`
- `tags(memo_id, tag)`
- `links(src_id, dst_id)`
- `memos_fts` — FTS5 virtual table (trigram tokenizer) over content + tags
- `meta(key, value)` — holds `schema_version`, `corpus_signature`, `fts`

`corpus_signature` = `"<file_count>:<max_mtime_ns>"`. Each command compares it; on
mismatch (or schema_version / fts-availability change) the cache is rebuilt from md.
The db is disposable: if it is missing or corrupt, delete and rebuild.

## id scheme

`secrets.token_hex(3)` → 6 hex chars. Filenames embed the timestamp plus the first
4 chars for human-sortable, collision-resistant names.

## Future-proofing

The semantic layer (v2) will add a `concepts` field here and git-friendly sidecar
vector files keyed by `id`, recomputed by `content_hash`. v1 reserves the field
name only — there is no embedding code anywhere in `lib/`.
