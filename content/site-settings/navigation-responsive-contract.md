---
{
  "id": "site_setting:navigation-responsive-contract",
  "type": "site_setting",
  "schema_version": 1,
  "key": "navigation_responsive_contract",
  "value_type": "object",
  "value": {
    "top_navigation_breakpoints_px": {},
    "footer_breakpoints_px": {
      "top_nav_breakpoints_px": [
        1300,
        666,
        436
      ],
      "footer_column_breakpoints_px": [
        900,
        490
      ],
      "footer_copy_hide_breakpoints_px": [
        666,
        436
      ],
      "footer_action_strip": "horizontally scrollable at smaller widths"
    },
    "nav_item_contract": {
      "source_file": "gatsby-site/src/components/nav-item.js",
      "source_blob": "14576df8b41fea8b3316d373eed2ae76aaaae23e",
      "current_path": "decodeURIComponent(currentPath)",
      "match": "exact itemPath match renders native same-page anchor when toId exists; exact match without toId renders button-like span that scrolls to top; otherwise Gatsby Link to itemPath + #toId and state {sts:true}",
      "active_class": "fw-600 default; non-exact path also active when currentPath includes itemPath",
      "title_fallback": "hoverTitle then itemTitle",
      "icon_rendering": "preserve complete iconClass within i-R0 i-I ml-6 classes",
      "children": "children override displayed title"
    }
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
    "source_path": "migration/intermediate/navigation-structure.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  },
  "legacy": {
    "evidence_type": "navigation_structure"
  }
}
---
