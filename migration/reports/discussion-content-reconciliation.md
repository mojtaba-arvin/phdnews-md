# Discussion Build content extraction and Markdown reconciliation

## Pinned sources

- Gatsby source: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews@31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Source query: `gatsby-site/src/templates/status.js`, operation `GET_STATUS`.
- Field fragment: `gatsby-site/src/templates/index.js`, `CommentFields on WpComment`.
- Page generation: `gatsby-site/utils/create-comments.js`, `create-posts.js`, `create-topics.js`.

## Exact extraction coverage

| Check | Result |
|---|---:|
| Status payload paths in pinned manifest | 45 |
| Full status payloads fetched and parsed | 45 |
| Fetch/JSON errors | 0 |
| Unique status entries | 45 |
| Root topics | 31 |
| Replies | 14 |
| Content-bearing entities | 45 / 45 |
| Total discussion HTML characters | 8554 |
| Provisional Markdown files | 45 / 45 |

Each raw page payload is preserved under `migration/reports/discussion-content-batches/` in nine batches. The normalized IR retains every source observation and projection path, not only the selected canonical projection.

## Relationship reconciliation

- All 14 non-root entries have a non-null parent permalink key and resolve to an entity in this 45-entry set.
- Every entry has a thread root from the route context; root topics resolve to themselves and replies resolve to their root.
- All 45 entries point to the same commented-on WordPress post: key `964e`, slug `topics`, URI `/shared/964e/topics/`.
- Root and reply body content is preserved in its own Markdown file.
- The nested child/reply projections are preserved as observations. The same 14 reply records are repeated in status-page `allComments` projections; the extra nested projection is retained without creating a duplicate entity.

## Projection variants, not data conflicts

The 31 apparent `co` differences are expected query-shape differences: the status query returns the full PostSummaryFields/SEO projection, while the root-topic lookup returns only `co.node.permalinkKey`. They all identify key `964e`. No scalar non-null identity/content conflicts were found after classifying this intentional partial projection.

## Special discussion-container post: key 964e

The Build exposes title, URI, dates, author/profile, SEO and comment count (45) through the `commentedOn` projection. It does **not** expose the post body. Attempts to locate the expected shared Build page-data paths returned 404, and the pinned `create-posts.js` query explicitly filters out slug `topics`; therefore neither individual-post nor shared-page generation emits a page for this container. Do not fabricate an empty body or infer it from SEO. Preserve the observed container metadata and record `content_state=unavailable_in_pinned_build` until a DB dump or another authoritative source is supplied.

## Field mapping boundary

The accompanying comment field map covers every field selected by `CommentFields`, plus parent, commented-on, topic-root and child/reply projections. All source values are preserved. These are candidate Build mappings only; database IDs, foreign keys, author identities and final canonical field dispositions remain unresolved without the database/schema.

## Outputs

- `migration/reports/discussion-content-batches/batch-001.json` … `batch-009.json`: all 45 complete status query payloads.
- `migration/intermediate/build-discussion-records.json`: provenance-preserving normalized records and relationships.
- `migration/intermediate/markdown-drafts/discussions/{permalinkKey}.md`: 45 provisional drafts.
- `migration/intermediate/discussion-markdown-draft-manifest.json`: draft inventory.
- `migration/mappings/discussion-build-field-map.csv`: source-to-provisional field mapping.
- `migration/mappings/build-discussion-relationship-ledger.csv`: parent, thread-root, commented-on and hashtag locator relationships.
- `migration/intermediate/discussion-entity-index.csv`: one row per discussion entry.

## Remaining work

Database/schema reconciliation, stable author IDs, special container body retrieval, taxonomy URI-to-database-ID mapping, all nested field dispositions, assets/runtime inventory, remaining page families, complete canonical schema, full Markdown database generation and reverse rendering validation remain open.
