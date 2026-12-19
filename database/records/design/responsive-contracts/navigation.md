---
id: responsive_contract:navigation
type: responsive_contract
schema_version: 1
name: Legacy PhDNews navigation responsive contract
scope: top navigation and footer
breakpoint_ids:
- design_token:breakpoint.max-width-1300px
- design_token:breakpoint.max-width-436px
- design_token:breakpoint.max-width-490px
- design_token:breakpoint.max-width-666px
- design_token:breakpoint.max-width-900px
rules:
- id: navigation-top_nav_breakpoints_px
  state: documented_behavior
  query: 'top_nav_breakpoints_px: [1300, 666, 436]'
  source_path: migration/intermediate/navigation-structure.json
  line_start: 1
  line_end: 1
  breakpoint_ids:
  - design_token:breakpoint.max-width-1300px
  - design_token:breakpoint.max-width-666px
  - design_token:breakpoint.max-width-436px
  source_excerpt: '{"top_nav_breakpoints_px": [1300, 666, 436]}'
  description: Source-backed navigation responsive breakpoint list.
- id: navigation-footer_column_breakpoints_px
  state: documented_behavior
  query: 'footer_column_breakpoints_px: [900, 490]'
  source_path: migration/intermediate/navigation-structure.json
  line_start: 1
  line_end: 1
  breakpoint_ids:
  - design_token:breakpoint.max-width-900px
  - design_token:breakpoint.max-width-490px
  source_excerpt: '{"footer_column_breakpoints_px": [900, 490]}'
  description: Source-backed navigation responsive breakpoint list.
- id: navigation-footer_copy_hide_breakpoints_px
  state: documented_behavior
  query: 'footer_copy_hide_breakpoints_px: [666, 436]'
  source_path: migration/intermediate/navigation-structure.json
  line_start: 1
  line_end: 1
  breakpoint_ids:
  - design_token:breakpoint.max-width-666px
  - design_token:breakpoint.max-width-436px
  source_excerpt: '{"footer_copy_hide_breakpoints_px": [666, 436]}'
  description: Source-backed navigation responsive breakpoint list.
- id: navigation-footer-action-strip
  state: documented_behavior
  query: 'footer_action_strip: horizontally scrollable at smaller widths'
  source_path: migration/intermediate/navigation-structure.json
  line_start: 1
  line_end: 1
  breakpoint_ids: []
  source_excerpt: '{"footer_action_strip": "horizontally scrollable at smaller widths"}'
  description: Preserve the source-described horizontal scrolling behavior without inferring an undocumented threshold.
- id: navigation-item-active-match
  state: documented_behavior
  query: fw-600 default; non-exact path also active when currentPath includes itemPath
  source_path: gatsby-site/src/components/nav-item.js
  line_start: 1
  line_end: 1
  breakpoint_ids: []
  source_excerpt: '{"active_class": "fw-600 default; non-exact path also active when currentPath includes itemPath", "children": "children override displayed title", "current_path": "decodeURIComponent(currentPath)", "icon_rendering": "preserve complete iconClass within i-R0 i-I ml-6 classes", "match": "exact itemPath match renders native same-page anchor when toId exists; exact match without toId renders button-like span that scrolls to top; otherwise Gatsby Link to itemPath + #toId and state {sts:true}", "source_blob": "14576df8b41fea8b3316d373eed2ae76aaaae23e", "source_file": "gatsby-site/src/components/nav-item.js", "title_fallback": "hoverTitle then itemTitle"}'
  description: Preserve exact-path and containing-path active-state behavior from the source NavItem contract.
provenance:
  origin: legacy_migration
  recorded_at: '2026-12-19T00:00:00Z'
  extraction_run: phdnews-design-system-promotion-build-31e75b2f
  source_repository: p1458/phdnews
  source_commit: 1f40bbc99331b82e53b96a21c5b09a392fe1a2d4
  source_build_commit: 31e75b2f20d89b7b19db34a005246ea83cd8fae3
  source_path: migration/intermediate/navigation-structure.json
  extractor_version: clean-design-system-promoter/1
  mapping_rule_version: design-system-to-canonical/1
legacy:
  source_site_setting_id: site_setting:navigation-responsive-contract
  source_site_setting_path: content/site-settings/navigation-responsive-contract.md
  top_navigation_breakpoints_px: {}
  nav_item_contract:
    source_file: gatsby-site/src/components/nav-item.js
    source_blob: 14576df8b41fea8b3316d373eed2ae76aaaae23e
    current_path: decodeURIComponent(currentPath)
    match: 'exact itemPath match renders native same-page anchor when toId exists; exact match without toId renders button-like span that scrolls to top; otherwise Gatsby Link to itemPath + #toId and state {sts:true}'
    active_class: fw-600 default; non-exact path also active when currentPath includes itemPath
    title_fallback: hoverTitle then itemTitle
    icon_rendering: preserve complete iconClass within i-R0 i-I ml-6 classes
    children: children override displayed title
  no_unobserved_thresholds_inferred: true
---
