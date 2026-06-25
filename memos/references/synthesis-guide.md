# Synthesis guide — reasoning rules for ask / review / insight

The script does the deterministic work (recall, filtering, selection). You do the
judgment. Keep these rules:

1. **Never dump the whole library into context.** Reason only over the candidates
   the script returns (`data.candidates` / `data.items`). They are already the
   top-K recall.
2. **Cite memo `id`s.** Every claim grounded in a memo should reference its `id` so
   the user can trace it back.
3. **Be honest about thin recall.** If the candidates don't support an answer, say
   so and suggest a narrower query or a specific `#tag` — don't fabricate.
4. **Large libraries: map-reduce.** When a topic spans many memos, summarize in
   batches (map), then combine the partial summaries (reduce). Request more
   candidates with `--limit` if needed, but still avoid loading everything at once.
5. **Match the user's intent and tone.** `ask` is for grounded answers; `review` is
   a gentle invitation to reflect, not a report.

Respond in the user's language.
