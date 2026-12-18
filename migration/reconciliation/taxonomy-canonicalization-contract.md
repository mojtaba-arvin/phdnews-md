# Taxonomy canonicalization and first import gate

**Status:** Reconciliation evidence is available; clean canonical import is not yet accepted.

## Verified baseline

The current taxonomy draft validation report records:

- 268 draft documents seen and parsed/schema-valid;
- 268 unique stable IDs;
- 268 unique URI locators;
- zero duplicate IDs or URI locators;
- zero unresolved internal references and zero wrong-type references;
- zero canonical records promoted.

The current taxonomy membership reconciliation report records:

- 691 observed membership edges;
- 691 resolved edges;
- zero ambiguous, unresolved, unavailable, wrong-type, or duplicate edges;
- 268 taxonomy terms and 67 counterpart entities.

These are results of the existing migration-draft validator and URI-based Build evidence reconciliation. They do not prove semantic deduplication, source database identity, clean descriptions, or canonical import acceptance.

## Source families

- 13 categories under `migration/intermediate/markdown-drafts/taxonomies/categories/`.
- 255 tags under `migration/intermediate/markdown-drafts/taxonomies/tags/`.
- No topic records are included in this 268-record taxonomy draft set.

## Canonical mapping

The importer must create clean records under `database/records/taxonomy/categories/` and `database/records/taxonomy/tags/`.

| Source field | Canonical treatment |
|---|---|
| `id` | Generate a deterministic canonical ID using the approved canonical identity namespace; preserve the source draft ID in `source_ids`. Do not reuse the source-prefixed ID as an unqualified WordPress ID. |
| `name` | Preserve as the primary locale-aware label; do not normalize away meaningful Persian characters. |
| `slug` | Preserve as a route/alias value; never use as identity. |
| `uri_locator` | Preserve as a source locator and alias with source namespace. |
| `description` | Convert only after safe HTML-to-Markdown conversion and link mapping. Keep original bytes/text in migration evidence. If conversion loses semantics, leave the canonical description absent and record an exception. |
| `seo.title` | Map to explicit SEO title only when non-empty and semantically independent from the display label. |
| `seo.meta_description` | Map only when non-empty. Empty strings become absent values, not empty canonical prose. |
| `seo.schema_raw` | Do not embed serialized Schema.org graph in a tag record. Parse and map only supported semantic metadata; preserve the original payload in migration evidence. |
| `legacy.*`, `raw_projection` | Exclude from canonical records; retain in source evidence and the disposition ledger. |
| `provenance` | Retain source repository, source commit, source build commit, source locator, extraction run, extractor version, and mapping version. |
| membership edges | Rebuild as typed canonical relationships using the canonical taxonomy ID and canonical counterpart ID. Preserve source evidence path and observation count as provenance. |

## Canonical ID strategy

The existing `build-uri-*` IDs were generated from a pinned Build URI locator and are not verified source database primary keys. Before import, define a versioned deterministic namespace mapping:

```text
canonical_id = <entity_type>:<stable_digest>
stable_digest = first 26 lowercase hex characters of SHA-256(
  "p1458/phdnews" + NUL + "build_uri" + NUL + NFC(percent_decode(uri_locator))
)
```

The namespace must include the source system and identity kind. The normalized identity must preserve path semantics while normalizing Unicode to NFC and percent-encoding consistently. Store the original URI locator byte-for-byte as a source alias. The importer must prove stable output across repeated runs and must reject two different source identities that collide after normalization.

This mapping is deterministic migration identity, not proof that the source had a corresponding database primary key. Editorially created records use a separately specified ID generator and never reuse migration IDs.

## Import gates

A taxonomy batch may be promoted only if all of these are true:

1. All 268 source drafts parse and validate.
2. Canonical IDs are unique and stable across two independent runs.
3. Names, locale, slugs, and source locators are preserved exactly or have explicit normalization records.
4. Duplicate semantic candidates are reviewed; labels alone are insufficient to merge records.
5. Category descriptions have a reviewed conversion or an explicit exception.
6. Empty metadata is omitted; raw GraphQL/Schema.org blobs are excluded from canonical records.
7. Every imported edge resolves to the correct canonical taxonomy and counterpart type.
8. Parent/category hierarchy is acyclic and has deterministic ordering where applicable.
9. The source-to-canonical disposition ledger accounts for every source record and edge.
10. A round-trip parse/serialize test and clean-database validator pass.

## Batch rollout

Promote in reviewable batches only after the importer and fixture tests exist. The five-record tag canary was accepted as an identity/metadata pilot. Four canary tags have no HTML description; one canary tag has a source HTML description intentionally withheld pending semantic conversion. Tag batch 001 imports 214 additional description-free tags, bringing the canonical tag count to 219. Category batch 001 imports four categories without HTML descriptions. Thirty-six description-bearing tags and nine description-bearing categories remain held until HTML conversion and internal-link reconciliation are implemented and reviewed.

Do not copy the existing 268 Markdown files wholesale. Do not delete the source drafts or current `content/taxonomies/` records after import; preserve them until cutover acceptance and a separately reviewed archival change.
