# Discussion Markdown renderer validation

- Renderer: `tools/migration/render_build_discussion_markdown.py`
- Tests: `tests/test_render_build_discussion_markdown.py`
- Existing renderer unit tests: **6 passed, 0 failed** in the previously recorded focused run.
- New hierarchy/index contract tests: **5 passed** in an isolated Python harness using the committed validation/index logic.
- Pinned Build discussion entries: **45**.
- Discussion Markdown drafts: **45/45 byte-for-byte matched** the current deterministic renderer after removing an unpinned legacy `gatsby_context_id` field from five stale drafts.
- Thread index: `migration/intermediate/relationships/discussion-thread-index.json`; it retains all 150 observed projection/source-path references.
- Verified hierarchy: 31 roots, 14 replies, one nested reply, 18 empty threads, 45 status-to-root links, 45 commented-on links to the special `964e` container.
- Parent and root keys agree across status and allComments projections; reply ordering follows the source child-array order.
- Missing body and author projections remain explicit; author display names are not used as identity keys.
- Duplicate or unsafe permalink keys, missing endpoints, conflicting parents, malformed commented-on targets, and parent cycles are rejected.
- `discussion-render-check` runs the renderer's `--check` mode, including the thread index.

GitHub Actions remain intentionally disabled. The complete Python `--check` command and full repository unittest suite still require execution in a complete local checkout.
