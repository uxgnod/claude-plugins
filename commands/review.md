---
description: Revisit your memos — random walk, on-this-day, or by tag.
argument-hint: [random|onthisday|tag <#tag>]
---

Pick a mode from `$ARGUMENTS` (default `random`):

```bash
# random walk
python3 "${CLAUDE_PLUGIN_ROOT}/lib/memosctl.py" review --mode random --limit 5
# this day in past years
python3 "${CLAUDE_PLUGIN_ROOT}/lib/memosctl.py" review --mode onthisday
# by tag
python3 "${CLAUDE_PLUGIN_ROOT}/lib/memosctl.py" review --mode tag --tag "产品/灵感"
```

Present the returned `data.items` **gently**, not as a dump — surface them as an
invitation to reflect. Cite each memo's `id`. Then invite the user to jot one
reaction; if they do, you may save it as a new memo linked back to the original
via `/memos:add` (mention the source `id` in the new note).

If `env.status` is `NEEDS_INIT`/`NEEDS_RESTORE`, run `/memos:init` first.

Respond in the user's language.
