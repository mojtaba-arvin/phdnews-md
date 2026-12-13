# Author and relationship field mapping

## Scope and pinned evidence
- Gatsby source: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Existing relationship ledger: `migration/mappings/build-evidence-relationship-ledger.deduplicated.csv`.

## Author projection
- 204 GraphQL author-candidate occurrences across 70 unique source paths are mapped.
- The selected author GraphQL projection exposes `WpUser.node.name` and a nested profile object, but no stable user `id` or `databaseId` field.
- `name` maps to `author_projection.display_name` only. It is not a join key.
- Profile values (profile name, headline, icon/avatar classes, royalty flag, four avatar URL variants, Twitter and Instagram) map to a distinct `author_projection.profile.*` value object.
- Complete WpUser/profile wrappers are retained raw alongside the mapped leaves. No author records are deduplicated by display name.

## Relationship projections
- 147 relationship-candidate occurrences across 67 unique source paths are mapped.
- 111 fields belong to commented-on article target projections; 24 to parent discussion target projections; 12 are root relationship wrappers.
- Target URI, slug and permalink key remain source locators, not verified database identifiers. Nested target projections remain separate from the source discussion entry.
- Relationship edge evidence remains 467 unique Build edges: `commented_on` 45, `parent` 14, `tag_reference` 363, `thread_root` 45.
- All 45 `commented_on` edges target the special `topics` post key `964e`; all 14 parent edges resolve to one of the 31 root topic keys in Build evidence. Database FK validation is not claimed.

## Exact ledger progress

| Scope | Rows |
|---|---:|
| Total enriched GraphQL ledger | 1,719 |
| Previously mapped taxonomy/article/discussion fields | 1,032 |
| New author and relationship rows | 351 |
| **Total rows with dispositions** | **1,383 / 1,719** |
| **Remaining unresolved** | **336** |

The 351 new rows have 1077 direct and 270 retained_raw dispositions across the full ledger totals shown in the profile. The author/relationship slice has zero unmapped rows. The remaining 336 rows are explicitly grouped in the machine-readable profile: media renditions 122, non-taxonomy SEO 129, subscription settings 24, query connections 25, FAQ 8, topic configuration 7 and site configuration 21.

## Identity and evidence limits
- No stable author ID was selected; display-name joins are prohibited.
- Profile objects are not identity records.
- Commented-on and parent target projections are Build evidence, not database FK proof.
- URI/slug/permalink keys remain distinct.
- Full database schema, IDs and referential constraints still require a pinned database dump/schema source.
