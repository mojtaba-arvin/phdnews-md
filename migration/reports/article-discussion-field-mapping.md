# Article and discussion field disposition reconciliation

## Pinned evidence
- Gatsby source: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Existing source-specific mapping evidence: `article-build-field-map.csv`, `discussion-build-field-map.csv`.
- Source consumers inspected: `templates/post.js`, `core/status-data.js`, `core/topic-data.js`, and `components/comment.js`.

## Exact ledger progress

| Scope | Rows |
|---|---:|
| Existing taxonomy dispositions | 395 |
| Article projections | 162 |
| Discussion-entry projections | 475 |
| **New article/discussion rows mapped** | **637** |
| **Total rows with dispositions** | **1,032 / 1,719** |
| **Remaining unresolved rows** | **687** |

The 637 new rows have 538 direct and 99 retained_raw dispositions, with zero unmapped rows in the article/discussion candidate slice. The map contains explicit canonical entity/field, source operation, source path, response path, disposition, evidence and confidence. The 99 retained_raw rows are intentionally preserved as raw source projections where nested owner/relationship semantics are not yet safe to normalize.

## Entity boundaries
- Article, discussion entry, discussion profile, relationship projection and hashtag reference remain separate canonical entities/value objects.
- Article `author` and discussion `author` projections are retained separately; display names are not join keys.
- Discussion `profile` fields are a distinct source value object, not the WordPress author record.
- `permalinkKey`, parent locators and commented-on locators are Build-visible keys only; database identity/FK validity is not proven.
- Date aliases `dt`, `ud`, and `hm` are kept as distinct GraphQL projections.
- `comment.js` is entirely line-commented in the pinned source and is not counted as active rendering behavior.

## Render-time rules
`migration/mappings/article-discussion-render-derived-field-map.csv` records 15 source-backed transformations:
- Article OG/Twitter images and article JSON-LD are derived from image, author, FAQ, video and site metadata.
- Article canonical URL is derived from `siteUrl + /shared/{permalinkKey}/{slug}/`, not copied from `post.uri`.
- Status title, description, OG/Twitter metadata, breadcrumbs, canonical URL and feeds are derived from current comment content and its commented-on post.
- Topic rendering selects root-topic or reply content based on `hasParent`, creates a route-specific SEO projection and adds root/reply breadcrumb and RSS entries.
- Source SEO/schema values are retained separately from mutated route-specific JSON-LD.

## Remaining work
687 ledger rows remain unresolved: author identity/profile fields (204), relationship projections (147), media renditions (122), non-taxonomy SEO (119), subscription settings (24), query connections (25), topic configuration (7) and site configuration (21). These counts are candidate rows, not independent entities. Database schema/IDs/FKs and reverse validation remain blocked on source database access.
