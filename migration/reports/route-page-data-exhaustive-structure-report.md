# Exhaustive structural extraction of all route page-data payloads

## Pinned source and extraction coverage

- Public Build repository: `p1458/phdnews`.
- Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`.
- Source route generators: source commit `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`.
- Route page-data manifest: `migration/manifests/route-page-data-paths.json`.
- Extraction batches: 25 deterministic batches, each records its exact source paths and structural observations in `migration/reports/page-data-batches/batch-001.json` through `batch-025.json`.

| Metric | Result |
|---|---:|
| Route page-data JSON files in manifest | 421 |
| Files fetched | 421 |
| JSON parse errors | 0 |
| Characters processed | 5,208,722 |
| Array path patterns | 25 |
| Array instances | 2,581 |
| Array elements traversed | 6,732 |
| Empty array instances | 683 |
| Null values observed | 9,703 |
| Object path patterns | 138 |
| Object paths with multiple key-set shapes | 7 |
| Maximum observed nesting depth | 11 |

All 421 files in the pinned route manifest were fetched and parsed. Every array item was traversed recursively. The batch reports retain per-path counts, array lengths, item types, object key sets, null-path counts, and each processed source path. The aggregate is stored in `migration/reports/page-data-batches/aggregate.json`.

## Route-family shape reconciliation

The payload object shapes independently corroborate the route-family inventory:

| `result.data` key set | Documents | Route family |
|---|---:|---|
| `cat, pq, rp, tp` | 13 | Category index |
| `cat, pq` | 14 | Category post pagination |
| `cat, tp` | 3 | Category topic pagination |
| `pq, rp, tag, tp` | 255 | Hashtag index |
| `pq, tag` | 13 | Hashtag post pagination |
| `pq, tp` | 1 | Topics archive first page |
| `allComments, post` | 66 | 33 shared landing + 33 article post pages |
| `allComments, status, topic` | 45 | Discussion status |
| `tp` | 8 | Topics archive pages 2–8 |

Total: 418 route payloads with `result.data`. The remaining three payloads are the not-found/offline/home special documents whose result shape differs; they remain included in the 421 parsed count.

## Confirmed optional and variant object shapes

Seven object paths have multiple key sets in the pinned Build. These are retained as real shape variants, not normalized away:

- `result.pageContext`: seven context shapes, including article/shared `id`, status identity tuple, category/tag pagination context, topic pagination context, and empty context.
- `result.data`: nine route-family root key sets shown above.
- `result.data.cat`: 13 category-index objects include the additional `ps` field; 17 category archive objects do not.
- `result.data.tag`: 255 hashtag-index objects include `ps`; 13 hashtag-post archive objects do not.
- `result.data.tp`: 272 topic-connection objects use `topics`; eight topics-archive page objects use `nodes`.
- `result.data.post`: 33 shared landing payloads have the summary projection; 33 article post payloads have the richer content projection, including optional FAQ, taxonomy, video and table-of-contents fields.
- `result`: three special documents have `pageContext` without `data`; 418 have both `data` and `pageContext`.

These variations must remain template/route-specific in the IR. A missing key in one route family is not evidence that the source field is globally unavailable.

## Array observations

| Array path | Instances | Elements | Empty instances |
|---|---:|---:|---:|
| `result.data.pq.posts` | 296 | 301 | 109 |
| `result.data.pq.posts[].tags.nodes` | 301 | 2,596 | 0 |
| `result.data.tp.topics` | 272 | 151 | 150 |
| `result.data.tp.topics[].tags.nodes` | 151 | 594 | 0 |
| `result.data.rp.replies` | 268 | 9 | 259 |
| `result.data.tag.seo.bc` | 268 | 536 | 0 |
| `result.data.post.tags.nodes` | 66 | 470 | 0 |
| `result.data.allComments.comments` | 111 | 14 | 97 |
| `result.data.tp.nodes` | 8 | 31 | 0 |

Empty arrays are preserved as empty, not converted to null or missing. All 25 array path patterns and their complete length distributions/key-set evidence are in the aggregate JSON. Within each observed array path, the array element object key set is consistent; the observed multi-shape variants are at parent object paths described above.

## Nullability evidence

There are 9,703 explicit null values across the 421 payloads. Frequent null paths include article comment counts, optional profile fields, optional image renditions, optional term descriptions/FAQ groups, and optional discussion parent keys. These are source Build observations, not proof of database nullability or default values. The field ledger must preserve null as a distinct state and must not turn it into exclusion/unavailability.

## Reconciliation conclusions

1. The 421 route payloads parse successfully at the pinned Build commit.
2. The route-family root object shapes match the source template/generator families; article and shared routes share the same permalink-key namespace but have different GraphQL projections.
3. Category/tag index and pagination payloads are different projections; `ps` is optional by route family.
4. Topic connection alias `topics` versus `nodes` depends on query family; it is not a new entity distinction.
5. Empty arrays and explicit nulls are common and must remain distinct from missing fields.
6. The seven parent-object shape variants require explicit IR variant/provenance handling.

## Scope still open

- This is full JSON syntax and structural extraction, not yet full semantic field reconciliation for every nested value.
- The 432-file JSON inventory also includes one app-data file and ten static-query payloads; the ten static-query payloads were exhaustively reconciled separately.
- The database snapshot/schema and live GraphQL schema remain unavailable. Database identity constraints, FK integrity, defaults and record counts cannot be asserted.
- Runtime behavior, complete asset usage, final field dispositions, canonical IR generation, relationship ledger, Markdown generation and reverse validation remain incomplete.

## Exact batch coverage validation

The 25 batch reports were reconciled against the pinned route-path manifest:
- Expected manifest paths: 421.
- Processed path entries across batches: 421.
- Unique processed paths: 421.
- Duplicate paths: 0.
- Missing manifest paths: 0.
- Unexpected paths: 0.
- Exact path-set match: true.

Machine-readable evidence: `migration/reports/page-data-batches/coverage-validation.json`.