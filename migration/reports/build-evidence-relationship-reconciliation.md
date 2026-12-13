# Build-evidence article and discussion relationship reconciliation

## Pinned evidence and exact coverage

- Gatsby source: `p1458/phdnews` at `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Public Build: `p1458/phdnews` at `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Payload manifest: `migration/manifests/build-relationship-payload-paths.json`.

| Payload family | Expected | Fetched and parsed |
|---|---:|---:|
| Shared landing | 33 | 33 |
| Nested article post | 33 | 33 |
| Discussion status | 45 | 45 |
| **Total** | **111** | **111** |

Exact path-set validation: 111 unique paths processed, zero duplicates, zero missing, zero unexpected, zero JSON parse errors.

## Article route pairing

- Article projections extracted: 66.
- Unique article `permalinkKey` values: 33.
- Every article has exactly two route views: one `shared/{permalinkKey}/` landing view and one nested `shared/{permalinkKey}/{slug}/` post view.
- All 33 pairs agree on `permalinkKey`, slug, URI, title, and normalized tag URI set.
- The two route views are separate presentation projections of one source article, not two articles. The intermediate index stores one row per source article and preserves both route paths.

## Discussion entity reconciliation

The 45 status routes expose 105 discussion-object observations because the same source comments are projected in multiple query contexts:

| Projection role | Observations |
|---|---:|
| Current status on status route | 45 |
| Root topic projection | 45 |
| Listed comments | 14 |
| Listed nested replies | 1 |
| **Total observations** | **105** |

After deduplicating by source `permalinkKey`, there are 45 unique discussion entries:
- 31 root topics.
- 14 replies.
- 14 of 45 status entries have `hasParent=true`; 31 have `hasParent=false`.
- All 14 parent targets resolve to one of the 31 root-topic permalink keys in this Build evidence.
- No conflicting non-null parent, `hasParent`, or commented-on-post values were found for the same discussion key. Nulls in a partial GraphQL projection were not treated as contradictions.

## Relationship ledger

The raw page-level extraction produced 897 edge observations. After deduplication by source type/key, relation, target type/key and key kind, the ledger contains 467 unique edges:

| Relation | Unique edges | Target semantics |
|---|---:|---|
| `commented_on` | 45 | Discussion entry → special WordPress post key |
| `parent` | 14 | Reply → parent discussion entry |
| `thread_root` | 45 | Each discussion entry → root topic; roots point to themselves |
| `tag_reference` | 363 | Article/discussion entry → hashtag URI locator |
| **Total** | **467** | |

The deduplicated ledger preserves observation counts, source payload paths, route roles, and GraphQL evidence paths. The original non-deduplicated 897-row ledger remains available to audit repeated projections.

## Special discussion-container post

All 45 discussion entries reference the same commented-on WordPress post:
- `permalinkKey=964e`
- `slug=topics`

The pinned Gatsby post-generation source explicitly excludes the `topics` slug from ordinary individual post-page generation. Therefore, the missing ordinary article route for key `964e` is an intentional route-generation rule, not evidence of a broken comment-to-post reference. Model it as a `WpPost` with a `discussion_container` role; do not silently drop it or misclassify it as an ordinary article.

## Identity limitations and unresolved relations

- `permalinkKey` is the observed cross-document relation key. It is not proven to be the WordPress database primary key.
- Tag references are keyed by observed URI locators because these GraphQL projections do not establish database IDs.
- Author names/profile projections are present, but no stable author ID was selected in these payloads; zero author-ID edges were emitted. Never join authors by display name.
- The `commented_on` target `964e` is resolved to the special `topics` post by source/build evidence, but database FK identity remains unverified.
- No database snapshot/schema is available; this is a Build-evidence relationship ledger, not database FK validation.

## Machine-readable outputs

- `migration/mappings/build-evidence-relationship-ledger.csv`: 897 edge observations with source payload provenance.
- `migration/mappings/build-evidence-relationship-ledger.deduplicated.csv`: 467 deduplicated edges with observation counts and all source paths.
- `migration/intermediate/build-article-observations.csv`: 66 route projections.
- `migration/intermediate/build-article-entity-index.csv`: 33 paired article entities.
- `migration/intermediate/build-discussion-observations.csv`: 105 discussion projections.
- `migration/intermediate/build-discussion-entity-index.csv`: 45 deduplicated discussion entries.
- `migration/reports/relationship-batches/`: seven reproducible extraction batches.

## Remaining work

This closes the article/discussion Build relationship slice only. Category/tag page entity inventories, all source assets, database constraints/rows, runtime behavior, final field dispositions, complete IR, canonical Markdown generation and reverse validation remain open.