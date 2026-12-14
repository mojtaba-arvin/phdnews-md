# Taxonomy Markdown draft extraction — Batch 001

## Scope and pinned evidence

- Source repository: `p1458/phdnews`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Input index: `migration/intermediate/build-taxonomy-entity-index.csv`
- Input index blob: `9e948cfda31b5ac2af20a89ea1af3b4c8f1fa6d5`

## Batch result

- Source taxonomy entities: 268
- Draft records generated: 10 (rows 1–10)
- Categories: 10
- Tags: 0
- Duplicate generated IDs: 0
- Invalid raw JSON projections: 0
- Missing display names or slugs in this batch: 0

Each draft preserves its complete original GraphQL term projection, raw counts, presentation values, SEO object, route observations, and source payload paths. The canonical fields map only source-backed values: name, slug, description, URI locator, SEO title, and SEO meta description. Source canonical URLs and render-mutated SEO values remain in the raw projection; no rendered URL is promoted to canonical metadata.

## Identity boundary

The ID is a deterministic provisional migration ID derived from the typed pinned-Build URI locator. It is not represented as a WordPress database ID. The original URI remains separately recorded as `uri_locator`; the database identity flag remains false. No display-name join or inferred parent relationship was created.

## Validation boundary

- All ten frontmatter documents serialize as JSON, which is a YAML 1.2 subset, and round-trip through JSON parsing.
- Required envelope fields and the stable-ID pattern were checked.
- Every raw term projection parsed successfully.
- Full JSON Schema validation and Markdown grammar conformance are deferred until the repository parser/reference resolver/validator exists.
- Files are stored under `migration/intermediate/markdown-drafts/`; no canonical production content was written.

## Continuation

Next batch starts at source entity row 11 and continues in deterministic CSV order. After all 268 drafts exist, run schema validation and identity/reference reconciliation before promoting any record into `content/taxonomies/`.
