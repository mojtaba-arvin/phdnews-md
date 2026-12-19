---
id: design_token:breakpoint.max-width-768px
type: design_token
schema_version: 1
token_name: breakpoint.max-width-768px
category: breakpoint
value_type: length
value: 768px
description: Active max-width responsive breakpoint extracted from all.module.scss.
source_selector: '@media only screen and (max-width : 768px)'
provenance:
  origin: legacy_migration
  recorded_at: '2026-12-19T00:00:00Z'
  extraction_run: phdnews-design-system-promotion-build-31e75b2f
  source_repository: p1458/phdnews
  source_commit: 1f40bbc99331b82e53b96a21c5b09a392fe1a2d4
  source_build_commit: 31e75b2f20d89b7b19db34a005246ea83cd8fae3
  source_path: gatsby-site/src/components/style-modules/all.module.scss
  extractor_version: clean-design-system-promoter/1
  mapping_rule_version: design-system-to-canonical/1
legacy:
  source_locations:
  - source_path: gatsby-site/src/components/style-modules/all.module.scss
    line: 1364
    selector: '@media only screen and (max-width : 768px)'
    kind: active_media_query_breakpoint
  - source_path: gatsby-site/src/components/style-modules/all.module.scss
    line: 1370
    selector: '@media only screen and (max-width : 768px) and (-webkit-min-device-pixel-ratio: 2), only screen and (max-width : 768px) and (   min--moz-device-pixel-ratio: 2), only screen and (max-width : 768px) and (     -o-min-device-pixel-ratio: 2/1), only screen and (max-width : 768px) and (        min-device-pixel-ratio: 2), only screen and (max-width : 768px) and (                min-resolution: 192dpi), only screen and (max-width : 768px) and (                min-resolution: 2dppx)'
    kind: active_media_query_breakpoint
  extraction_rule: active_media_query_breakpoint
  dimension: max-width
---
