---
id: migration_exception:f2e9a4dbc717d18feb5fb8b9
type: migration_exception
schema_version: 1
subject_id: menu:footer
source_path: content/menus/footer.md
field_path: items.menu_item:footer-group-02-disclosure-01-link-03.destination.target_id
disposition: unresolved
resolution_status: open
reason: The source target could not be matched to exactly one canonical typed record using its source URI or permalink key. The original destination is retained as an explicit exception.
provenance:
  origin: legacy_migration
  recorded_at: '2026-12-19T00:00:00Z'
  extraction_run: phdnews-navigation-clean-promotion-1
  source_repository: p1458/phdnews
  source_commit: 1f40bbc99331b82e53b96a21c5b09a392fe1a2d4
  source_build_commit: 31e75b2f20d89b7b19db34a005246ea83cd8fae3
  source_path: content/menus/footer.md
  extractor_version: navigation-clean-promoter/1
  mapping_rule_version: navigation-to-canonical/1
legacy:
  menu_item_id: menu_item:footer-group-02-disclosure-01-link-03
  target_id: page:home
  target_type: page_definition
  route_check:
    menu_id: menu:footer
    menu_item_id: menu_item:footer-group-02-disclosure-01-link-03
    target_id: page:home
    source_target_id: page:home
    target_type: page_definition
    route_path: /
    build_path: gatsby-site/public/page-data/index/page-data.json
    exists_in_pinned_build: true
---
