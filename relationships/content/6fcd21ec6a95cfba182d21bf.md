---
{
  "id": "relationship:6fcd21ec6a95cfba182d21bf",
  "type": "relationship",
  "schema_version": 1,
  "relationship_type": "has_topic",
  "from": {
    "id": "category:build-uri-83eb290f35f2c07c9962fbab362c221b",
    "type": "category"
  },
  "to": {
    "id": "discussion_entry:7a014f",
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
    "source_path": "gatsby-site/public/page-data/channels/phd-interview/page-data.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  },
  "relationship_metadata": {
    "observation_counts_by_ledger": {
      "taxonomy_membership_ledger": 1
    },
    "source_payload_paths": [
      "gatsby-site/public/page-data/channels/phd-interview/page-data.json"
    ],
    "evidence_paths": [
      "result.data.tp.topics[].pk"
    ],
    "source_edge_keys": [
      [
        "category",
        "/channels/phd-interview/",
        "has_topic",
        "discussion_entry",
        "7a014f"
      ]
    ],
    "source_identity_basis": "repository-local ID derived from pinned Build key or taxonomy URI",
    "database_foreign_key_status": "unverified_without_legacy_database_snapshot"
  }
}
---
