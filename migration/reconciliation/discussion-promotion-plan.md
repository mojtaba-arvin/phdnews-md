# Discussion promotion plan

**Status:** Reconciliation contract; no discussion records are promoted by this document.
**Canonical base inspected:** `ea6a76b412f5458179d6463dc5be063f197d4dbb`
**Pinned source repository:** `p1458/phdnews`
**Pinned source commit:** `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
**Pinned public Build commit:** `31e75b2f20d89b7b19db34a005246ea83cd8fae3`

## Verified inventory

The discussion draft manifest declares 45 unique status-page records. The corresponding build IR reports:

| Evidence | Count |
|---|---:|
| Unique discussion entries | 45 |
| Root topics | 31 |
| Replies | 14 |
| Direct-child observations | 14 |
| Nested-reply observations | 1 |
| Distinct root keys | 31 |
| Source payload processing errors | 0 |
| Shared discussion-container body | unavailable |

The 45 Markdown draft files are under `migration/intermediate/markdown-drafts/discussions/`. They are migration inputs, not canonical records. Existing files under `content/discussions/` are extraction outputs and must not be copied verbatim into the clean database.

## Canonical mapping rules

1. Use `discussion_entry:<permalink_key>` as the stable record ID. Do not claim that a Build permalink key is a WordPress comment primary key.
2. Map `comment_type=topic` to a root discussion entry and `comment_type=comment` to a reply. Preserve the source type as provenance.
3. Resolve `parent_id` and `thread_root_id` only from the manifest/IR permalink keys. Reject missing or cyclic parent chains.
4. Keep source comment counts as observed metadata. Do not infer missing child records from counts.
5. Preserve source date projections verbatim in `legacy`/provenance. Do not parse malformed weekday-bearing timestamps into fabricated ISO timestamps.
6. Keep `moderation_status=unknown` unless an authoritative moderation field is present in the pinned evidence.
7. Keep author identity as `not_exposed` or `unresolved` when no stable author identity is supplied. Display-name similarity is not an identity join.
8. The shared container key is `964e`, URI `/shared/964e/topics/`, title `بحث و تبادل نظر دکتری ۱۴۰۱ – ۱۴۰۲`, and observed comment count 45. Its body is explicitly unavailable in the pinned Build. Do not create a synthetic page/article or invent body text. Preserve this as a source-evidence exception until a canonical source-record contract exists.
9. Preserve discussion text in Markdown. HTML conversion must use an allowlist and report unsupported tags, dropped unsafe content, unresolved links, and semantic losses. Do not silently flatten unsupported constructs.
10. Promotion must be deterministic and idempotent, preserve curated canonical records, and validate the complete combined dataset before writing.

## Required implementation and verification

- Add discussion drafts to a deterministic promotion planner with dry-run, atomic apply, and byte-identical check modes.
- Add a dedicated Markdown conversion audit and machine-readable reconciliation report.
- Validate the exact 45-record inventory, unique IDs, root/reply counts, parent/root references, graph acyclicity, and canonical schema constraints.
- Ensure all referenced canonical entities exist. Until a typed source-record schema is introduced, retain the unavailable container locator as provenance/legacy metadata rather than a dangling `commented_on_id`.
- Test empty content, malformed frontmatter, missing parents, cycles, duplicate permalink keys, unsupported HTML, unresolved links, unknown author identity, and repeat-run idempotence.
- Run the full local test suite, clean-database promotion dry-run/apply/check, `make database-check`, and whitespace checks on the exact PR head.

## Explicitly out of scope

- Gatsby or any frontend/runtime implementation.
- Reconstructing the missing container body.
- Fabricating moderation, author identity, or source database IDs.
- Treating migration drafts as canonical before validation passes.
