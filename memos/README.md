# memo says

A manual, **local-first, git-synced** card-notes plugin for Claude Code. Inspired
by [flomo](https://flomoapp.com/) — but the "analysis & insight" is delegated to the
agent itself. Plugin identifier: **`memos`**; commands are `/memos:<verb>`.

## What it is

- Local markdown files are the single source of truth.
- Those markdown files sync via **git** (a repo separate from this plugin).
- Each machine builds a **disposable** local SQLite index; search is SQLite FTS5
  (trigram) + agent judgment. No embeddings in v1.

> **Two separate git repos.** This repository is the *plugin code* (read-only,
> reinstallable). Your *notes* live in their own repo at `$MEMOS_HOME` (default
> `~/.memos`), created by `/memos:init`. The two never mix; the derived `index/`
> is git-ignored and rebuildable.

## Requirements

- `python3` (3.9+; stdlib only, no pip installs)
- `git`
- A git remote for your notes is optional but recommended (use a **private** repo).

## Install

```text
/plugin marketplace add uxgnod/claude-plugins
/plugin install memos@dx-plugins
```

## First run

```text
/memos:init                 # fresh start, or restore from an existing notes remote
/memos:add 想法… #标签       # zero-friction capture
/memos:ask 我关于X都记过什么   # grounded answer with citations
/memos:review               # random walk / on-this-day / by tag
/memos:sync                 # explicit manual sync
```

## Commands (v1)

| command        | what it does                                          |
| -------------- | ----------------------------------------------------- |
| `/memos:add`   | quick capture (pure speed path, agent doesn't think)  |
| `/memos:ask`   | recall top-K candidates, answer with cited ids        |
| `/memos:review`| revisit: random / on-this-day / by tag                |
| `/memos:sync`  | force commit + pull + push                             |
| `/memos:init`  | set up or restore the data home                       |

## Under the hood

`lib/memosctl.py` is the single deterministic CLI facade. Every subcommand runs a
preflight self-check and prints one JSON envelope `{env, ok, data}`. You can run it
directly:

```bash
MEMOS_HOME=./.memos-test python3 lib/memosctl.py status
```

See `references/` (or `memosctl help <topic>`) for the data format, preflight
handbook, capture conventions, and synthesis rules.

## Roadmap (post-v1)

`/memos:find`, `/memos:stats`, `/memos:insight`; Obsidian storage mode; an optional
semantic layer (embeddings) and cloud backend. The markdown format reserves the
`concepts` field so adding semantics later won't break the contract.

— author: Dx
