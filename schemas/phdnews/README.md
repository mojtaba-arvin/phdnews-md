# PhDNews canonical Markdown schemas

These JSON Schemas define the first versioned frontmatter and typed-block contracts. They are target contracts, not claims that legacy database columns or IDs have been verified.

## Files

| Schema | Purpose |
|---|---|
| `record-envelope-v1.schema.json` | Shared identity, type, version, provenance, references, and extension envelope |
| `article-v1.schema.json` | Article-specific frontmatter |
| `discussion-entry-v1.schema.json` | Comment/reply identity, parent/root references, and author projection boundary |
| `relationship-v1.schema.json` | Typed directed relationship records with explicit endpoints and ordering |
| `block-v1.schema.json` | Versioned props contracts for image, quote, table, embed, FAQ, related content, subscription, source, form, gallery, and untrusted legacy HTML blocks |

## Normative rules

- Every canonical record has an immutable type-prefixed `id`, a `type`, `schema_version: 1`, and a provenance envelope.
- A migrated record's provenance includes the pinned source repository/commit, extraction run, extractor version, and mapping-rule version.
- Every internal reference uses a stable ID and an explicit expected type. Display names, slugs, permalinks, and URLs are not identity keys.
- The Markdown body is outside the frontmatter schema and is governed by [Markdown grammar v1](../../docs/phdnews/architecture/markdown-grammar-v1.md).
- Unknown source values remain under an explicitly namespaced `extensions` or `legacy` object until mapped. Do not silently drop them or promote them to canonical fields without evidence.
- The discussion schema allows an unresolved or unexposed author identity. A display name/profile projection is not a stable author key.
- Typed blocks are declarative data. `legacy_html` is marked untrusted and must be sanitized by a renderer.

## Scope boundary

Schemas for additional entity families (taxonomy, media asset, page composition, navigation, advertising, design tokens, site settings, and migration exceptions) will be added from their reconciled field inventories. This initial set intentionally avoids inventing unverified legacy columns, database constraints, or stable author IDs.

The JSON Schemas do not themselves implement YAML parsing, directive parsing, reference resolution, uniqueness across files, or deterministic projections. Those are validator/parser responsibilities tracked separately.
