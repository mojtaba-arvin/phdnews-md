# Domain and relationship model

**Status:** Proposed target model; exact field inventory remains subject to source reconciliation.

## 1. Identity rules

Every entity has an immutable, globally unique-within-database `id`. IDs are opaque and stable across title, slug, locale, URL, and folder changes. Recommended form: lowercase type-prefixed identifiers such as `article:01J...` or stable UUID/ULID values. The chosen generator must be deterministic for migration: the same source identity must map to the same target ID on rerun.

Slugs, permalinks, legacy database keys, external IDs, and display names are attributes or aliases, never primary identity. Preserve original IDs in `source_ids` and aliases in `identifiers`.

## 2. Entity catalogue

| Domain | Entity types | Notes |
|---|---|---|
| Editorial | Article, Page, Author, Contributor | Published and draft content; authorship and attribution |
| Taxonomy | Category, Tag, Topic, Vocabulary | Hierarchy, aliases, descriptions, ordering |
| Discussion | Comment, Reply | Parent-child tree, moderation, permalink keys |
| Media | MediaAsset, ImageVariant, Document, Embed | Original asset, variants, dimensions, metadata, rights |
| Structured content | FAQ, FAQGroup, Quote, Table, Form, Source, SubscriptionOffer | Preserve typed blocks and their ordering |
| Site identity | Site, Locale, SiteSetting, Redirect | Global configuration and localization |
| Presentation | PageDefinition, Layout, Template, Region, ComponentDefinition, ComponentInstance, WidgetDefinition, BlockDefinition, PageRule | Dynamic page construction |
| Navigation | Menu, MenuItem, Breadcrumb, LinkGroup | Nested and conditional navigation |
| Advertising | Advertiser, Campaign, Creative, Placement, TargetingRule | Separate creative, schedule, and location |
| Design | DesignToken, Theme, Icon, IconMap, AssetReference | Visual system and legacy mapping |
| Provenance | SourceRecord, ExtractionRun, MappingRule, MigrationException | Traceability and reconciliation |

This catalogue is intentionally broad. Create a record type only when the legacy source or a real target use case requires it; do not generate empty collections for speculative types.

## 3. Common record envelope

All records use a common frontmatter envelope:

- `id`: required stable ID.
- `type`: required discriminator matching the schema.
- `schema_version`: required version of that entity contract.
- `status`: lifecycle state where applicable.
- `created_at`, `updated_at`: source timestamps where available; do not fabricate.
- `locale`: locale identifier where relevant.
- `slug`, `route`: mutable routing/display attributes where applicable.
- `source_ids`: source system and original key(s).
- `provenance`: extraction run, source revision/snapshot, source path/table, and transformation rule.
- `references`: typed stable-ID references where compact frontmatter is appropriate.
- `extensions`: namespaced fields for source-specific data not yet promoted into the common schema.

Do not force every field onto every entity. Entity-specific schemas define required and optional attributes.

## 4. Editorial records

### Article and Page

Preserve, where present: title, short title, slug, permalink, body, excerpt, status, publication and modification timestamps, author/contributor references, featured media, inline media, category/tag/topic membership, reading-time value and its derivation, canonical URL, SEO title/description, Open Graph and Twitter metadata/images, robots directives, breadcrumb data, structured Schema.org data, FAQ content, subscription prompts, related-content references, and original source fields.

Do not recompute or overwrite legacy-derived values without retaining the original value and recording the derivation/version. Keep editorial body content in Markdown with typed blocks for non-prose structures.

### Author and Contributor

Preserve display name, biography, profile media, external links, role, attribution and source identifiers. Personal data must be minimized and access/publication rules retained where evidenced.

### Comments and replies

Preserve comment ID, parent ID, parent permalink key, permalink key, `hasParent`, reply count, comment type, author/display identity, timestamps, body, moderation/status, and source permalink. Represent the tree with explicit `parent_id` and validated reply relationships. A cached reply count is retained as source metadata but can be recalculated and compared.

## 5. Taxonomy

Category, Tag, and Topic are separate entity types even if the old CMS stores them in a shared taxonomy table. Preserve taxonomy namespace, parent hierarchy, slug, description, display order, aliases, and source IDs. Memberships are explicit many-to-many relationships with optional position/role. Never infer taxonomy identity from a label alone.

## 6. Media and documents

A MediaAsset record describes the logical asset; binary bytes live under a deterministic asset path or Git LFS/object storage if repository limits require it. Preserve original filename, MIME type, byte size, checksum, dimensions, duration, alt text, caption, credit, focal point, responsive variants, source URL, rights/license, and usage references where available.

ImageVariant records preserve generated sizes/crops and their source relationship. Do not collapse distinct crops or responsive variants into one URL. External media remains an external reference unless the migration explicitly captures the bytes and has rights to do so.

## 7. Typed relationships

Use explicit edges with fields such as `id`, `type`, `from`, `to`, `role`, `position`, `locale`, `valid_from`, `valid_until`, and provenance. Examples include article-category, article-tag, article-author, article-related-article, page-layout, page-component, menu-parent-item, placement-creative, media-variant-of, and comment-reply-to.

For simple ownership or one-to-many references, an entity may carry a stable ID directly. For ordered, attributed, temporal, or many-to-many relationships, use a dedicated relationship record. The relationship schema defines cardinality and allowed endpoint types.

## 8. Integrity invariants

- IDs are unique across the defined identity namespace.
- Every non-external reference resolves to exactly one record of the expected type.
- Parent graphs (taxonomy, menus, comments) are acyclic unless a specific model explicitly permits cycles.
- Ordered siblings have deterministic positions and stable tie-breakers.
- Deletion of a referenced entity is blocked or requires an explicit tombstone/redirect/replacement policy.
- Reverse indexes are generated, never maintained by hand.
- Missing source values remain absent or explicitly unknown; they are not guessed.
