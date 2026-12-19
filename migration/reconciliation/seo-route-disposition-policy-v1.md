# SEO route disposition policy v1

**Status:** Conservative implementation contract for Issue #149. This policy describes the pinned public Build; it does not make migration-draft records publishable.

## Immutable input

- Source repository: `p1458/phdnews`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Route manifest: `migration/manifests/route-page-data-paths.json`
- Route family inventory: `migration/inventory/public-page-data-route-family-inventory.yaml`
- Expected route page-data count: 421. The other 11 JSON payloads (one app-data and ten static-query payloads) are not routes and must not enter route metadata, sitemap, or feeds.

## Non-negotiable publication gate

A source Build observation is not publication approval. A route is indexable only when its canonical target resolves to a canonical record whose publication status is explicitly approved/published by the canonical content model, and the route has a source-backed absolute canonical URL. A legacy `source_publication_state` field, an old Build path, or a non-empty SEO field alone is not approval.

Until the canonical publication state is explicit and approved, the route disposition is `noindex` with reason `canonical_record_not_approved_for_publication`. Do not infer publication state from a filename, source Build existence, taxonomy membership, or the presence of SEO metadata.

## Route-family policy

| Family | Count | Canonical target / policy | Index and sitemap rule |
|---|---:|---|---|
| `home` | 1 | `page:home`; route `/` | Noindex until a page-level SEO record and publication approval exist. |
| `article_post` | 33 | Exact `article:{permalinkKey}` record; use its source-backed `seo.canonical_url` | Noindex while canonical article status is `draft`; later include only approved published records. |
| `shared_landing` | 33 | Paired article key exists, but this is a distinct legacy route | Noindex by default. Never assume it is a duplicate or redirect without a verified redirect/canonical rule. |
| `discussion_status` | 45 | Exact `discussion_entry` identity by pinned Build permalink key where resolvable | Noindex until the discussion record and its publication/moderation state are explicitly approved. |
| `category_index` | 13 | Exact canonical category via source URI locator | Noindex until category page SEO and publication policy are explicitly approved. |
| `category_post_pagination` | 14 | Exact base category URI locator; inherit metadata from its canonical category record | Noindex; retain the exact page route and base canonical URL candidate as source-backed metadata only. |
| `category_topic_pagination` | 3 | Exact base category URI locator; inherit metadata from its canonical category record | Noindex; retain the exact topic-page route and do not infer topic records. |
| `hashtag_index` | 255 | Exact canonical tag via source URI locator | Noindex until tag archive SEO and publication policy are explicitly approved. |
| `hashtag_post_pagination` | 13 | Exact base hashtag URI locator; inherit metadata from its canonical tag record | Noindex; preserve page identity and do not invent page-specific descriptions. |
| `topics_archive_first_page` | 1 | `page:topics`; route `/topics/` | Noindex until page-level SEO and publication approval exist. |
| `topics_archive_pagination` | 7 | Topics archive plus observed page number | Noindex; do not collapse page canonicals without verified evidence. |
| `not_found` | 2 | Error response, not a content record | Noindex; exclude from sitemap and feeds. |
| `offline_fallback` | 1 | Offline app-shell fallback, not a public content route | Noindex; exclude from sitemap and feeds. |

The counts sum to 421. Any missing, duplicate, or unclassified route is a hard validation error.

## Canonical URL rules

1. Use only a valid absolute HTTP(S) URL explicitly present in the canonical record or a reviewed route configuration.
2. Do not construct canonical URLs by concatenating a guessed host and route.
3. For article routes, compare the record route with its explicit SEO canonical URL. A mismatch is a reconciliation exception, not an automatic rewrite.
4. For taxonomy pagination routes, resolve the exact base category/tag URI locator and inherit its source-backed SEO metadata into generated route metadata only. The canonical URL candidate may point to the base route when present in that exact record; the paginated route remains noindex and emits no canonical URL until publication approval. Never write pagination payload data back into the base taxonomy record.
5. Redirects require an explicit source-backed redirect mapping. None is inferred from shared/article route pairing.
6. Invalid, missing, or conflicting canonical URLs produce a blocking exception and no sitemap entry.

## Sitemap and RSS eligibility

- Sitemap contains only unique, approved, published canonical routes with valid absolute canonical URLs and an explicit `index` disposition.
- `lastmod` is emitted only from a valid canonical `modified_at` value; it is omitted when unavailable or invalid.
- News sitemap contains only eligible published article records and only when the source-backed publication date satisfies the news sitemap freshness contract. No date is synthesized.
- RSS items require canonical published records and valid typed relationships. The observed legacy filenames (`rss.xml`, `rss-news.xml`, `rss-topics.xml`, `rss-replies.xml`) and `maxRssItems=5` are configuration evidence, not proof that each feed has eligible items.
- Do not emit a feed with invented channel title, description, item body, author, publication date, or URL. If required channel metadata or item relationships are unavailable, record that feed family as unsupported and omit the output.

## Required generated evidence

The route evaluator must emit a deterministic JSON report containing:
- pinned source/build SHAs and manifest digest;
- exact route count and counts by family;
- every route path, family, canonical target (when resolved), canonical URL (when explicit), robots disposition, sitemap eligibility, and reason code;
- unresolved/duplicate/mismatched routes and metadata gaps;
- sitemap/news-sitemap/RSS eligible counts and explicit feed exceptions.

The evaluator must be read-only with respect to canonical records and legacy snapshots. It must not import Gatsby or execute the legacy frontend. Repeated runs over the same inputs must produce byte-identical output.


## Continuous-integration contract

The canonical database workflow runs the route evaluator after the consolidated migration acceptance report is built and before generated outputs are staged for the workflow commit. The evaluator writes only the deterministic SEO route disposition report; it does not mutate canonical records. A successful workflow must verify the generated report is stable on the exact pull-request head. A bot-generated report commit is output evidence, not a substitute for a successful validation run on the resulting head.


## Sitemap, news sitemap, and RSS output contract

- The deterministic route disposition report is the only input to sitemap eligibility. A route is never included when its robots directive is noindex, its canonical target is unresolved, or its canonical URL is absent or not absolute HTTPS.
- News-sitemap eligibility is a separate per-route boolean and must also pass the ordinary sitemap publication gate. News entries require a published canonical article, matching canonical URL, source-backed title, locale, and publication timestamp.
- XML outputs are written under `generated/seo/` and are reproducible from the pinned route report and canonical database revision. An empty but valid sitemap/news-sitemap is emitted when no route meets the gates; no home, taxonomy, discussion, or draft route is promoted by inference.
- RSS feed families remain explicitly omitted in `generated/seo/feed-disposition.json` until channel description, eligible canonical items, and typed topic/reply relationships are available. Site identity and feed filename settings alone do not establish RSS channel metadata or publication eligibility.
- These generators are renderer-independent and do not require Gatsby.


## Current generated result

For the pinned Build revision above, the generated disposition covers 421 of 421 routes with zero unclassified paths. All 421 are `noindex`; the sitemap and news-sitemap each contain zero URLs. The four configured RSS families are explicitly omitted, and no RSS file is emitted. These are deliberate fail-closed outputs, not a claim that the legacy site had no content.


## Per-route metadata output contract

- `generated/seo/route-metadata.json` contains one deterministic metadata disposition for every route in the pinned 421-route manifest.
- Article routes and taxonomy archive routes may use only fields from their exact canonical article/category/tag records. Taxonomy pagination routes may inherit SEO metadata only through an exact base category/tag URI locator and must record the base record ID and route. Shared landing routes, discussions, and page definitions do not inherit metadata without an exact canonical mapping.
- Source-backed canonical URL candidates are retained as evidence, but an emitted canonical link remains null until the route publication gate passes. Every route retains its independent robots and sitemap dispositions.
- Missing title, description, social, or structured-data fields remain null with an explicit unavailable/partial disposition. No title, description, author, URL, or publication state is synthesized.


## Current route metadata result

The generated metadata artifact contains 421 route dispositions: 79 complete, 222 partial, and 120 unavailable. All 421 remain `noindex`; zero canonical URLs are emitted and zero sitemap/news-sitemap URLs are eligible. The 33 article routes retain source-backed canonical URL candidates without promoting migration drafts to published routes.
