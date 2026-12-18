---
{
  "id": "migration_exception:ad13-active-placement-unconfirmed",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "creative:ad-13",
  "field_path": "placement_ids",
  "disposition": "unresolved",
  "resolution_status": "accepted",
  "reason": "Ad13 is preserved as a native creative and its only observed placement is commented out; no active placement is inferred.",
  "evidence": [
    {
      "source_path": "migration/intermediate/ad-placement-structure.json",
      "locator": "Ad13",
      "note": "only observed placement is inactive"
    }
  ],
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "migration/intermediate/ad-placement-structure.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  }
}
---
