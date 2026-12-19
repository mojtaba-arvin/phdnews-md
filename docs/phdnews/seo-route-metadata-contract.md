# SEO route metadata contract

**Status:** Implemented and verified by repository CI.  
**Canonical source:** Markdown article and taxonomy records plus the pinned route and Build evidence in this repository.  
**Runtime constraint:** No Gatsby dependency is introduced.

## Route inventory and disposition

The route disposition report classifies all 421 routes across 13 route families. The generated route metadata contains a deterministic disposition for every route; no route is silently dropped.

At the pinned revision:

- 421/421 routes are explicitly `noindex`.
- 0 routes are eligible for the sitemap or news sitemap because the canonical records do not currently authorize public indexing.
- 140 routes have complete metadata, 224 have partial metadata, and 57 have unavailable metadata.
- Missing optional fields remain absent. The generator does not fabricate titles, descriptions, canonical URLs, social metadata, or structured data.

The noindex decision is independent of metadata availability. A route can have complete source-backed metadata and still remain non-indexable.

## Article and shared-landing identity

There are 33 `article_post` routes and 33 `shared_landing` routes. Their pinned Build evidence is retained in:

- `migration/snapshots/build/article-seo-route-metadata/manifest.json`
- Nine deterministic `batch-NNN.json` files in the same directory.

The manifest pins Build revision `31e75b2f20d89b7b19db34a005246ea83cd8fae3`. Across all 66 route payloads, the source blob SHA and content SHA-256 match the existing comparison evidence. Each of the 33 post IDs and post URIs resolves to exactly one canonical Markdown article record and its exact route.

Each snapshot record retains only the route path, post ID, post URI, SEO projection, and source digest evidence. Article bodies, comments, and unrelated Build payload fields are not copied.

A `shared_landing` route inherits its SEO fields from its exact canonical article record. Its generated `metadata_inheritance` identifies the type `exact_article_record`, the canonical article route, and the source record ID. The shared landing itself remains `noindex`, emits no canonical URL, and is excluded from both sitemaps. Draft publication state is not changed by metadata inheritance.

## Canonical URL comparison

The canonical record's percent-encoded URL is preserved in generated metadata. Comparison does not treat an equivalent Unicode URL as a semantic mismatch: it compares scheme, authority, query, fragment, and decoded path segments.

When the legacy representation differs only by percent encoding, the comparison report records both values under `normalizations.canonical_url_candidate` with the rule `same_scheme_authority_and_decoded_path_segments`. It does not overwrite the canonical record or fabricate a redirect.

The pinned comparison currently reports:

- 421 exact metadata matches and 0 metadata differences.
- 62 explicit canonical-URL normalization records across the article and shared-landing routes.
- One route-path mismatch retained as route-level evidence; it is not hidden by metadata normalization.
- 364 legacy SEO payloads with structured data, all 364 locally valid and none invalid.

## Sitemap and RSS behavior

The sitemap and news sitemap contain exactly the routes marked eligible by the route model. The current eligible set is empty, so the generated sitemap outputs contain no URLs.

RSS output is emitted only when canonical content, relationships, and channel metadata are present. The current report explicitly omits:

| Feed | Reason |
|---|---|
| `rss.xml` | No approved canonical published items and no complete channel metadata contract |
| `rss-news.xml` | No approved canonical published articles |
| `rss-replies.xml` | Canonical reply records and eligible relationships are unavailable |
| `rss-topics.xml` | Canonical topic records and eligible relationships are unavailable |

These are explicit exceptions, not fabricated empty feeds presented as supported content.

## Generated evidence

- `generated/seo/route-metadata.json`
- `generated/seo/route-metadata-manifest.json`
- `generated/seo/sitemap.xml`
- `generated/seo/news-sitemap.xml`
- `generated/seo/feed-disposition.json`
- `migration/reports/seo-route-disposition-report.json`
- `migration/reports/seo-legacy-build-route-comparison.json`

## Verification

The canonical database workflow runs the repository test suite and deterministic generation/check steps for route metadata, sitemap/news-sitemap/RSS dispositions, and the pinned legacy comparison. The focused commands are:

```sh
make test
make seo-route-metadata
make seo-route-metadata-check
make seo-discovery-artifacts
make seo-discovery-artifacts-check
make seo-legacy-build-comparison
make seo-legacy-build-comparison-check
```

All generated outputs are reproducible projections. Edit canonical Markdown records and versioned contracts, not generated SEO artifacts.
