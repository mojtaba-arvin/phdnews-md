---
{
  "id": "relationship:823b9c3fb348aa13aaebdcba",
  "type": "relationship",
  "schema_version": 1,
  "relationship_type": "commented_on",
  "from": {
    "id": "discussion_entry:ae4527",
    "type": "discussion_entry"
  },
  "to": {
    "id": "source_record:wp-post-964e",
    "type": "source_record"
  },
  "role": "commented_on",
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "gatsby-site/public/page-data/status/ae4527/page-data.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  },
  "relationship_metadata": {
    "observation_counts_by_ledger": {
      "build_relationship_ledger": 3
    },
    "source_payload_paths": [
      "gatsby-site/public/page-data/status/ae4527/page-data.json",
      "gatsby-site/public/page-data/status/e9832a/page-data.json"
    ],
    "evidence_paths": [
      "result.data.status.co.node.pk",
      "result.data.topic.co.node.pk"
    ],
    "source_edge_keys": [
      [
        "discussion_entry",
        "ae4527",
        "commented_on",
        "article",
        "964e"
      ]
    ],
    "source_identity_basis": "repository-local ID derived from pinned Build key or taxonomy URI",
    "database_foreign_key_status": "unverified_without_legacy_database_snapshot"
  }
}
---
