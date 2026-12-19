# Canonical SEO metadata promotion

## Verified source inventory

The pinned article extraction contains 33 article records. All 33 expose non-empty title, meta description, canonical URL, and Open Graph metadata, plus three breadcrumb entries and a serialized Schema.org JSON-LD graph. Twitter fields are present but empty in all 33 records, so no Twitter values are promoted.

The 33 JSON-LD payloads use the Schema.org context and contain 136 graph nodes in total (four or five per article). Every observed node has a type and identifier; four article graphs also contain an ImageObject node.

The previous article converter consumed only legacy aliases such as `md`, `ca`, `ot`, and `od`. The extracted records instead expose normalized keys such as `meta_description`, `canonical_url`, and nested `open_graph` and `twitter` objects. As a result, canonical article records previously retained the SEO title but omitted other source-backed metadata.

## Promotion behavior

- Promote normalized SEO fields and retain compatibility with the older aliases.
- Percent-encode non-ASCII characters in canonical URLs so they satisfy the canonical URI contract without changing the route's meaning.
- Promote breadcrumbs as ordered label/URL pairs.
- Preserve the source JSON-LD graph only when it passes the local JSON-LD envelope schema and URI checks. Invalid graphs become explicit conversion exceptions; they are not silently repaired or invented.
- Keep Open Graph and Twitter image references as typed media IDs only when an exact media mapping exists.
- Record SEO field coverage and JSON-LD graph-node counts in the deterministic conversion report.
- Permit canonical article enrichment only when existing SEO values are preserved, the mapping-rule version advances from `article-canonicalization/1` to `article-canonicalization/2`, and the only other changes are the explicit migration provenance flags.

## Verified conversion coverage

The deterministic conversion report confirms 33/33 records with title, meta description, canonical URL, Open Graph metadata, breadcrumbs, and structurally validated JSON-LD. It records 136 graph nodes and zero non-empty Twitter projections. Four external article images and one external video remain explicit media-mapping exceptions; they are not silently promoted as typed media.

## Validation boundary

The local Schema.org graph schema validates the JSON-LD envelope, required node identifiers and types, and absolute HTTP(S) URL fields. It is a structural contract; it does not claim full type-specific Schema.org or search-engine rich-result validation.

The canonical article records remain in migration-draft state. Promoting SEO metadata does not approve publication or make draft articles indexable.

## Remaining Issue #149 work

- Generate deterministic route metadata for the pinned 421-route page-data inventory from canonical records and verified route configuration.
- Define explicit index/noindex and canonical URL dispositions for home, article, shared, discussion, taxonomy, pagination, 404, and offline routes.
- Generate and validate sitemap and news-sitemap outputs without treating Gatsby as a runtime dependency.
- Generate only RSS feeds whose items and relationships are present in canonical records; record unsupported legacy feed families as explicit exceptions rather than fabricating entries.
- Validate rendered metadata and structured-data output independently of any frontend.
