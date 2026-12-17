# Discussion Markdown renderer validation

- Renderer: `tools/migration/render_build_discussion_markdown.py`
- Tests: `tests/test_render_build_discussion_markdown.py`
- Unit tests executed against the current renderer logic: **6 passed, 0 failed**.
- Pinned Build discussion entries: 45.
- Existing draft files found in the branch tree: 45.
- Drafts preserve the original HTML body and all selected non-body GraphQL fields in provenance-bearing JSON metadata.
- Duplicate or unsafe permalink keys are rejected.
- The renderer supports deterministic output, atomic writes and `--check` drift detection.

The six tests cover Unicode/HTML preservation, metadata preservation, no body duplication, deterministic output, unsafe key rejection and duplicate key rejection. GitHub Actions remain intentionally disabled; no CI workflow was enabled or bypassed.

Thread hierarchy validation and a deterministic thread index preserve all 45 status-to-root links, 14 unique parent links, 14 ordered child observations, one nested-reply projection, and 45 commented-on links to the special `964e` container. Eighteen roots have no replies; empty threads remain explicit. Author identity remains unavailable when the source projection is null. The complete Python `--check` invocation still requires a complete local checkout.
