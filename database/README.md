# PhDNews Markdown Database

**Status:** Canonical article, author, media, taxonomy, discussion, navigation, design, advertising, and selected site-setting records are implemented and validated; the full database migration remains in progress. This directory is the renderer-independent source of truth for record families that have passed their promotion gates.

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

The canonical database contains 1,037 typed records: 723 record-family records and 314 typed relationships. The record-family inventory comprises 382 core records (33 articles, three authors, 78 media assets, 255 tags, and 13 categories), 45 discussions, four menus, 154 icons, one icon map, 10 explicit unresolved-destination exceptions, 61 design tokens, one theme, two responsive contracts, 14 advertising creatives, 38 advertising placements, and 11 selected site identity/social/feed settings. The 314 typed relationships comprise 193 navigation, 83 design-system, and 38 advertising relationships under `database/relationships/`. The consolidated canonical inventory and validation are recorded in [database-acceptance.json](../migration/reports/database-acceptance.json); the [clean-database-promotion.json](../migration/reconciliation/clean-database-promotion.json) remains the core promotion report and is not the final all-family count. All 268 taxonomy terms are represented. Forty-six taxonomy descriptions were converted to Markdown and promoted (45 new taxonomy records plus one description added to the existing canary). The selected site settings are the source-backed site URL/name/image, domain, social profiles, RSS output names, and RSS item limit. The remaining renderer-specific site-setting contracts remain migration evidence or are represented by dedicated design/runtime contracts; they are not Gatsby runtime dependencies. The deterministic promotion reports retain the pinned source/build revisions and input digests.

Navigation promotion accounts for all 47 menu items and 24 active `NavItem` call sites. It preserves 40 active and seven commented-out items, validates all 34 internal destinations against the pinned 421-route Build manifest, and resolves all 68 used icon classes against the 154 source glyph mappings. The 10 destination exceptions are the home/topics page targets, which do not yet have canonical page-definition records; they do not represent missing Build routes. No icon exceptions remain. One duplicate sibling-position group was normalized in stable extraction order while retaining each original position in legacy metadata.

The clean database, navigation, and design-system promotion validators report zero schema errors and zero dangling typed references. Article records remain in draft status for editorial review. Media records preserve source identity and rights/provenance metadata; unresolved renditions and external media exceptions remain documented rather than guessed. The navigation projection helper produces a typed menu tree only; the responsive contracts preserve source CSS behavior without generating HTML or reintroducing Gatsby as a runtime dependency. See [the database work plan](../docs/phdnews/database-work-plan.md) for remaining migration gates.


### Reproducing navigation promotion

The source-pinned navigation report is available at [navigation-promotion-report.json](../migration/reconciliation/navigation-promotion-report.json), and the design-system report at [design-system-promotion-report.json](../migration/reconciliation/design-system-promotion-report.json). Re-run its deterministic stages with:

- `make navigation-promotion-dry-run`
- `make navigation-promote`
- `make navigation-promotion-check`
- `make design-system-dry-run`
- `make design-system-promote`
- `make design-system-check`

The reports record the 47 menu items, 24 active call sites, 34 internal route checks against the 421-file Build manifest, exact source-identity destination remapping, 10 page-definition exceptions, 61 design tokens, 17 active width breakpoints, two responsive contracts, and 83 design-system relationships. The promoter refuses ambiguous canonical target matches and does not alter the extraction tree.
