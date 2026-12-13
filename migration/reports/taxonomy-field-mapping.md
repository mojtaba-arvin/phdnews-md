# Taxonomy field semantics and render-contract mapping

## Scope and pinned evidence
- Gatsby source: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Build taxonomy index: 268 entities (13 categories, 255 hashtags) from 298 route payloads.
- Full taxonomy entity raw projections are preserved in `migration/intermediate/build-taxonomy-entity-index.csv`.

## Source field coverage and nullability

All 12 selected top-level fields occur on all 268 taxonomy entities. The source projection is consistent between categories and hashtags; the entity types remain distinct.

| Field / nested family | Observed coverage |
|---|---:|
| `description` | 46 strings, 222 null |
| `count` | 159 numbers, 109 null |
| `topicCount`, `replyCount`, `totalUsed` | 268 numeric values each |
| `subscription.st` | 8 non-empty, 260 null |
| `pageShortTitle.shortTitle` | 6 non-empty, 262 null |
| FAQ groups | 46 terms, 92 items; 222 terms null |
| FAQ `addToBody` | null on all 92 items |
| FAQ question and answer HTML | non-null on all 92 items |
| SEO schema raw JSON | 268 strings, 268 parse successfully |
| SEO breadcrumbs | 268 arrays, 536 breadcrumb items |
| SEO meta / OG descriptions | 222 empty strings each |
| SEO Twitter title / description | empty strings on all 268 |
| OG / Twitter image objects | null on all 268 terms |

Null and empty-string states are preserved as observed. The two nullable count/description fields are not coerced to zero or empty text.

## Field mapping
- `migration/mappings/taxonomy-build-field-map.csv`: 395 source-field occurrences with canonical entity/field, disposition, evidence path, source file, operation, confidence and DB identity status.
- The enriched 1,719-row GraphQL ledger now has 395 taxonomy-related rows mapped; the other 1,324 rows remain unresolved. This does not claim global field disposition completion.
- Dispositions in the taxonomy slice: 280 direct, 79 retained_raw, 36 unavailable, zero unmapped.
- The 36 unavailable nested image fields are selected in GraphQL but their parent OG/Twitter image objects are null for every one of the 268 Build term entities.
- URI is a Build locator only. No stable WordPress taxonomy database identifier is exposed in the pinned projections.

## Render-time behavior separated from source fields
`migration/mappings/taxonomy-render-derived-field-map.csv` records 13 rules proved by `core/term-data.js`, `components/term-index.js` and `components/term-entry.js`:
- page-specific archive path, title, meta description and canonical URL;
- short-title fallback to taxonomy name;
- breadcrumb and JSON-LD mutation on pagination;
- FAQPage schema generated from FAQ content on page 1;
- four RSS links generated from site metadata and term fields;
- page totals and tab visibility computed from source aggregates/presence;
- taxonomy entry links and subscription title propagation.

Source values are never overwritten by these render-time values. The new system must keep source and derived projections separately reproducible.

## Database boundary
The field map is evidence-complete for the Build-visible taxonomy projection, not for the underlying WordPress database. Primary keys, database IDs, taxonomy term-taxonomy IDs, FK constraints, exact nullability/defaults and the meaning of `totalUsed` still require a pinned database/schema source.
