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

The renderer's full-repository `--check` mode has not yet been executed against a local checkout in this run. The 45 draft paths were independently counted from the Git tree.
