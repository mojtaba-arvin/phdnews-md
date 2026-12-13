# Full article Build-content extraction

## Coverage
- Article post route payloads: 33/33 fetched and parsed.
- JSON parse errors: 0.
- Unique source `permalinkKey` values: 33.
- Content characters: 277886 total; min 1872, median 7066, p90 14355, max 24193.
- Empty content strings: 0; missing/null content: 0.
- Unique tag URI references: 147; total article-tag references: 235.
- Articles with FAQ payload: 33; video payload: 33; subscription payload: 33.
- Media rendition counts by source group: `hs=132`, `vs=66`, `ss=132`.
- GraphQL post object field sets: 1; each record preserves its exact selected fields.

## Preserved source fields
The full `post` object is retained without dropping HTML or nested values. Observed field union:

`content, toc, sb, gn, fb, vo, seo, cc, uri, sl, pk, dt, ud, hm, jd, title, qt, it, vs, hs, ss, tags, usr`.

The raw JSON preserves content HTML, date aliases, SEO raw/schema/breadcrumb data, FAQ groups, optional video, subscription settings, table-of-contents data, image renditions, tags, and author profile projections. No render-time transformations are applied in this extraction.

## Identity and provenance
- `permalinkKey` (`pk`), slug (`sl`), URI, and Gatsby page-context ID are stored separately.
- Source and Build commit pins are stored on every record.
- Source payload path and full page context are retained.
- The 33 records correspond one-to-one with the 33 article/shared route pairs already reconciled; shared pages are not duplicated as separate articles.

## Limits
This is a Build-derived article IR snapshot, not a database extraction. The WordPress database ID, full author IDs, hidden/unselected GraphQL fields, and source DB constraints are not present in this Build projection. No final field disposition or canonical Markdown schema is asserted. The special `topics` discussion-container post is separate and remains DB-unverified.

Machine-readable records: `migration/intermediate/build-article-records.json`.


## Provisional Markdown projection

- 33/33 article records rendered into one Markdown draft per `permalinkKey`.
- All 33 generated files were compared byte-for-byte against the deterministic renderer output; mismatches: 0.
- The HTML body remains unchanged.
- All non-body GraphQL fields are preserved in `raw_non_body_projection_json`.
- Date aliases `dt`, `ud`, and `hm` remain separate projections; the exact source formatting arguments are documented in the semantic entity model and field map.
- Drafts remain under `migration/intermediate/markdown-drafts/articles/`; they are not yet canonical production content.

Renderer: `tools/migration/render_build_article_markdown.py`.
Unit tests: `tests/test_render_build_article_markdown.py` — 5 passed locally.
