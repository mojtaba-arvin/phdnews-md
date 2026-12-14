# Markdown storage and schema contract

**Status:** Versioned v1 record and block schemas are defined. Parser, reference resolver, and conformance tests remain required before production records are written at scale.

## 1. Canonical record format

The v1 frontmatter and block contracts are defined in [schemas/phdnews](../../../schemas/phdnews/README.md). The versioned Markdown body grammar and canonical directory layout are specified in [Markdown grammar v1](markdown-grammar-v1.md).

One logical entity per UTF-8 `.md` file, using YAML frontmatter for compact metadata and Markdown body for prose and structured directives. Keep binary assets outside Markdown. Use LF line endings and deterministic serialization.

Example:

```markdown
---
id: article:01JEXAMPLE
type: article
schema_version: 1
body_grammar_version: 1
status: published
slug: example-story
title: Example story
locale: en
source_ids:
  wordpress_post: "4812"
provenance:
  extraction_run: migration-run:2026-01
  source_snapshot: legacy-db:sha256:...
  source_location: posts/4812
---

# Example story

Editorial prose.

::: image
media_id: media:01JIMAGE
alt: Descriptive alternative text
caption: Optional caption
:::

::: related-content
items:
  - article:01JRELATED
:::
```

The v1 grammar and its current status are specified in [Markdown grammar v1](markdown-grammar-v1.md). It remains proposed until the parser and conformance fixtures pass.

## 2. Frontmatter/body boundary

Frontmatter contains identity, type, lifecycle, routing, compact references, provenance, and fields frequently needed for indexing. Body contains long-form prose and ordered rich content blocks. Avoid duplicating the same value in frontmatter and body. Complex nested page composition belongs in structured directives in the same file or a clearly defined adjacent record—not a proliferation of one JSON file per tiny object.

## 3. Canonical directory layout

The v1 layout and record placement rules are specified in [Markdown grammar v1](markdown-grammar-v1.md). Create only directories backed by an evidenced record family; do not create speculative empty collections.

## 3a. Logical directory layout

```text
content/
  articles/ pages/ authors/ comments/ replies/
  categories/ tags/ topics/ media/ documents/
  structured/                 # FAQ, quote, source, subscription, etc.
presentation/
  pages/ layouts/ templates/ regions/
  components/ widgets/ blocks/ page-rules/
navigation/
  menus/ menu-items/ breadcrumbs/ link-groups/
advertising/
  advertisers/ campaigns/ creatives/ placements/ targeting/
design-system/
  tokens/ themes/ icons/ icon-maps/ assets/
site/
  settings/ metadata/ localization/ redirects/ seo/ integrations/ policies/
relationships/
  content/ taxonomy/ navigation/ media/ presentation/ advertising/
schemas/
  entities/ components/ layouts/ blocks/ relationships/ common/
indexes/                       # generated only; see .gitignore/build policy
migration/
  source-inventory/ source-snapshots/ field-mappings/
  extraction-manifests/ reconciliation/ exceptions/ reports/
assets/                        # binary assets or pointers with integrity metadata
database/
  DATABASE.md ENTITY-MODEL.md PRESENTATION-MODEL.md
  RELATIONSHIP-MODEL.md STORAGE-CONTRACT.md VERSIONING.md
```

Choose one canonical home for each record type; the diagram is a logical target, not a requirement to create every empty directory at once.

## 4. Naming and paths

Use stable, filesystem-safe filenames derived from immutable IDs or an explicit deterministic ID-to-path mapping. Do not use mutable titles as filenames. Slugs are stored as metadata. Avoid case-only path distinctions. A record's path may change without changing its ID; generated indexes resolve ID to path.

## 5. Schema validation

Use the versioned JSON Schemas under [schemas/phdnews](../../../schemas/phdnews/README.md) for the initial record families and shared primitives. Validate:
- required envelope and entity-specific fields;
- types, enums, formats, and bounded strings/arrays;
- uniqueness of IDs and aliases in their namespaces;
- allowed reference target types and cardinalities;
- directive names, nesting, and props schemas;
- supported schema/component versions;
- safe URL schemes and asset paths;
- provenance completeness for migrated records.

Unknown fields are rejected by default. A namespaced `extensions` map is the controlled escape hatch. Schema changes require migration rules and fixtures.

## 6. Reference resolution

References use stable IDs. The validator builds an ID registry, resolves every internal edge, checks target type and cardinality, and reports source file/field for failures. External URLs are typed external references and are not mistaken for internal IDs. Generate reverse indexes from canonical edges.

## 7. Versioning and evolution

Distinguish:
- `schema_version`: entity data contract version;
- `body_grammar_version`: Markdown/directive grammar version;
- component definition version: renderer props/slots contract;
- directive grammar version: parser syntax contract;
- generator version: projection implementation;
- migration mapping version: source-to-target transformation contract.

Do not conflate these versions. Breaking schema changes require an explicit migration, dual-read window only when justified, fixture coverage, and a documented compatibility range. Never silently reinterpret an old record under a new incompatible schema.

## 8. Generated projections

Generated indexes and projections include ID/path maps, route maps, taxonomy membership, relationship adjacency/reverse maps, media usage, component registry, menu trees, sitemap/RSS inputs, and search documents. SQLite is optional and generated from canonical records. Generated files carry source commit, schema/parser/generator versions and are reproducible; hand edits are overwritten and prohibited.

## 9. Git and repository scale

Git history is the audit log for canonical text/config. Large binary assets may exceed practical Git limits; measure total bytes and change frequency. Use Git LFS or an external content-addressed asset store only when justified, while retaining checksums, immutable identifiers, rights, and provenance in Markdown. The database must remain usable from a clean checkout with documented tooling.

## 10. Serialization determinism

Sort map keys and generated collections consistently; use explicit ordering fields for user-visible order; normalize timestamps to ISO 8601 with timezone; preserve original raw timestamps in provenance when normalization changes representation. Ensure repeated parse/serialize cycles are idempotent and do not create noisy diffs.
