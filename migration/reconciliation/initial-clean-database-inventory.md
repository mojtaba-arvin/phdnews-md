# Initial inventory of extraction-shaped records

- **Inspected source revision:** `9fddddcd8cc84b5af83b754ce4b1cbf0f22ac8d0`
- **Inventory method:** Git tree enumeration (`GET /git/trees/main?recursive=1`); file counts are exact for the inspected tree.
- **Purpose:** Baseline for clean-database reconciliation, not an acceptance report.

## Record-family counts

| Existing path | Files | Initial interpretation |
|---|---:|---|
| `content/articles/` | 33 | Extracted article records; bodies still include `legacy_html` |
| `content/authors/` | 3 | Source-derived author candidates; some underlying identity dimensions remain unresolved |
| `content/discussions/` | 45 | Extracted topics/comments/replies; parentage and author exposure require reconciliation |
| `content/taxonomies/categories/` | 13 | Category records; descriptions include legacy HTML and source presentation |
| `content/taxonomies/tags/` | 255 | Tag records; source URI-derived IDs and raw SEO/schema payloads |
| `content/documents/` | 1 | Auxiliary source-backed record |
| `content/media-assets/` | 78 | Media metadata records; binaries are separately staged |
| `content/advertising/creatives/` | 14 | Extracted creative records |
| `content/advertising/placements/` | 38 | Extracted placement records |
| `content/menus/` | 4 | Menu configuration candidates |
| `content/pages/` | 2 | Page/presentation candidates |
| `content/design-tokens/` | 46 | Extracted design token candidates |
| `content/themes/` | 1 | Theme candidate |
| `content/icons/` | 155 | Icon records and one legacy mapping record |
| `content/site-settings/` | 28 | Site setting/behavior candidates |
| `content/exceptions/` | 15 | Explicit migration exception records |
| **Total under `content/`** | **730** | Mixed domain, presentation, media, and exception records |

| Other existing path | Files | Initial interpretation |
|---|---:|---|
| `relationships/content/` | 923 | Typed content/taxonomy/media relationship records |
| `relationships/presentation/` | 294 | Typed presentation relationship records |
| `generated/relationships/` | 8 | Derived JSON indexes; never canonical input |
| `migration/assets/legacy/` | 296 | Staged legacy binary assets |
| `migration/intermediate/` | 393 | Intermediate extraction payloads and drafts |
| `migration/inventory/` | 24 | Source and implementation inventories |
| `migration/manifests/` | 9 | Extraction/materialization manifests |
| `migration/mappings/` | 18 | Source-to-target mapping ledgers |
| `migration/snapshots/` | 312 | Source evidence snapshots |
| `migration/reports/` | 259 | Migration reports and validation artifacts |

The current relationship directories contain 1,217 Markdown edge records. The eight JSON relationship indexes are projections and are excluded from canonical record counts.

## Format and quality observations

The following observations were verified by reading representative files from the inspected revision:

1. Article, discussion, author, taxonomy, and media examples use a YAML-compatible JSON object between Markdown frontmatter delimiters. This is machine-readable, but the current serializer emits JSON rather than the intended clean YAML authoring format.
2. Article and discussion examples carry `body_format: legacy_html`; bodies can contain old HTML rather than semantic Markdown.
3. Article records retain large `legacy.raw_non_body_projection` objects, including source GraphQL projections and serialized Schema.org payloads.
4. Category descriptions can contain substantial HTML fragments and links to legacy routes. A description field is not yet a curated category introduction.
5. Tag records preserve source URI locators and serialized SEO/schema data. Source locator identity is useful migration evidence but should not automatically become the final canonical ID strategy.
6. Author records use explicit JSON-LD Person URIs where available, while their legacy WordPress user identity may remain unresolved.
7. Media records describe binaries and multiple renditions; the asset path points into migration staging. Rights, duplicate-byte identity, and final storage policy must be reconciled before cutover.
8. Presentation records (menus, pages, advertising, design tokens, icons, settings, themes) are mixed into the same top-level `content/` tree as editorial content.
9. Migration exceptions are present as records and must be reconciled or explicitly accepted; they must not be hidden by import.

## Initial disposition

| Family | Disposition now | Reason |
|---|---|---|
| Articles | Hold for curated import | HTML-to-Markdown/block conversion and legacy-field minimization required |
| Authors | Hold for identity reconciliation | Only three source candidates; source identities and attribution need validation |
| Discussions | Hold for graph and privacy review | Parent/root/target edges and exposed author identity require validation |
| Categories and tags | Candidate for first clean import after taxonomy audit | Relatively bounded family, but category descriptions and source-derived IDs need normalization |
| Media | Hold for asset reconciliation | Verify bytes/checksums, duplicates, variants, rights, and final asset path |
| Presentation families | Import as separate domains | Must not be mixed into editorial content or tied to Gatsby implementation |
| Relationships | Regenerate from accepted canonical records | Existing edge IDs/endpoints derive from migration identities and must be revalidated |
| Exceptions | Preserve and adjudicate | No exception may disappear without a documented decision |

## What this inventory does not establish

- It does not prove that the source extraction is complete.
- It does not prove that every extracted record is semantically correct or unique.
- It does not prove that the current relationship graph has zero dangling or incorrectly typed edges.
- It does not establish rights to publish every staged binary.
- It does not claim that 730 existing Markdown files constitute the clean database.
- It does not authorize deleting or overwriting extraction evidence.

## Next action

Start with taxonomy reconciliation because its 268 records form a bounded family and are referenced by editorial records. Compare category/tag identities, labels, slugs, descriptions, source URI aliases, duplicate candidates, and membership edges. Then import only accepted taxonomy records into `database/records/taxonomy/` with clean YAML frontmatter and provenance. Do not bulk-copy the source files.
