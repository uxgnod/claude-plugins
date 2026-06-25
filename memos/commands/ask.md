---
description: Find and answer from your memos. Usage: /memos:ask <question or #tag>
argument-hint: <question or #tag>
---

Run:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/memosctl.py" ask "$ARGUMENTS"
```

The script returns the top-K recalled candidates in `data.candidates` (each with
`id`, `created`, `tags`, `excerpt`). **Only reason over these candidates — never
cat the whole library.** Answer the user's question grounded in them, and cite the
memo `id`(s) you used. If the candidates are too thin to answer, say so plainly and
suggest a narrower query or a `#tag`.

See `${CLAUDE_PLUGIN_ROOT}/references/synthesis-guide.md` for the reasoning rules.
If `env.status` is `NEEDS_INIT`/`NEEDS_RESTORE`, run `/memos:init` first.

Respond in the user's language.
