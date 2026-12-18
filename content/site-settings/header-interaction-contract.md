---
{
  "id": "site_setting:header-interaction-contract",
  "type": "site_setting",
  "schema_version": 1,
  "key": "header_interaction_contract",
  "value_type": "object",
  "value": {
    "controls": [
      {
        "kind": "home_navigation",
        "behavior": "on home goToTop; elsewhere goToHome"
      },
      {
        "kind": "site_name",
        "behavior": "non-home navigates home; secondary about link targets /#about-phdnews; home uses SharpNavigate anchor"
      },
      {
        "kind": "menu_toggle",
        "behavior": "independent menu visibility state via TogglePostAction"
      },
      {
        "kind": "options_toggle",
        "behavior": "independent options visibility state via TogglePostAction"
      },
      {
        "kind": "back",
        "condition": "location.state.key.length is truthy",
        "behavior": "navigate(-1)"
      },
      {
        "kind": "refresh",
        "condition": "poll #___gatsby data-update-available marker every 1 second; show when true",
        "behavior": "reload page"
      },
      {
        "kind": "share",
        "behavior": "TwitterShare uses computed shareUrl"
      },
      {
        "kind": "copy_link",
        "behavior": "CopyText copies same shareUrl; initial='کپی کردن لینک'; success='با موفقیت کپی شد!'; icon='i-lk'"
      }
    ],
    "social_links": [
      {
        "platform": "linkedin",
        "url": "https://www.linkedin.com/company/phdnews/"
      },
      {
        "platform": "instagram",
        "url": "https://www.instagram.com/phdnews.ir/"
      }
    ],
    "share_url_rule": "siteUrl + (explicit sharePath when supplied, otherwise decoded currentPath)"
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
    "evidence_type": "top_navigation_controls"
  }
}
---
