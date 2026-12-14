# GraphQL response paths against the full pinned page-data corpus

## Pinned evidence
- Gatsby source: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build: `p1458/phdnews@31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- All page-data JSON files: 432 (421 route payloads, 10 static-query payloads, 1 app-data document)
- Exact source manifest reconciliation: 432/432 paths and Git blob SHAs.

## 1. Template GraphQL paths vs. all route page-data documents

The existing expanded inventory contains 13 template operations and 604 unique response paths. The 421 route page-data documents were structurally parsed with zero JSON errors and aggregated into 138 object-shape paths and 25 array-shape paths.

| Path state | Unique paths | Interpretation |
|---|---:|---|
| Present in the pinned route Build corpus | 577 | At least one route payload exposes the response path |
| Blocked by a null parent | 19 | Parent object is null in the observed corpus; nested child cannot be observed |
| Blocked by an empty array | 8 | Ancestor array has no elements in the observed corpus |
| Unaccounted for | 0 | No observed key/path or explicit null/empty ancestor |

No path was silently marked unavailable because it was not present in one representative sample. The 19 null-parent paths and 8 empty-array paths remain explicit observations, not schema-wide absence claims.

## 2. Pagination-only operations

The following operations have no matching route family in this pinned Build:
- `GET_CAT_REPLIES`
- `GET_TAG_REPLIES`
- `GET_TAG_TOPICS`

Their 298 ledger rows remain `no_matching_route_family`. Source route-generation analysis identifies these as pagination-only templates; absence in this Build does not mean the templates or queries are dead. See `migration/reports/graphql-template-route-generation-reconciliation.md`.

## 3. Static-query payloads

The ten active static-query payloads were reconciled separately:
- 116/116 response-path occurrences present after exhaustive traversal.
- 304 array elements inspected across 14 array paths and 38 array instances.
- Zero empty arrays and zero null/absent selected paths.

See `migration/reports/static-query-exhaustive-array-reconciliation.md` and `migration/reports/static-query-hash-source-reconciliation.md`.

## 4. Full 432-document coverage

| Corpus slice | Documents | Evidence |
|---|---:|---|
| Route page-data | 421 | 25-batch aggregate; zero parse errors; exact route path coverage |
| Static-query payloads | 10 | All active query hashes matched to source hooks and payloads; all 116 paths reconciled |
| App-data | 1 | Included in 432-file structural scan; not a template GraphQL response |
| **Total** | **432** | Exact path and Git blob SHA reconciliation |

## 5. Ledger update

The enriched ledger now has 1719 rows, 0 unmapped rows, and these sample/corpus states:

- `present_in_build_corpus`: 1252
- `blocked_by_null_parent`: 41
- `blocked_by_empty_array`: 12
- `no_matching_route_family`: 298
- `all_elements_inspected`: 116

The 298 rows for the three pagination-only operations intentionally remain `no_matching_route_family`. The 116 static-query rows remain `all_elements_inspected`.

## Limits
- This is response-path and structural-shape reconciliation, not proof of live GraphQL schema nullability or WordPress database columns/FKs.
- The route corpus aggregation proves presence somewhere in the pinned route corpus, not that every path occurs in every route.
- The 604-path inventory must be regenerated and compared using the committed parser under #11; this report uses the existing pinned expanded-path artifact.
- The unavailable database export and runtime behavior remain separate reconciliation gates.
