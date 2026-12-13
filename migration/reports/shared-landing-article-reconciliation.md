# Shared landing page full-payload reconciliation

## Source and query

- Gatsby source: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews@31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Template: `gatsby-site/src/templates/shared.js`.
- Operation: `GET_SHARED`.
- The query selects the article `PostSummaryFields`/SEO projection and top-level comments with nested replies using `CommentFields`.

## Exact extraction

- Shared landing manifest paths: 33.
- Full payloads fetched and parsed: 33/33.
- Unique article permalink keys: 33.
- Missing article entities: 0.
- Full article IR matches on all overlapping shared-summary fields: 33/33, with zero field mismatches.
- `allComments.comments` count: 0 on all 33 pages; no article comment or nested-reply records are present in these Build projections.

The six batch files preserve the full `result` object, including post summary, SEO, page context and empty comment collection. The article IR now includes each full shared landing projection and its exact source path alongside the full nested post payload.

## Cross-source discussion interpretation

All 45 discussion status records point to the special `topics` post (key `964e`), not to any of the 33 article posts. The 33 shared landing pages independently show zero comments. This is consistent with the observed relationship ledger and does not imply there are no unindexed comments in the inaccessible database.

## Outputs

- `migration/reports/shared-landing-content-batches/batch-001.json` … `batch-006.json`: all 33 complete shared landing payloads.
- `migration/intermediate/build-article-records.json`: enriched with shared landing projection per article.
- `migration/reports/shared-landing-article-reconciliation.json`: exact path, entity and field-match summary.

## Remaining work

Database/schema access, stable author IDs, taxonomy database IDs, final semantic dispositions, full asset/runtime inventory, remaining source behavior reconciliation and reverse validation remain open.
