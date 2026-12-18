---
{
  "id": "migration_exception:private-wordpress-source-endpoint-withheld",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "site_setting:wordpress-source-endpoint",
  "field_path": "gatsby_source_wordpress.url",
  "disposition": "withheld",
  "resolution_status": "accepted",
  "reason": "A local/private WordPress GraphQL source endpoint is present in source build configuration. Its value is intentionally excluded from the public canonical database; deployments must provide their endpoint through environment configuration.",
  "evidence": [
    {
      "source_path": "gatsby-site/gatsby-config.js",
      "note": "private/local source endpoint value withheld from canonical public records"
    }
  ],
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "gatsby-site/gatsby-config.js",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  }
}
---
