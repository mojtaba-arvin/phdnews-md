# Taxonomy Markdown draft extraction — Batch 002

## Scope and pinned evidence
- Source: `p1458/phdnews@1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build: `p1458/phdnews@31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Input index: `migration/intermediate/build-taxonomy-entity-index.csv`
- Input index blob: `9e948cfda31b5ac2af20a89ea1af3b4c8f1fa6d5`

## Batch result
- Source entities covered: rows 11–20 of 268
- Draft records generated: 10
- Categories: 3
- Tags: 7
- Duplicate IDs in batch: 0
- Full-corpus generated ID collision check: 268 unique IDs
- Invalid raw JSON projections: 0

Each document retains the full raw term projection, counts, presentation and SEO values, route observations, and source payload paths. Only source-backed canonical fields are promoted. URI-derived IDs remain provisional and do not claim database identity.

## Validation boundary
- Frontmatter JSON/YAML-subset round-trip and required envelope checks passed.
- Raw projection JSON parsed for every row.
- Full JSON Schema and Markdown grammar validation remain deferred until parser/validator implementation.
- Drafts remain in `migration/intermediate/markdown-drafts/`; no canonical production records were written.

## Continuation
Next batch starts at source entity row 21.
