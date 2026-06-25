---
description: Quick-capture a memo (flomo-style speed path). Usage: /memos:add <text> #tag
argument-hint: <text> #tag
---

The user's capture text is: `$ARGUMENTS`

This is the **speed path** — do NOT think, summarize, rewrite, or expand. Just store it:

Run the capture, passing the text as a single argument. Because the text may contain
`#` (which the shell treats as a comment) or quotes, prefer piping via stdin:

```bash
printf '%s' '$ARGUMENTS' | python3 "${CLAUDE_PLUGIN_ROOT}/lib/memosctl.py" add --stdin
```

Then read the JSON envelope and give **one** short, warm acknowledgement built from
`data` — e.g. "Saved · #产品/灵感 · 7th today". Cite the `id` only if asked. Nothing more.

If `env.status` is `NEEDS_INIT` or `NEEDS_RESTORE`, the data home isn't set up yet —
run `/memos:init` first (see `${CLAUDE_PLUGIN_ROOT}/references/preflight.md`), then retry.

Respond in the user's language.
