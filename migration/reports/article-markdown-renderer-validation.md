# Provisional article Markdown renderer validation

- Renderer: `tools/migration/render_build_article_markdown.py`.
- Tests: `tests/test_render_build_article_markdown.py`.
- Local unit tests: 5 passed.
  - preserves raw HTML and nested source fields
  - deterministic output
  - rejects duplicate permalink keys
  - rejects unsafe permalink keys
  - check mode detects drift and verifies exact output after rendering
- Actual Build records: 33.
- Provisional Markdown drafts: 33.
- Byte-for-byte comparison against deterministic renderer output: 33/33 matched.
- Content body character counts use Unicode code points and are recorded separately.
- No CI workflow was enabled or modified; GitHub Actions remain intentionally disabled by the repository owner.
