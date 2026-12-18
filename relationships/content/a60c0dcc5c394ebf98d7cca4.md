---
{
  "id": "relationship:a60c0dcc5c394ebf98d7cca4",
  "type": "relationship",
  "schema_version": 1,
  "relationship_type": "has_article",
  "from": {
    "id": "category:build-uri-4f612bef39827969ffc170e03e86c230",
    "type": "category"
  },
  "to": {
    "id": "article:48ce",
    "type": "article"
  },
  "role": "has_article",
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "gatsby-site/public/page-data/channels/phd-test/page/5/page-data.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  },
  "relationship_metadata": {
    "observation_counts_by_ledger": {
      "taxonomy_membership_ledger": 1
    },
    "source_payload_paths": [
      "gatsby-site/public/page-data/channels/phd-test/page/5/page-data.json"
    ],
    "evidence_paths": [
      "result.data.pq.posts[].pk"
    ],
    "source_edge_keys": [
      [
        "category",
        "/channels/phd-test/",
        "has_article",
        "article",
        "48ce"
      ]
    ],
    "source_identity_basis": "repository-local ID derived from pinned Build key or taxonomy URI",
    "database_foreign_key_status": "unverified_without_legacy_database_snapshot"
  }
}
---
