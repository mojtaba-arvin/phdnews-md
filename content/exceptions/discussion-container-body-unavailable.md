---
{
  "id": "migration_exception:discussion-container-body-unavailable",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "source_record:wp-post-964e",
  "field_path": "body",
  "disposition": "unavailable",
  "resolution_status": "accepted",
  "reason": "The pinned Build projection omits the special topics container post body. The canonical source_record preserves the container identity and marks its body unavailable.",
  "evidence": [
    {
      "source_path": "migration/intermediate/build-discussion-records.json",
      "locator": "964e",
      "note": "container_content_present=false"
    }
  ],
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "gatsby-site/src/templates/status.js",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  }
}
---
