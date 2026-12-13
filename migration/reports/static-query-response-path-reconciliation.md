# Static-query response-path reconciliation

## Evidence pins
- Source hooks: `p1458/phdnews` at `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Static-query Build payloads: `p1458/phdnews` at `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- All ten active static-query documents were tokenized and parsed; their query response paths were compared with the matching `sq/d/{hash}.json` payload.

## Results

| Query | Hash | Expected paths | Present | Null/absent in sample |
|---|---:|---:|---:|---:|
| `FEATURED_NEWS` | `2032640373` | 5 | 5 | 0 |
| `PHDTESTNEWS_CAT_METADATA` | `2439822674` | 25 | 19 | 6 |
| `AZAD_NEWS` | `2539904899` | 5 | 5 | 0 |
| `TOPICS_METADATA` | `2624866240` | 29 | 18 | 11 |
| `LATEST_NEWS` | `2688450496` | 5 | 5 | 0 |
| `HOME_METADATA` | `2976903261` | 12 | 12 | 0 |
| `PHD_1401` | `3015865760` | 5 | 5 | 0 |
| `PHD_1402` | `3098110893` | 5 | 5 | 0 |
| `SITE_METADATA` | `575076546` | 20 | 20 | 0 |
| `PHD_WE` | `913765824` | 5 | 5 | 0 |
| **Total** | **10 hashes** | **116** | **99** | **17** |

## Reconciliation rules
- GraphQL response aliases are used as the JSON keys.
- Null/absent observations are retained as sample-level exceptions; they are not classified as unavailable or excluded.
- Arrays are traversed through the first available element to derive structural path patterns. This validates a representative item shape, not every record in the array.
- The 116 paths are operation-level path occurrences deduplicated within each query, not 116 distinct global field definitions.

## Interpretation
All ten active static-query operations have matching Build payloads and parse without parser errors. Ninety-nine expected paths were observed. Seventeen were null/absent in the inspected payload and require source/query context before any disposition is assigned. This reconciles the static-query layer separately from the 13 page-template GraphQL operations; the two inventories must remain distinct in the IR because their provenance and consumption differ.

## Remaining work
- Inspect all array elements or establish shape invariants for the static-query payloads.
- Trace each hook's import/use call sites to the components and route families that consume it.
- Reconcile the 17 null/absent paths against source semantics and other Build documents.
- Merge static-query and page-template paths into a provenance-preserving field ledger without conflating aliases with original schema field names.
- Full 432-document extraction, database schema/rows, runtime behavior, IR generation, relationship ledger, and canonical Markdown generation remain incomplete.