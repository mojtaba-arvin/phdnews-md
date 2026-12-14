# GraphQL response-path reconciliation against pinned Build samples

## Evidence pins
- Legacy source: `p1458/phdnews`, commit `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews`, commit `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Page-data manifest: 432 JSON files; every manifest path and Git blob SHA was reconciled exactly (432/432).
- GraphQL inventory: 13 operations and 604 unique response paths.

## Reconciliation method
Each selected Build document was matched to its operation using `componentChunkName`. Comparisons use GraphQL response paths (aliases applied), not original schema field names. Nested object selections are included. For arrays, the first available element is inspected; empty arrays are classified separately.

Sample outcomes:
- `present`: response path exists in the sample payload.
- `null_or_absent_field`: the path ends at a null or absent field in this sample. This does not prove schema-wide absence.
- `blocked_by_empty_array`: an ancestor array is empty, so nested paths cannot be observed in this sample.

## Ten operation samples

| Build family | Route | Operation | Expected paths | Present | Null/absent | Empty-array blocked |
|---|---|---|---:|---:|---:|---:|
| Home | `/` | `GET_POSTS` | 90 | 71 | 19 | 0 |
| Channel index | `/channels/azad-university-phdtest/` | `GET_CAT_INDEX` | 213 | 84 | 11 | 118 |
| Channel posts | `/channels/phd-test/page/3/` | `GET_CAT_POSTS` | 84 | 73 | 11 | 0 |
| Channel topics | `/channels/english-language-test/topics/page/2/` | `GET_CAT_TOPICS` | 66 | 47 | 19 | 0 |
| Hashtag index | `/hashtags/سایت_انتخاب_رشته_دکتری_آزاد/` | `GET_TAG_INDEX` | 213 | 83 | 12 | 118 |
| Hashtag posts | `/hashtags/انتخاب_رشته_دکتری_دانشگاه_آزاد_1401/page/2/` | `GET_TAG_POSTS` | 84 | 73 | 11 | 0 |
| Article | `/shared/8f90/…/` | `GET_POST` | 149 | 72 | 15 | 62 |
| Shared route | `/shared/1982/` | `GET_SHARED` | 136 | 53 | 21 | 62 |
| Status | `/status/738649/` | `GET_STATUS` | 234 | 114 | 86 | 34 |
| Topics archive | `/topics/page/5/` | `GET_TOPICS_PAGE` | 36 | 23 | 13 | 0 |

## Operations without a matching route family in the pinned Build manifest
The complete 432-path manifest contains no route path segment for:
- `GET_CAT_REPLIES` — no `channels/*/replies/*` page-data route.
- `GET_TAG_REPLIES` — no `hashtags/*/replies/*` page-data route.
- `GET_TAG_TOPICS` — no `hashtags/*/topics/*` page-data route.

This is a Build-manifest observation only. It does not prove the templates are unused, that the underlying data is empty, or that those routes were never available in another Build.

## Findings and constraints
- Alias-aware comparison is required. For example, `GET_POST` returns `post.toc` from source field `tableOfContents`; the Build JSON contains the response key `toc`.
- Empty arrays explain many non-observed nested paths in category, article, shared, and status examples. Those paths remain unresolved at corpus level.
- Null/absent fields are observations, not `unavailable` or `excluded` dispositions.
- Ten of thirteen operations now have a representative Build sample. The three operations above lack matching route families in this pinned Build manifest.
- Static-query JSON under `sq/d`, route metadata, and the remaining 432-document payload corpus require their own extraction/reconciliation. They are not interchangeable with template query responses.

## Explicitly not concluded
This report does not establish full GraphQL schema validity, full payload extraction, database field coverage, relationship integrity, or semantic field dispositions. It does not interpret nulls as data loss. No article bodies, user details, or other payload values are reproduced.

## Superseded by full-corpus reconciliation

This document records the earlier ten-operation sample inspection only. The full structural comparison now covers all 421 route page-data documents, all 10 static-query payloads, and the 1 app-data document (432 total). See `migration/reports/graphql-page-data-full-corpus-reconciliation.md` for the path-by-path aggregate classification. The 298 ledger rows for three pagination-only operations remain explicitly `no_matching_route_family`; they are not treated as missing fields or dead queries.
