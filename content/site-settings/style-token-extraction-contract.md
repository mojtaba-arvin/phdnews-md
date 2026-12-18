---
{
  "id": "site_setting:style-token-extraction-contract",
  "type": "site_setting",
  "schema_version": 1,
  "key": "style_token_extraction_contract",
  "value_type": "object",
  "value": {
    "source_style_file_count": 31,
    "application_style_file_count": 9,
    "vendor_style_file_count_excluded": 22,
    "promoted_sources": [
      "Sass variables",
      "CSS custom properties",
      "font-family declarations",
      "media-query breakpoints"
    ],
    "excluded_source_values": "Literal component CSS declarations without a reusable token identity remain preserved in pinned source snapshots; no token identity is inferred for each literal.",
    "vendor_exclusions": [
      "FontAwesome 6 vendor SCSS",
      "legacy icon-font SCSS"
    ]
  },
  "scope": "global",
  "status": "active",
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "migration/snapshots/source/styles-part-001.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  },
  "legacy": {
    "evidence_type": "style_system_inventory"
  }
}
---
