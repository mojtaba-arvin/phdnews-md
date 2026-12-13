# Build-evidence category and hashtag entity/membership reconciliation

## Pinned evidence and exact coverage

- Source: `p1458/phdnews` at `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews` at `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Manifest: `migration/manifests/taxonomy-route-payload-paths.json`.
- Extraction: 18 batches.

| Route family | Payloads |
|---|---:|
| Category index | 13 |
| Category post pagination | 14 |
| Category topic pagination | 3 |
| Hashtag index | 255 |
| Hashtag post pagination | 13 |
| **Total** | **298** |

Exact path-set validation: 298 expected, 298 processed, 298 unique; zero duplicates, missing paths, unexpected paths, or JSON parse errors.

## Taxonomy entity index

- 13 unique category entities.
- 255 unique hashtag entities.
- 268 unique taxonomy entities total.
- 298 route observations across those terms.
- Zero conflicting non-null term-field values across repeated pagination projections.

The Build GraphQL projection does not expose a stable database ID for these category/tag roots. The index uses `(term_type, uri)` as the Build-evidence locator and preserves the raw `sl` slug separately. This is not a claim that URI is the WordPress primary key.

The complete term object is preserved in `term_raw_json`, including SEO, FAQ, subscription and presentation configuration fields. Query aliases are mapped to source field names by the provenance ledger:

| Response alias | Original source field |
|---|---|
| `sl` | `slug` |
| `des` | `description` |
| `tn` | `name` |
| `pc` | `count` |
| `tc` | `topicCount` |
| `rc` | `replyCount` |
| `tu` | `totalUsed` |

Both category and hashtag pages expose these count aliases through their corresponding GraphQL source fields. No count is recomputed.

## Membership observations and deduplicated edges

The 298 route payloads yielded:

| Relation | Unique edges |
|---|---:|
| Taxonomy term → article (`has_article`) | 298 |
| Taxonomy term → discussion topic (`has_topic`) | 149 |
| Taxonomy term → discussion reply (`has_reply`) | 9 |
| Article → hashtag (`tag_reference`) | 235 |
| **Total** | **691** |

Unique targets:
- 33 article permalink keys.
- 31 root discussion keys and 3 reply keys (34 discussion keys total).
- 147 distinct hashtag URI locators referenced by the post projections.

The 235 article-to-hashtag edges independently match the 235 article tag-reference edges already extracted from the paired article/shared page payloads. This is a useful cross-projection reconciliation: the archive and article route projections agree on the article taxonomy memberships represented in both.

## Interpretation and constraints

1. Category and hashtag remain distinct taxonomy types; their URI prefixes and GraphQL source types are preserved.
2. Pagination pages repeat the same term object. Overlapping non-null fields agree across all 298 route observations.
3. `pc`, `tc`, `rc`, and `tu` are source-provided aggregates. They are retained as source values, not recomputed from the Build membership lists.
4. `ps`, `fb`, `seo`, and `sb` are retained in the raw term projection; they must not be discarded as presentation-only noise.
5. The 147 hashtag URI locators referenced by post projections are not proof of database FK identity. Do not join taxonomy records by display name.
6. Discussion topic/reply membership is based on the Build GraphQL projection; database parent/FK constraints remain unverified.

## Machine-readable outputs

- `migration/intermediate/build-taxonomy-entity-index.csv`: 268 unique category/hashtag entities with raw term projections and all route provenance.
- `migration/mappings/build-taxonomy-membership-ledger.csv`: 691 deduplicated membership/reference edges with observation counts and source paths.
- `migration/reports/taxonomy-route-observations.csv`: all 298 route observations and pagination context.
- `migration/reports/taxonomy-batches/batch-001.json` … `batch-018.json`: per-batch extracted projections.
- `migration/reports/taxonomy-batches/aggregate-part-001.json` … `aggregate-part-003.json`: complete batch aggregation.

## Remaining work

Database IDs/FKs and taxonomy constraints, author identity, the full database snapshot, all field dispositions, complete IR, runtime/assets, canonical Markdown generation and reverse validation remain open.