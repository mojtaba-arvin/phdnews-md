# Canonical entity model

**Status:** Initial target model; field-level mappings remain subject to source reconciliation.

## Editorial domain

- **Article:** title, slug/route aliases, lifecycle, locale, timestamps, excerpt, body, SEO metadata, authorship, taxonomy memberships, media usage, and typed content blocks.
- **Page:** editorial or informational page content, distinct from a renderer's page composition.
- **Author:** stable identity, display profile, biography, attribution, and public links. Display names are not identity keys.
- **Discussion entry:** topic, comment, or reply with explicit parent/root identity, target entity, author identity status, moderation state, and timestamps.
- **Document:** source-backed downloadable or reference document with media integrity and rights metadata.

## Taxonomy domain

Category, tag, and topic are separate entity types. Each has a stable ID, locale-aware labels, slug aliases, optional description, hierarchy where evidenced, and source identifiers. Membership is represented by typed relationships rather than copied labels.

## Media domain

A media asset is a logical entity independent of its storage location or rendition. Preserve MIME type, checksum, dimensions/duration, alt text, caption, credit, rights/license, source identifiers, and rendition relationships. Binary data does not belong inside Markdown frontmatter.

## Presentation domain

Presentation data is retained because it is part of the site's configurable information, but it is not coupled to a renderer implementation:

- page definitions and route matching;
- layouts and named regions;
- component definitions as declarative, versioned contracts;
- component instances and widget configurations;
- navigation menus and ordered menu items;
- advertising advertisers, campaigns, creatives, placements, and targeting rules;
- design tokens, themes, icons, and icon maps;
- site settings, localization, redirects, and SEO defaults.

Renderer code, JavaScript/React components, Gatsby page templates, CSS module implementations, and Fastfeed/Astra runtime code are not database entities. The database may describe supported component contracts as data, but executable implementations live in consumer projects.

## Provenance and identity

Every imported record must retain:
- canonical stable ID;
- source system and original source key(s);
- source repository and immutable source commit/build or snapshot identity;
- extraction run and extractor version;
- mapping-rule version;
- reconciliation decision and evidence when a transformation or merge occurs.

A source key may be retained as an alias, but must not be mistaken for a universal primary key. Missing or uncertain identity remains explicitly unresolved.

## Relationship model

Relationships are first-class records when they are many-to-many, ordered, temporal, attributed, or otherwise carry their own semantics. Each relationship has a stable ID, typed relation, typed source and target endpoints, optional position/role/locale/validity, and provenance. Simple scalar references may remain in frontmatter when the schema defines cardinality.

Required invariants:
- unique canonical IDs;
- exact target type and cardinality for every internal reference;
- acyclic parent graphs for taxonomy, navigation, and discussion;
- deterministic ordering for ordered relationships;
- no dangling references;
- no inferred joins from display names or mutable slugs;
- reverse indexes generated from canonical relationships.

## Exclusions

Do not carry forward legacy GraphQL response shapes, Gatsby page-data wrappers, generated class names, raw React props, HTML presentation wrappers, or build-only cache fields as canonical domain fields. Preserve them in migration evidence only when needed to explain a mapping, unresolved value, or source discrepancy.
