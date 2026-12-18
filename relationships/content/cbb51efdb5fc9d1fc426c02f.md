---
{
  "id": "relationship:cbb51efdb5fc9d1fc426c02f",
  "type": "relationship",
  "schema_version": 1,
  "relationship_type": "has_topic",
  "from": {
    "id": "tag:build-uri-5e4f518c8ba6286a83de4a7d0dd8ea8f",
    "type": "tag"
  },
  "to": {
    "id": "discussion_entry:c960f1",
    "type": "discussion_entry"
  },
  "role": "has_topic",
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "gatsby-site/public/page-data/hashtags/هزینه_دکتری_آزاد_علوم_تحقیقات/page-data.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  },
  "relationship_metadata": {
    "observation_counts_by_ledger": {
      "taxonomy_membership_ledger": 1
    },
    "source_payload_paths": [
      "gatsby-site/public/page-data/hashtags/هزینه_دکتری_آزاد_علوم_تحقیقات/page-data.json"
    ],
    "evidence_paths": [
      "result.data.tp.topics[].pk"
    ],
    "source_edge_keys": [
      [
        "hashtag",
        "/hashtags/%d9%87%d8%b2%db%8c%d9%86%d9%87_%d8%af%da%a9%d8%aa%d8%b1%db%8c_%d8%a2%d8%b2%d8%a7%d8%af_%d8%b9%d9%84%d9%88%d9%85_%d8%aa%d8%ad%d9%82%db%8c%d9%82%d8%a7%d8%aa/",
        "has_topic",
        "discussion_entry",
        "c960f1"
      ]
    ],
    "source_identity_basis": "repository-local ID derived from pinned Build key or taxonomy URI",
    "database_foreign_key_status": "unverified_without_legacy_database_snapshot"
  }
}
---
