# Exhaustive static-query Build payload and array-shape reconciliation

## Pinned evidence

- Legacy Gatsby source: `p1458/phdnews` at `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews` at `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Ten active static-query payloads under `gatsby-site/public/page-data/sq/d/{hash}.json`.
- Expected response paths were taken from the 116 static-query rows in the provenance ledger.

## Path reconciliation

| Query | Hash | Expected paths | Present after exhaustive traversal | Null / absent |
|---|---:|---:|---:|---:|
| `FEATURED_NEWS` | `2032640373` | 5 | 5 | 0 |
| `PHDTESTNEWS_CAT_METADATA` | `2439822674` | 25 | 25 | 0 |
| `AZAD_NEWS` | `2539904899` | 5 | 5 | 0 |
| `TOPICS_METADATA` | `2624866240` | 29 | 29 | 0 |
| `LATEST_NEWS` | `2688450496` | 5 | 5 | 0 |
| `HOME_METADATA` | `2976903261` | 12 | 12 | 0 |
| `PHD_1401` | `3015865760` | 5 | 5 | 0 |
| `PHD_1402` | `3098110893` | 5 | 5 | 0 |
| `SITE_METADATA` | `575076546` | 20 | 20 | 0 |
| `PHD_WE` | `913765824` | 5 | 5 | 0 |
| **Total** | **10** | **116** | **116** | **0** |

The earlier 17 null/absent observations were artifacts of inspecting only the first element of arrays. Exhaustive traversal of every array element found all 116 expected response paths. Those 17 exceptions are therefore resolved for these ten pinned payloads; they must not be assigned `unavailable` or `excluded`.

## Exhaustive array-shape inspection

| Metric | Result |
|---|---:|
| Payloads parsed | 10/10 |
| Distinct array paths | 14 |
| Array instances | 38 |
| Array elements inspected | 304 |
| Empty arrays | 0 |
| Null values anywhere in payloads | 160 |
| Array paths with more than one object-key shape | 0 |

All 304 array elements were inspected. Every object array at a given path had a consistent key set within that path. This is a shape observation for the pinned Build payloads only; it does not prove that future builds or the unavailable live database have identical shapes. Null values exist elsewhere in the payloads, but none of the 116 selected response paths resolves only to null or missing values.

## Observed array families

- Five post-list query payloads contain article arrays and nested hashtag/tag arrays.
- The six post-collection arrays inspected (featured, latest, Azad, PhD 1401, PhD 1402 and PWE) contain 30 article objects total; their article object key sets are consistent across these payloads.
- Nested tag arrays contain 269 tag objects across the six post-collection payloads; each `tags.nodes` path has a single observed object-key shape.
- `TOPICS_METADATA` contains three FAQ-group entries with the same object-key shape.
- `PHDTESTNEWS_CAT_METADATA` contains two breadcrumb entries with the same object-key shape.

## Ledger update

The 116 static-query rows in `migration/mappings/graphql-field-path-ledger.enriched.csv` now have:
- `sample_status=all_elements_inspected`
- `mapping_status=present_in_pinned_build_payload`

No final semantic disposition is inferred. The source-evidence entity candidate and field-family columns remain unchanged.

## Remaining scope

This closes the 10 static-query payload path and array-shape check only. It does not complete extraction/reconciliation of the other 432 page-data documents, database schema/rows, runtime behavior, field dispositions, the full IR, relationship integrity, or Markdown generation.