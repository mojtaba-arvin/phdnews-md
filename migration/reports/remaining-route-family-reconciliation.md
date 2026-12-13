# Remaining route-family Build reconciliation

## Pinned evidence

- Gatsby source: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews@31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Route manifest: `migration/manifests/route-page-data-paths.json` (421 paths).

## Topics archive

The eight `topics` archive payloads were fetched and parsed with zero errors:

| Page | Offset | Topics | Total pages |
|---:|---:|---:|---:|
| 1 | 0 | 4 | 8 |
| 2 | 4 | 4 | 8 |
| 3 | 8 | 4 | 8 |
| 4 | 12 | 4 | 8 |
| 5 | 16 | 4 | 8 |
| 6 | 20 | 4 | 8 |
| 7 | 24 | 4 | 8 |
| 8 | 28 | 3 | 8 |
| **Total** | | **31** | |

- 31 topic observations have 31 unique `permalinkKey` values.
- All 31 resolve to the 31 root-topic entities in the discussion IR.
- Every non-`co` field in the archive's `CommentFields` projection matches the corresponding full status-route projection exactly.
- The only query-shape difference is `co`: the archive query selects `pk` and `slug`; the status template also selects the richer PostSummaryFields/SEO projection.
- Pagination contexts, ordering, offsets, next/previous paths and total pages are preserved.

## Homepage projection

The home page payload is preserved at `migration/reports/remaining-route-payloads.json`:
- 3 article summary projections: `9bbe`, `93cf`, `bef4`. All 3 match their full article Build IR records on every overlapping selected field.
- 2 topic projections: `738649`, `cc3795`. Both match the discussion IR.
- Route context: `postsPerPage=3`, `topicsPerPage=4`, `repliesPerPage=4`, with next page `/page/2/`.
- The source `GET_POSTS` homepage query explicitly limits topics to 2, despite `topicsPerPage=4` being present in page context. Preserve this distinction; do not infer a 4-topic homepage projection.

## Fallback routes

The 404, 404.html and offline app-shell fallback page-data payloads were fetched and parsed. Their `data` objects are empty; no content entities are inferred from them.
- `src/pages/404.js` renders the Persian not-found message and home link, using `useSiteMetadata`; it has no active GraphQL page query.
- `404.html` is a generated fallback route artifact.
- `offline-plugin-app-shell-fallback` is the Gatsby offline plugin shell route, not a content entity.

## Outputs

- `migration/reports/topic-archive-content-batches/batch-001.json` and `batch-002.json`: all eight raw topic archive payloads.
- `migration/intermediate/build-topic-archive-records.json`: 31 full topic projections and eight page contexts.
- `migration/intermediate/topic-archive-entity-index.csv`: one row per root topic.
- `migration/intermediate/topic-archive-page-index.csv`: exact pagination ledger.
- `migration/reports/remaining-route-payloads.json`: homepage and three fallback payloads.
- `migration/reports/homepage-projection-reconciliation.json`: 3/3 article and 2/2 topic projection matches.
- `migration/intermediate/build-discussion-records.json`: enriched with all 31 topic-archive observations.

## Coverage boundary

These 12 payloads close the remaining route families in the 421-path page-data manifest. This does not imply all source semantics or all raw bytes from the other 409 payloads are fully represented: the shared-landing page family still needs full raw-payload preservation and nested comment reconciliation. Database/schema, assets/runtime, final field dispositions and reverse validation remain open.
