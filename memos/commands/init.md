---
description: Set up or restore the memos data home (~/.memos). First-run wizard.
argument-hint: [git-remote-url]
---

Set up the memo **data** repository at `$MEMOS_HOME` (default `~/.memos`). This is
separate from the plugin code. Read `${CLAUDE_PLUGIN_ROOT}/references/preflight.md`
for the full handbook.

First check state: `python3 "${CLAUDE_PLUGIN_ROOT}/lib/memosctl.py" status`.

Then ask the user which path they want (unless `$ARGUMENTS` already makes it clear):

1. **Fresh start** — brand new local library:
   `python3 "${CLAUDE_PLUGIN_ROOT}/lib/memosctl.py" init [--remote <url>]`
   `--remote` is optional; if they have no git remote yet, help them create one
   (e.g. `gh repo create <name> --private`) and pass it, or skip it and add later.

2. **Restore from an existing remote** (new machine, notes already on git):
   `python3 "${CLAUDE_PLUGIN_ROOT}/lib/memosctl.py" init --restore --remote <url>`

Recommend a **private** git repo for personal notes. After it returns, confirm the
result from `data` (mode, memos_home, remote, count) in one or two sentences.

Respond in the user's language.
