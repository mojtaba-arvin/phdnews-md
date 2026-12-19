# PhDNews Markdown Database — Architecture

**Status:** Proposed target architecture; implementation and legacy reconciliation are separate workstreams.  
**Scope:** The Git-based content database and the contracts required to reconstruct the PhDNews publishing experience.  
**Canonical source:** This repository. The legacy project is evidence, not the target's runtime dependency.

## Purpose

Replace the former relational content store with a reviewable, versionable, portable Markdown database while retaining enough structured information to reconstruct both content and its presentation. The database must represent not only articles and taxonomies, but also dynamic pages, layouts, navigation, icons, advertising, widgets, design tokens, media, SEO, and the behavior contracts needed by renderers.

## Architecture at a glance

```text
Legacy sources (database exports, Gatsby source, public build, assets)
        |
        v
Inventory -> extraction adapters -> normalized migration records
        |                                |
        v                                v
Evidence + provenance              reconciliation + exceptions
                                         |
                                         v
                         Canonical Markdown + YAML + blocks
                                         |
                            parse / schema / reference validation
                                         |
                           deterministic derived projections
                          /             |               \
                     JSON/JSONL       SQLite         search index
                          \             |               /
                           site / API / tools / AI consumers
```

Git and Markdown are the system of record. Generated files and databases are disposable projections and must be reproducible from a pinned repository revision.

## Documents

| Document | Authority |
|---|---|
| [System architecture](architecture/system-architecture.md) | Boundaries, layers, data flow, runtime |
| [Domain model](architecture/domain-model.md) | Entities, fields, identities, relationships |
| [Presentation model](architecture/presentation-model.md) | Pages, layouts, components, navigation, ads, design |
| [Storage contract](architecture/storage-contract.md) | Markdown syntax, frontmatter, blocks, schemas, versioning |
| [Migration and evidence](architecture/migration-and-evidence.md) | Source inventory, extraction, provenance, reconciliation, acceptance |
| [SEO route metadata contract](seo-route-metadata-contract.md) | Source-backed route metadata, canonical URL normalization, sitemap/RSS eligibility, and comparison evidence |
| [Architecture decisions](architecture/decisions/README.md) | Decision register and ADRs |

## Status vocabulary

- **Accepted:** chosen target direction; implementation may still be pending.
- **Proposed:** recommended design awaiting validation against actual source evidence or a concrete implementation.
- **Observed:** directly evidenced in a legacy source/build artifact; cite the artifact and revision.
- **Open:** requires investigation or an explicit owner decision.
- **Superseded:** replaced by a later ADR; retain for history.

Do not silently promote a proposed design into an observed legacy fact. Every migration report must distinguish extracted, inferred, transformed, missing, and unresolved values.

## Non-goals

- Recreating the old relational database as a Markdown-shaped SQL dump.
- Treating Markdown parsing as the query engine for every runtime request.
- Making a particular website framework, hosting provider, database, search engine, or UI renderer mandatory.
- Inventing legacy values where the source is missing or ambiguous.
- Assuming that a public build alone contains all server-side data or runtime behavior.
- Performing the actual full migration as part of this architecture documentation change.

## Governing invariants

1. Stable IDs, not mutable labels or slugs, identify entities.
2. Every relationship is explicit and validated.
3. Source provenance and original values remain traceable.
4. Unknown is represented as unknown; absence is not silently converted to a default.
5. Content, presentation, design, delivery projections, and migration evidence are separate concerns.
6. Renderers interpret versioned contracts; Markdown records do not contain executable code.
7. Generated artifacts are never hand-edited as canonical data.
8. Changes are reviewable, deterministic, and reversible through Git history.
