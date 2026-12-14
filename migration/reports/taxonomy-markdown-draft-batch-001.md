# Taxonomy Markdown draft extraction — Batch 001

## Scope and pinned evidence
- Source: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build: `p1458/phdnews@31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Input index: `migration/intermediate/build-taxonomy-entity-index.csv`
- Input index blob: `9e948cfda31b5ac2af20a89ea1af3b4c8f1fa6d5`

## Batch result
- Source taxonomy entities: 268
- Draft records generated: 10 (rows 1–10)
- Categories: 10
- Tags: 0
- Duplicate generated IDs in the full 268-entity set: 0
- Invalid raw JSON projections in this batch: 0
- Missing display names or slugs in this batch: 0

Each draft preserves its complete original GraphQL term projection, raw counts, presentation values, SEO object, route observations, and source payload paths. Canonical fields map only source-backed values: name, slug, description, URI locator, SEO title, and SEO meta description. Source canonical URLs and render-mutated SEO values remain in the raw projection.

## Identity and filesystem boundary
The ID uses two independently seeded 64-bit FNV-1a hashes over the UTF-8 URI locator. This produces a deterministic compact provisional migration ID; it is not a WordPress database ID. All 268 generated IDs were checked for collisions. The filename component is compact and filesystem-safe. The original URI remains separately recorded as `uri_locator`.

## Validation boundary
- All ten frontmatter documents serialize as JSON (a YAML 1.2 subset) and round-trip through JSON parsing.
- Required envelope fields and stable-ID patterns were checked.
- Every raw term projection parsed successfully.
- Full JSON Schema and Markdown grammar conformance remain deferred until the repository parser/reference resolver/validator exists.
- Files remain under `migration/intermediate/markdown-drafts/`; no canonical production content was written.

## Continuation
Next batch starts at source entity row 11 in deterministic CSV order. After all 268 drafts exist, run schema validation and identity/reference reconciliation before promotion into `content/taxonomies/`.
