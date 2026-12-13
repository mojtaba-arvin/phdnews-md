# GraphQL response-path reconciliation against pinned Build samples

## Evidence pins
- Legacy source: `p1458/phdnews`, commit `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews`, commit `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Page-data manifest: 432 JSON files; every manifest path and Git blob SHA was previously reconciled exactly (432/432).
- GraphQL inventory: 13 operations, 604 unique response paths across the operation documents.

## Reconciliation method
For each selected Build page, the page's `componentChunkName` was used to identify its Gatsby template and corresponding GraphQL operation. The comparison uses GraphQL **response paths** (aliases applied), not schema/source field names. Nested object selections are included. For arrays, the first available element is inspected; an empty array is classified separately instead of being treated as proof that the selected fields are unavailable.

Each expected path is assigned one sample-level outcome:
- `present`: the path exists in the selected page-data payload.
- `null_or_absent_field`: the path terminates at a null or absent field in this sample. This is not evidence that the field is absent from the schema or all records.
- `blocked_by_empty_array`: a parent array is empty in this sample, so child paths cannot be observed.

## Sample results

| Build family | Route | GraphQL operation | Expected paths | Present | Null/absent in sample | Blocked by empty array |
|---|---|---|---:|---:|---:|---:|
| Channel archive page | `/channels/phd-test/page/3/` | `GET_CAT_POSTS` | 84 | 73 | 11 | 0 |
| Hashtag index page | `/hashtags/سایت_انتخاب_رشته_دکتری_آزاد/` | `GET_TAG_INDEX` | 213 | 83 | 12 | 118 |
| Article page | `/shared/8f90/…/` | `GET_POST` | 149 | 72 | 15 | 62 |
| Status page | `/status/738649/` | `GET_STATUS` | 234 | 114 | 86 | 34 |
| Topics archive page | `/topics/page/5/` | `GET_TOPICS_PAGE` | 36 | 23 | 13 | 0 |

## Findings
- The response-path comparison must use aliases. For example, the `GET_POST` query returns `post.toc` from source field `tableOfContents`; the Build payload contains the response key `toc`.
- Empty arrays explain a substantial share of non-observed nested paths in the selected hashtag, article, and status examples. These paths must remain unresolved at corpus level until non-empty examples are checked.
- Null/absent fields are retained as sample observations only. They are not assigned `unavailable` or `excluded` dispositions.
- The sample coverage is intentionally representative, not exhaustive: five Build documents from a 432-document manifest. The remaining eight GraphQL operations and the full page-data corpus still require operation-family matching and reconciliation.
- Static query page-data (for example Gatsby `sq/d` files) and route metadata documents do not correspond one-to-one with the 13 page-template GraphQL operations; they require a separate static-query inventory.

## Explicitly not concluded
This report does not establish full GraphQL schema validity, full payload extraction, database field coverage, relationship integrity, or semantic field dispositions. It does not interpret nulls as data loss. No source content values are reproduced.