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
      "active media-query breakpoints"
    ],
    "excluded_source_values": "Literal component CSS declarations without a reusable token identity remain preserved in pinned source snapshots; no token identity is inferred for each literal. Vendor SCSS and commented-out media rules are separately inventoried as exclusions.",
    "vendor_exclusions": [
      "FontAwesome 6 vendor SCSS",
      "legacy icon-font SCSS"
    ],
    "style_module_file_count": 1,
    "gatsby_template_count": 13,
    "active_style_module_media_blocks": 25,
    "commented_style_module_media_blocks": 5,
    "active_style_module_width_breakpoints_px": [
      315,
      355,
      370,
      436,
      460,
      468,
      490,
      564,
      666,
      768,
      900,
      1120,
      1180,
      1300,
      1500,
      1720,
      2100
    ],
    "commented_only_widths_px": [
      320,
      618,
      1160
    ],
    "non_width_style_module_media_rules": [
      "retina density 2x",
      "retina density 3x",
      "display-mode standalone"
    ],
    "vendor_media_query_exclusions": [
      "prefers-reduced-motion media query in vendor FontAwesome SCSS"
    ],
    "sizing_tokens": [
      "$page-container-max-width: 1300px",
      "$timeline-container-max-width: 600px"
    ],
    "categories_without_global_source_tokens": [
      "spacing",
      "radius",
      "shadow"
    ]
  },
  "scope": "global",
  "status": "active",
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-19T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "migration/snapshots/source/styles-part-001.json",
    "extractor_version": "clean-design-system-audit/1",
    "mapping_rule_version": "source-style-audit/1"
  },
  "legacy": {
    "evidence_type": "style_system_inventory"
  }
}
---
