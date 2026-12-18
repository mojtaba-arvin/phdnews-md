# Article HTML conversion and canonicalization contract

**Status:** Source audit, converter, deterministic staging, and schema/reference validation passed in GitHub Actions. Promotion into `database/records/` remains pending review of the documented media and semantic-conversion exceptions and integration with the remaining entity families.

## Source inventory

The pinned build contains 33 article records. All 33 extracted records use `body_format: legacy_html`, with 277,919 body characters in total. The audit and element/link counts are in [article-html-audit.json](../migration/reconciliation/article-html-audit.json).

The content is not a Gatsby runtime dependency. Gatsby-generated HTML is migration input only. The canonical article body must be Markdown.

## Stable identities and relationship mapping

- Article identity is `article:<permalink_key>`. The slug portion of `/shared/<key>/<slug>/` is a mutable alias and must not affect identity.
- Existing `tag_ids` use extraction-era `build-uri` IDs. Map each ID through the extracted tag record's `id` and `uri_locator` to the canonical taxonomy SHA-256 ID. This is the authoritative one-to-one crosswalk; do not infer identity from array order.
- Existing `category_ids` must be remapped through the 13 extracted category records and their `uri_locator` values.
- Article `author_ids` are extraction aliases derived from the Schema.org Person `@id`. Map each alias through the extracted author record's `source_ids` entry with namespace `schema_org_person_uri` to the canonical author record ID. Preserve the canonical author IDs and source URI provenance; do not copy the aliases unchanged.
- Internal article, tag, and category links resolve through the complete pinned indexes. All 220 typed internal link occurrences in the 33 article bodies resolve.

## Verified staging result — 2026-12-18

The pinned-source GitHub Actions run passed:
- 33 article records and three author records staged as Markdown.
- 255 extracted tag records and 13 category records mapped to canonical taxonomy IDs.
- 78 media records and 268 taxonomy records loaded as typed reference targets.
- 114 records schema-validated (33 articles, three authors, 78 media assets).
- Zero schema errors, zero dangling references, and zero malformed/unresolved typed body links.
- All 220 typed internal article/tag/category links resolve; one indexed body image resolves to a typed media ID.

The staging report records these exceptions rather than hiding them: two ambiguous media-record source URLs, four images not mapped by the current rendition index, one unindexed video, one superscript semantic flattening, two inferred table headers, and 60 root-relative links preserved as absolute source-site links. These exceptions do not create dangling typed references, but they require editorial/media review before promotion.

## Semantic HTML conversion

The converter must support the audited elements: headings h2-h4, paragraphs, bold/italic, ordered and unordered lists, blockquotes, tables, figures/captions, images, horizontal rules, address blocks, superscript, and video links.

- Internal article links become `phdnews://article/<permalink_key>`.
- Internal tag/category links become `phdnews://tag/<id-suffix>` and `phdnews://category/<id-suffix>`.
- Indexed image URLs become `phdnews://media/<asset-id>`.
- External HTTP/HTTPS links remain ordinary Markdown links.
- Unsafe schemes are dropped while their text is retained and an exception is recorded.
- Superscript is flattened to plain text with an explicit conversion exception; it must not be silently presented as semantically identical.

## Media findings

The media rendition index contains 277 URL rows and 38 image asset IDs (274 source paths found, three missing). Of the five images embedded in article bodies, one resolves to a media asset ID and four are not resolved by the current index. One video is also not resolved by that index. Retain the source URLs as explicit exceptions pending a full crosswalk against all extracted media records; do not invent media records or silently discard them.

## Metadata mapping

Promote meaningful fields only: title, slug, route, publication/modification dates when recoverable from the source JSON-LD, excerpt, SEO title/meta description/canonical URL/Open Graph/Twitter fields, and the typed author/category/tag relationships.

Do not copy the extraction-only `legacy` object, raw GraphQL projections, raw Schema.org graph, presentation breadcrumbs, or renderer-specific fields into canonical records. Preserve those values in migration evidence. The staging frontmatter uses `body_format: markdown`, `body_grammar_version: 1`, and `status: draft` until review.

## Staging commands

```sh
make article-html-stage
make article-html-check
make article-html-validate
```

These commands create clean-format article and author records only under `migration/intermediate/markdown-converted/`. They do not update `database/records/` or publish articles. The canonical database workflow runs these commands, validates staged article/author schemas and all available typed references, checks the complete repository suite and deterministic promotion, and commits the generated staging records and reports to the PR branch.

## Staging and acceptance

Article staging must write only under `migration/intermediate/markdown-converted/articles/` and author records under the corresponding staging directory. It must not write directly to `database/records/`.

Promotion requires:
1. complete tag/category/author mapping with zero unresolved relationship IDs;
2. typed internal links resolving to exactly one clean record of the expected type;
3. all media exceptions recorded;
4. deterministic conversion and output hashes;
5. schema validation and round-trip fixtures;
6. human review of flattened superscript and video/media behavior.

