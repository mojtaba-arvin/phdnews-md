# Database-only migration scope

## Product boundary

The deliverable is a **Git-based Markdown content database**. The project is not rebuilding the legacy website, Gatsby, a page renderer, or a browser-facing application.

## In scope

- Canonical Markdown records and versioned machine-readable schemas.
- Stable IDs and explicit identity/provenance envelopes.
- Authors and author-to-content references, using source-backed stable identities only.
- Typed relationships (article/category/tag/topic/discussion/reply/media/author and other evidenced entities).
- Forward, reverse, and adjacency indexes generated deterministically from canonical records.
- Referential integrity, type/cardinality constraints, duplicate detection, and explicit exception records.
- Preservation of raw source snapshots and provisional records.
- Reproducible generation and validation from pinned source evidence.

## Explicitly out of scope

- Implementing a website renderer or route runtime.
- Rebuilding Gatsby templates, page layouts, regions, or component rendering.
- Browser/visual parity testing or reproducing the old site's HTML.
- Treating all 421 route/page-data paths as pages that must be rendered.
- Reconstructing frontend runtime behavior except where it supplies evidence for the database's content/configuration model.

## How to treat legacy frontend material

Preserved templates, component snapshots, route payloads, page-data JSON, CSS, fonts, and media are source evidence. Keep only the parts required to model content, metadata, taxonomy, navigation, advertising/configuration, and relationships. Their existence does not create a renderer deliverable.

## Completion gates

1. All supported canonical record types have versioned schemas.
2. Eligible source entities are generated as canonical Markdown records; unresolved identities remain explicitly provisional or exceptional.
3. Authors are represented without name-based joins or invented database IDs.
4. Every evidenced relationship is represented exactly once or has a documented exception.
5. Forward/reverse indexes agree and all references satisfy type and integrity rules.
6. Clean regeneration is deterministic and validated with repository-local tests.
7. The checkpoint reports exact completed counts and unresolved external-evidence dependencies.

## External evidence boundary

Missing legacy database snapshots, schema, or GraphQL results may prevent assigning original database IDs or proving certain author foreign keys. They do not prevent creating stable repository-local IDs, preserving author candidate records, generating typed relationships where endpoints are known, or recording explicit exceptions. Never fabricate legacy IDs.
