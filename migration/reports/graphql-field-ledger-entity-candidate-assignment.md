# GraphQL field ledger: source-evidence entity candidates

## Result

The enriched ledger contains all 1,719 path occurrences from the existing provenance ledger. Every row now has:
- the original source kind, operation, query hash, source file, response path, source field path and alias;
- a source-evidence entity candidate;
- a field-family classification;
- a short mapping-evidence rule;
- `semantic_status=source_candidate_only`.

No source path or alias was collapsed, and the original ledger remains unchanged.

## Entity-candidate counts

| Entity candidate | Rows |
|---|---:|
| `discussion_entry` | 475 |
| `seo_metadata` | 300 |
| `author` | 204 |
| `article` | 162 |
| `taxonomy_reference` | 132 |
| `media_rendition` | 122 |
| `relationship` | 147 |
| `category` | 45 |
| `hashtag` | 39 |
| `query_connection` | 25 |
| `site_configuration` | 21 |
| `subscription_settings` | 24 |
| `faq_content` | 16 |
| `topic_configuration` | 7 |
| **Total** | **1,719** |

## Field-family counts

| Field family | Rows |
|---|---:|
| `source_field` | 275 |
| `content_or_locator` | 271 |
| `author_profile` | 266 |
| `media` | 258 |
| `seo` | 196 |
| `aggregate` | 132 |
| `temporal` | 105 |
| `identity` | 58 |
| `taxonomy_relation` | 62 |
| `relationship` | 55 |
| `subscription` | 24 |
| `faq` | 17 |
| **Total** | **1,719** |

## Assignment rules

- Template root families use their actual GraphQL source types and connection node selections: `WpPost`, `WpComment`, `WpCategory`, and `WpTag`.
- `pq.posts`, `post`, and `commentedOn.node` are mapped to article candidates.
- `tp.topics`, `tp.nodes`, `rp.replies`, `status`, `topic`, and `allComments.comments` are mapped to discussion-entry candidates.
- `cat` and `tag` remain distinct category and hashtag candidates.
- Nested author, SEO, FAQ, subscription, media, taxonomy and explicit relation paths are assigned to their own value-object/relation families.
- Static query roots are distinguished from the records returned by their connection nodes. Site/home roots remain configuration; topic metadata remains presentation configuration; post collections map to article candidates; category metadata maps to category.
- Connection envelopes and pagination metadata are not treated as persisted entities.

## Validation

- Input ledger rows: 1,719.
- Enriched ledger rows: 1,719.
- Rows with an entity candidate: 1,719.
- Rows without an entity candidate after correction: 0.
- Rows with a semantic final disposition: 0 by design.
- Original path and source-field columns are preserved byte-for-byte as CSV values.

## Important distinction

An entity candidate is not a final canonical schema assignment. In particular:
- Database IDs, Gatsby IDs and permalink keys remain distinct.
- Category/hashtag membership and discussion parent links need database FK evidence.
- Nullability, defaults, uniqueness, and aggregate semantics cannot be established from GraphQL selections alone.
- `direct`, `transformed`, `derived`, `retained_raw`, `excluded`, and `unavailable` dispositions are not inferred by this classification.
- The 432 page-data documents have exact manifest path/blob identity, but exhaustive payload/array-shape reconciliation is still incomplete.

## Files

- `migration/mappings/graphql-field-path-ledger.csv`: original provenance ledger.
- `migration/mappings/graphql-field-path-ledger.enriched.csv`: additive source-evidence entity and field-family columns.
- `migration/mappings/semantic-entity-field-model.md`: entity candidates, relationship candidates, identity invariants and transformation rules.