# Renderer-neutral SEO metadata runtime contract

**Status:** Implemented and covered by deterministic Node tests.  
**Source evidence:** Pinned `gatsby-site/src/components/seo.js`, `use-site-metadata.js`, and the Build route metadata snapshots.  
**Runtime boundary:** No React, Gatsby, Helmet, browser globals, provider calls, or network access.

## Inputs and ownership

`buildSeoMetadataDescriptor({ record, route, site, mediaAssets, ... })` accepts:

- One canonical article/entity record, including its normalized `seo` fields and retained legacy SEO projection.
- The generated route-metadata entry for that exact route. For shared landing routes, the record ID must match `metadata_inheritance.source_record_id`.
- Explicit site settings (site URL/name/domain/image, social destinations), feed links, pagination paths, optional extra meta entries, and injected asset URL resolution.

The adapter returns a plain descriptor with `title`, `htmlAttributes`, ordered `meta` and `links` arrays, a safely parsed JSON-LD descriptor, indexing/canonical decisions, image provenance, and explicit warnings. A host renderer is responsible for serializing the descriptor into HTML.

## Robots, route disposition, and canonical URLs

- Route robots directives are authoritative. Missing route disposition fails closed to `noindex,follow`.
- `noIndex=true` can only make a route more restrictive; metadata availability never makes a noindex route indexable.
- Sitemap and news-sitemap eligibility require both an explicit route eligibility flag and an indexable robots disposition.
- A canonical link and `og:url` are emitted only from `route.canonical_url`, which is the approved route field. `canonical_url_candidate` and `record.seo.canonical_url` are evidence-only inputs and are never promoted by this adapter.
- A host override is ignored unless `canonicalOverrideApproved=true`. Canonical output is independent of noindex state; a noindex route remains noindex even when it has an approved canonical target.

The current generated route inventory has 421 routes marked noindex and none sitemap-eligible. This adapter does not change those decisions.

## Metadata projection

The adapter preserves source-observed ordering and fallback intent for:

- HTML language, page title, description, robots, Open Graph locale/type/site name/title/description, and Twitter card/domain/site/title/description.
- `og:see_also` destinations for Instagram and Twitter.
- Home and favicon links, RSS alternate links, canonical and hreflang links, and next/previous pagination links.
- Reading-time Twitter label/data, including the retained legacy `seo.rt` value when no normalized reading-time field exists.
- Optional host-provided extra meta entries, appended after the source-backed fields.

The favicon data URI is copied byte-for-byte from the pinned source component. The default locale is `fa` and Open Graph locale is `fa_IR`, matching the source.

## Social image resolution

Image resolution follows this order:

1. A canonical media ID resolved to an explicit `public_url`/`url`, or to a URL returned by the host-injected `resolveAssetUrl` callback.
2. An explicit HTTP(S) or root-relative image URL retained in the source SEO projection.
3. The explicit site-level fallback image URL, with the source 1024×576 dimensions and site-name alt text.
4. Omit image metadata and emit a warning when no explicit asset URL or site fallback exists.

The adapter does not derive a public URL from a repository path, infer a CDN host, or fetch remote assets. Media dimensions and alt text are taken from the media record when available; source dimensions remain 640×360 for article images and 1024×576 for the site fallback.

## Structured data

- A valid object in `record.seo.structured_data_raw` is parsed and returned as JSON-LD.
- If the record JSON is malformed, the independently generated route projection is used only when it contains a structured-data object.
- If both are unavailable/invalid, JSON-LD is omitted and the status/warning identifies the reason. Raw malformed script content is never injected.
- `noSchema=true` disables JSON-LD explicitly.

Statuses are `parsed_record_json`, `record_object`, `route_projection_fallback`, `invalid_record_json_omitted`, `unavailable`, and `disabled`.

## Verification and proof boundary

`tests/js/seo-metadata.test.mjs` is executed by `tests/test_seo_metadata_runtime.py` during the normal `make test` suite. Tests cover noindex and sitemap independence, candidate canonical suppression, approved canonical overrides, locale, Open Graph/Twitter, canonical and legacy image paths, site-image fallback/omission, favicon/home/RSS/pagination links, reading time, structured-data parse/fallback/disable, and route/record identity.

These tests prove deterministic descriptor behavior only. They do not prove Helmet/Gatsby rendering, real browser output, accessibility, live search-engine indexing, production HTTP headers, CDN reachability, image visual parity, or provider behavior. The route metadata and canonical database remain the sources of truth; edit those inputs and this adapter, not generated SEO artifacts.


## Host integration boundary

This module is a pure descriptor producer and is not yet wired into Gatsby/Helmet page rendering, a production HTML renderer, or a deployed route pipeline. A future host integration must supply the exact canonical record and generated route entry, consume the descriptor without relaxing robots/canonical policy, and validate rendered output separately. Do not treat this implementation as proof that current production pages have changed.


## Renderer ordering requirement

A host renderer must consume the returned `meta` and `links` arrays in their existing order. It must not sort or silently deduplicate descriptors: the source component's declaration order is part of the compatibility contract, and host-provided extra meta entries are intentionally appended after source-backed entries.
