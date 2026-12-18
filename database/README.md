# PhDNews Markdown Database

**Status:** Clean database implementation in progress. This directory is the future canonical data store; the existing extracted records are not promoted to it merely by being Markdown files.

## Purpose

This database is the durable, renderer-independent source of truth for PhDNews. It must remain usable without Gatsby, Fastfeed, Astra, a particular website, or a particular runtime. Renderers and build systems consume an immutable database revision; they do not define its data model.

## Separation of concerns

- `database/`: curated canonical Markdown records and typed relationships.
- `migration/`: source inventories, immutable extraction evidence, field mappings, reconciliation decisions, exceptions, and acceptance reports.
- `schemas/`: versioned, renderer-neutral record and relationship contracts.
- `generated/`: disposable indexes and projections, reproducible from a database commit.
- `tools/` and `tests/`: parsers, validators, importers, exporters, and conformance fixtures.

The current top-level `content/` and `relationships/` trees are retained as migration/extraction output until each record family has been reconciled and deliberately imported. They are not silently reclassified as the clean database.

## Target layout

Create only record families supported by source evidence or a concrete domain requirement.

```text
database/
  README.md
  ENTITY-MODEL.md
  STORAGE-CONTRACT.md
  records/
    articles/
    pages/
    authors/
    taxonomy/
      categories/
      tags/
      topics/
    discussions/
    media/
    documents/
    presentation/
      page-definitions/
      layouts/
      components/
      widgets/
    navigation/
      menus/
    advertising/
      advertisers/
      campaigns/
      creatives/
      placements/
    design/
      tokens/
      themes/
      icons/
    site/
      settings/
  relationships/
    content/
    taxonomy/
    media/
    presentation/
    navigation/
    advertising/
```

Binary media bytes are stored separately from Markdown records. Each media record carries stable identity, checksums, rights, provenance, and asset locations.

## Canonical record rules

1. One logical entity per UTF-8 Markdown file.
2. YAML 1.2 frontmatter contains stable identity, type, schema version, lifecycle metadata, typed references, and provenance.
3. Markdown body contains editorial prose and versioned declarative content blocks; no executable code or renderer-specific component source.
4. IDs are immutable and type-prefixed. Titles, slugs, routes, source keys, and URLs are attributes or aliases, never primary identity.
5. Every internal reference resolves to exactly one record of the expected type.
6. Source provenance and unresolved/ambiguous information remain explicit. Unknown values are never guessed or silently discarded.
7. Generated indexes are derived, deterministic, and never hand-edited.
8. Database revisions are consumed by exact Git commit SHA.

## Migration policy

Import is a controlled transformation, not a directory copy. For each source record, the importer must produce one of: accepted canonical record, merged duplicate with retained source aliases, rejected duplicate with rationale, or explicit unresolved exception. Every transformation is repeatable and records source revision, extraction run, mapping version, and decision evidence.

A record family is cut over only after its schema, parser, reference validation, duplicate policy, representative content review, and round-trip tests pass. Until then, extracted source files remain preserved and the clean database remains explicitly incomplete.

## Renderer and build contract

A consumer receives a repository revision or exported snapshot and declares supported schema/body-grammar versions. It may generate HTML, API data, search indexes, feeds, or other projections. A consumer must not write renderer-specific state back into canonical records. Gatsby is not a target dependency. Fastfeed/Astra integration is a separate adapter and must pin the exact database SHA it consumes.

## Current population

The clean taxonomy now contains 223 canonical records: 219 tags and four categories. The 219 tags include the five-record canary and 214 description-free tags from batch 001; four description-free categories were added in category batch 001. See the [canary notes](../docs/phdnews/taxonomy-canary.md), [tag batch report](../migration/reconciliation/taxonomy-tag-batch-001.json), and [category batch report](../migration/reconciliation/taxonomy-category-batch-001.json). Raw legacy projections are excluded. Thirty-six tags and nine categories with HTML descriptions remain held for semantic conversion and internal-link reconciliation.

This first increment establishes the boundary, target format, and a small real-data canary. It does **not** claim that the full dataset has been curated, normalized, moved, or accepted. See [the database work plan](../docs/phdnews/database-work-plan.md) for staged implementation and acceptance gates.
