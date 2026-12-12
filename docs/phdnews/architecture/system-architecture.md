# System architecture

**Status:** Proposed target architecture

## 1. Design goals

- Preserve the full semantic content of the former system, including non-article records and presentation configuration.
- Make the canonical database human-readable, diffable, branchable, and reviewable.
- Support complete reconstruction of routes and dynamic page composition without coupling the database to a specific renderer.
- Keep ingestion, validation, querying, rendering, and delivery independently evolvable.
- Make migration loss-aware and auditable.

## 2. System boundary

The database owns editorial and site-configuration facts: content, taxonomy, authorship, media metadata, navigation, presentation composition, design tokens, advertising configuration, SEO, routing, and their relationships.

The database does not own renderer implementation, runtime secrets, user authentication credentials, ad-network credentials, analytics infrastructure, deployment configuration, or transient request/session state. Where the old project contains behavior in code, preserve its observable contract and configuration as data where appropriate; do not copy executable implementation into Markdown.

## 3. Logical layers

| Layer | Responsibility | Canonical records |
|---|---|---|
| Content | Editorial and structured publishing data | articles, pages, authors, comments, media, FAQs |
| Taxonomy | Classification and topic navigation | categories, tags, topics, vocabularies |
| Presentation | Page composition and reusable UI contracts | pages, layouts, templates, regions, components, widgets, blocks |
| Navigation | Menus and link structures | menus, menu items, breadcrumbs, link groups |
| Advertising | Campaign configuration and rendering placements | advertisers, campaigns, creatives, placements, targeting |
| Design system | Visual language and asset references | tokens, themes, icons, icon maps, typography, breakpoints |
| Site configuration | Global behavior and delivery metadata | settings, locales, SEO defaults, redirects, integrations |
| Relationships | Explicit cross-entity links and ordering | typed edges and membership records |
| Migration evidence | Source traceability and reconciliation | inventories, mappings, manifests, exceptions, reports |
| Generated projections | Optimized read models; never canonical | JSON, JSONL, SQLite, search, route manifests |

## 4. Data flow

1. **Acquire:** capture immutable source snapshots from the legacy database, Gatsby source, public build, static assets, and configuration.
2. **Inventory:** enumerate source tables/columns/rows, source files, components, templates, routes, assets, and build outputs.
3. **Extract:** use source-specific adapters; preserve original identifiers and raw values.
4. **Normalize:** map source records to target entity types and stable IDs without discarding source provenance.
5. **Reconcile:** compare source counts, IDs, relationships, routes, media references, and rendered outputs; classify exceptions.
6. **Serialize:** write canonical Markdown records and binary assets with explicit schema versions.
7. **Validate:** parse, validate schemas, resolve references, check uniqueness, and verify migration invariants.
8. **Project:** produce deterministic indexes and query projections from a pinned Git tree.
9. **Consume:** site renderer, API, search, editorial tools, and AI clients read projections or validated records.

Each stage emits a machine-readable report with source revision, tool version, counts, errors, warnings, and output digests.

## 5. Runtime and performance

Markdown is the authoring and persistence format, not a requirement to parse the whole repository on every request. A build step parses changed records and updates derived projections. Runtime consumers should use generated JSON/JSONL, embedded SQLite, or a search index selected for the workload.

- Use incremental parsing keyed by file digest and schema/parser version.
- Build reverse-reference indexes for incoming relationships.
- Keep full-text search separate from exact ID/reference lookup.
- Use SQLite as an optional materialized read model, not as the source of truth.
- Do not add a distributed database, cache, queue, or service until measured scale or availability requirements justify it.
- Publish projection metadata including source commit SHA, generator version, schema versions, and build timestamp.

## 6. Failure boundaries

A malformed record, unknown schema version, duplicate stable ID, unresolved required reference, or failed reconciliation must fail the relevant validation/build stage. Do not silently drop records or downgrade errors to warnings. Optional fields may be absent; required fields may not. Unknown legacy data is quarantined in migration exceptions until mapped.

## 7. Security and trust

Treat imported HTML, URLs, embeds, media metadata, and user-generated comments as untrusted. Escape content at rendering boundaries, validate URL schemes, restrict remote embeds, and do not execute Markdown directives as code. Secrets and credentials never belong in the repository. Record rights, license, privacy classification, and publication constraints where known.

## 8. Deployment independence

A consumer may build a website, API, static export, or analytical tool from the same canonical repository. No particular framework or hosting provider is part of the storage contract. Renderers are replaceable adapters that implement the versioned presentation and content contracts.
