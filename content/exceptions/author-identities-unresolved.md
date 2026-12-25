---
{
  "id": "migration_exception:author-identities-unresolved",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "author:unresolved-graphql-identities",
  "field_path": "legacy.graphql_author_projection",
  "disposition": "unresolved",
  "resolution_status": "open",
  "reason": "204 GraphQL author field occurrences do not expose a stable WordPress user ID in the selected pinned projection; no name-based join was performed.",
  "evidence": [
    {
      "source_path": "migration/mappings/author-relationship-build-field-map.csv",
      "note": "204 unresolved author projection rows; see author-identity-candidates.jsonl"
    }
  ],
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "migration/mappings/author-relationship-build-field-map.csv",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  }
}
---
