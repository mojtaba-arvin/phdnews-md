# PhDNews canonical Markdown schemas

These JSON Schemas define the first versioned frontmatter and typed-block contracts. They are target contracts, not claims that legacy database columns or IDs have been verified.

## Files

| Schema | Purpose |
|---|---|
| `record-envelope-v1.schema.json` | Shared identity, type, version, provenance, references, and extension envelope |
| `article-v1.schema.json` | Article-specific frontmatter |
| `discussion-entry-v1.schema.json` | Comment/reply identity, parent/root references, and author projection boundary |
| `relationship-v1.schema.json` | Typed directed relationship records with explicit endpoints and ordering |
| `author-v1.schema.json` | Author profile and identity-status contract; display names are not join keys |
| `taxonomy-term-v1.schema.json` | Category, tag, and topic records with explicit parent IDs |
| `media-asset-v1.schema.json` | Backward-compatible media records awaiting migration |
| `media-asset-v2.schema.json` | Canonical media metadata, integrity, rights, and rendition variants without local filesystem locators |
| `record-envelope-v2.schema.json` | Version-2 record envelope; media provenance excludes source-local paths |
| `page-definition-v1.schema.json` | Route-to-layout/template composition and ordered component instances |
| `component-definition-v1.schema.json` | Versioned renderer key, props, slots, and compatibility contract |
| `menu-v1.schema.json` | Ordered navigation items with typed internal/external destinations |
| `block-v1.schema.json` | Versioned props contracts for image, quote, table, embed, FAQ, related content, subscription, source, form, gallery, and untrusted legacy HTML blocks |
| `advertiser-v1.schema.json`, `campaign-v1.schema.json`, `creative-v1.schema.json`, `placement-v1.schema.json` | Advertising identities, campaign status, creative payloads, and conditional placements |
| `design-token-v1.schema.json`, `theme-v1.schema.json` | Design token values and theme-to-token assignments |
| `icon-v1.schema.json`, `icon-map-v1.schema.json` | Icon assets and semantic icon mappings |
| `site-setting-v1.schema.json` | Typed global, locale, route, and component settings |
| `migration-exception-v1.schema.json` | Explicit unresolved, ambiguous, unavailable, and conflicting migration evidence |
| `source-record-v1.schema.json` | Source-backed auxiliary records that are referenced by content but are not ordinary articles (for example the special discussion container) |

## Normative rules

- Every canonical record has an immutable type-prefixed `id`, a `type`, a versioned schema, and a provenance envelope. Current media assets use `schema_version: 2`; other current record families remain on v1.
- A migrated record's provenance includes the pinned source repository/commit, extraction run, extractor version, and mapping-rule version.
- Every internal reference uses a stable ID and an explicit expected type. Display names, slugs, permalinks, and URLs are not identity keys.
- The Markdown body is outside the frontmatter schema and is governed by [Markdown grammar v1](../../docs/phdnews/architecture/markdown-grammar-v1.md).
- Unknown source values remain under an explicitly namespaced `extensions` or migration manifest until mapped. Do not silently drop them or promote them to canonical fields without evidence.
- Media v2 exposes `source_url` only when a genuine public URL is known. Local build inputs and exact source paths are stored in the noncanonical `migration/manifests/media-asset-build-inputs.json`, keyed by media asset ID; canonical consumers must not read filesystem paths from media records.
- The discussion schema allows an unresolved or unexposed author identity. A display name/profile projection is not a stable author key.
- Typed blocks are declarative data. `legacy_html` is marked untrusted and must be sanitized by a renderer.

## Scope boundary

Taxonomy, media, page composition, navigation, advertising, design tokens, themes, icons, site settings, and migration exceptions now have versioned schema contracts. These are target contracts, not evidence that every source field or identity has been reconciled. Unknown values remain in namespaced legacy/extensions fields, and source-dependent IDs remain provisional until authoritative identity evidence exists.

The JSON Schemas do not themselves implement YAML parsing, directive parsing, reference resolution, uniqueness across files, or deterministic projections. Those are validator/parser responsibilities tracked separately.
