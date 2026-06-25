---
description: Force a manual sync of your memos data repo (commit, pull, push).
---

Run:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/memosctl.py" sync
```

Report the outcome from `data` (committed / pull / push) in one line. Handle status:

- `READY` — synced; say so briefly.
- `OFFLINE` — local is safe, changes are queued; tell the user it'll sync next time.
- `CONFLICT` — list `env.git.conflicts` and offer to help resolve the conflicting
  memo files (each file is one memo, so conflicts are rare and small). See
  `${CLAUDE_PLUGIN_ROOT}/references/preflight.md`.

If `env.status` is `NEEDS_INIT`/`NEEDS_RESTORE`, run `/memos:init` first.

Respond in the user's language.
