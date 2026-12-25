---
{
  "id": "migration_exception:author-identities-unresolved",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "author:unresolved-graphql-identities",
  "field_path": "legacy.graphql_author_projection",
  "disposition": "unresolved",
  "resolution_status": "open",
  "reason": "204 GraphQL author field occurrences do not expose a stable WordPress user ID in the pinned projection. The source CommentFields fragment selects only author.node.name, and the source Gatsby configuration falls back to a local WPGraphQL endpoint with no reproducible build job; no name-based join or inferred ID is permitted. Resolution requires a rebuilt projection or verified export containing User.databaseId.",
  "evidence": [
    {
      "source_path": "migration/mappings/author-relationship-build-field-map.csv",
      "note": "204 unresolved author projection rows; see author-identity-candidates.jsonl"
    },
    {
      "source_path": "gatsby-site/src/templates/index.js",
      "locator": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
      "note": "The pinned shared CommentFields fragment selects author.node.name only; it does not select id or databaseId."
    },
    {
      "source_path": "gatsby-site/gatsby-config.js",
      "locator": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
      "note": "gatsby-source-wordpress uses WPGRAPHQL_URL or falls back to the local endpoint http://192.168.1.3:8080/graphql; regenerating the projection requires a reachable WordPress GraphQL endpoint."
    },
    {
      "source_path": ".gitlab-ci.yml",
      "locator": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
      "note": "The pinned source CI configuration includes SAST only and has no Gatsby build job that can produce an author projection containing User.databaseId."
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
