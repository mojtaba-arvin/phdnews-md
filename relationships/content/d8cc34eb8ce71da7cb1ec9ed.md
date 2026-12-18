---
{
  "id": "relationship:d8cc34eb8ce71da7cb1ec9ed",
  "type": "relationship",
  "schema_version": 1,
  "relationship_type": "tag_reference",
  "from": {
    "id": "discussion_entry:cc3795",
    "type": "discussion_entry"
  },
  "to": {
    "id": "tag:build-uri-587aa8330faa97193802e291ec4197f2",
    "type": "tag"
  },
  "role": "tag_reference",
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "gatsby-site/public/page-data/status/30601f/page-data.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  },
  "relationship_metadata": {
    "observation_counts_by_ledger": {
      "build_relationship_ledger": 4
    },
    "source_payload_paths": [
      "gatsby-site/public/page-data/status/30601f/page-data.json",
      "gatsby-site/public/page-data/status/4bbab5/page-data.json",
      "gatsby-site/public/page-data/status/cc3795/page-data.json"
    ],
    "evidence_paths": [
      "result.data.status.tags.nodes.uri",
      "result.data.topic.tags.nodes.uri"
    ],
    "source_edge_keys": [
      [
        "discussion_entry",
        "cc3795",
        "tag_reference",
        "hashtag",
        "/hashtags/%d8%aa%d8%a7%d8%ab%db%8c%d8%b1_%d8%b3%d8%a7%d8%a8%d9%82%d9%87_%d8%aa%d8%af%d8%b1%db%8c%d8%b3_%d8%af%d8%b1_%d8%a2%d8%b2%d9%85%d9%88%d9%86_%d8%af%da%a9%d8%aa%d8%b1%db%8c/"
      ]
    ],
    "source_identity_basis": "repository-local ID derived from pinned Build key or taxonomy URI",
    "database_foreign_key_status": "unverified_without_legacy_database_snapshot"
  }
}
---
