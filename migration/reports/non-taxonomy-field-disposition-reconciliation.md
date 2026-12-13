# Non-taxonomy GraphQL field disposition reconciliation

## Pinned evidence
- Gatsby source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Public Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Source snapshots: `migration/snapshots/source/templates.json` and `migration/snapshots/source/core-and-data-hooks.json`
- Ledger: `migration/mappings/graphql-field-path-ledger.enriched.csv`

## Results
- Previously unresolved non-taxonomy rows assigned dispositions: 214/214.
- All rows now have mapping status, disposition, canonical entity/field, transformation rule, confidence, and database-identity boundary.
- Query connection wrappers: 24 retained as raw transport projections; the `wpPost(slug=topics)` root is mapped to the special `topic_configuration` record.
- Subscription value objects: wrapper projections retained raw; `subscriptionTitle` mapped as a separate value-object field.
- SEO metadata: mapped by owning source object (article, topic configuration, or home/site configuration); aliases and original source paths remain in separate ledger columns.
- FAQ fields: FAQ block/group wrappers retained; `addToBody`, `answerHtml`, and `questionText` mapped to ordered group fields.
- Topic configuration and Gatsby site metadata: mapped from the pinned static-query hooks.
- Database IDs, WordPress column names, defaults, nullability, and FK constraints remain unverified; this is a source-semantic mapping, not a database-schema claim.

## Disposition counts
- `faq_content|direct`: 6
- `faq_content|retained_raw`: 2
- `query_connection|direct`: 1
- `query_connection|retained_raw`: 24
- `seo_metadata|direct`: 94
- `seo_metadata|retained_raw`: 35
- `site_configuration|direct`: 18
- `site_configuration|retained_raw`: 3
- `subscription_settings|direct`: 12
- `subscription_settings|retained_raw`: 12
- `topic_configuration|direct`: 4
- `topic_configuration|retained_raw`: 3

## Rules
- Preserve response aliases and original GraphQL source field paths.
- Keep null, empty string, false, missing, and unqueried states distinct in source payloads.
- Preserve wrappers as raw where flattening would discard ownership or ordering.
- Do not infer database identity from permalink keys, slugs, URIs, titles, or display names.
- Render-time SEO changes remain derived/transformed rules and are not written back as source columns.
