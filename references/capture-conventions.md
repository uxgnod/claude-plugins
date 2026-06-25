# Capture conventions

How `memosctl add` turns raw text into a memo.

## Tags
- Inline `#tag` tokens are parsed out of the content into the `tags` frontmatter
  list. The `#tag` text is **left in the content** too (flomo-style), so it still
  renders inline.
- A tag runs from `#` to the next whitespace or `#`. Trailing punctuation
  (`. , ; : ! ?` and their CJK forms, closing brackets) is stripped.
- Hierarchy uses `/`: `#产品/灵感` → tag `产品/灵感`. Tag search matches the exact
  tag and any descendant (`产品/灵感/xxx`).
- Tags are de-duplicated, order preserved.

## source
- `cli` for captures via `/memos:add`. Reserved for future capture paths (e.g.
  `obsidian`, `import`).

## id and timestamps
- `id`: 6 hex chars, unique per memo.
- `created` / `updated`: local-timezone ISO 8601. `created` never changes.

## concepts (reserved)
- The `concepts` field is reserved for the v2 semantic layer. **Do not write it in
  v1.** No expansion/embedding happens on the capture path — capture stays a pure,
  zero-latency script path with no agent thinking.
