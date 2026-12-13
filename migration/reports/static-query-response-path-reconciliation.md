# Static-query response-path reconciliation

## Evidence pins
- Source hooks: `p1458/phdnews` at `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Static-query Build payloads: `p1458/phdnews` at `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- All ten active static-query documents and their ten matching Build payloads were retrieved and parsed.
- All array elements in all ten payloads were inspected; see `static-query-exhaustive-array-reconciliation.md`.

## Final results

| Query | Hash | Expected paths | Present | Null / absent |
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
| **Total** | **10 hashes** | **116** | **116** | **0** |

## Correction to the initial sample-level report

The earlier 99/116 result inspected only the first available array element. That was insufficient and produced 17 false null/absent exceptions. Exhaustive traversal across all elements of every array resolved all 17: all 116 expected response paths are present in the pinned payloads. None should be classified as unavailable or excluded.

## Array-shape evidence

- 14 distinct array paths.
- 38 array instances.
- 304 array elements inspected.
- Zero empty arrays.
- 160 null values elsewhere in the payloads; none of the 116 selected paths resolves only to null/missing.
- Every object array path has one observed key-set shape across all its inspected items.

These observations apply only to the ten payloads at the pinned Build commit. They do not prove schema stability across other builds or the unavailable live database.

## Reconciliation rules

- GraphQL response aliases are used as JSON keys; original source field names remain separately recorded.
- Arrays are traversed exhaustively, not through only their first element.
- Missing, null, empty array, and present values remain distinct states.
- Operation-level path occurrences are not treated as globally unique field definitions.

## Remaining work

- Reconcile all 432 page-data documents, not only the ten static-query payloads.
- Inspect page-data array elements and shape variants.
- Assign final field dispositions only when source, Build and DB evidence support them.
- Complete database schema/rows, runtime behavior, IR generation, relationship ledger, canonical Markdown generation, content reconciliation and reverse validation.