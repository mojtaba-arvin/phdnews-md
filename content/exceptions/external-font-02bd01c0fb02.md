---
{
  "id": "migration_exception:external-font-02bd01c0fb02",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "site_setting:external-font-urls",
  "field_path": "value[5]",
  "disposition": "unavailable",
  "resolution_status": "resolved",
  "reason": "The exact upstream binary is now vendored locally; the original external URL is retained as source evidence and the local asset is linked to the canonical Vazir font family.",
  "evidence": [
    {
      "locator": "https://cdnjs.cloudflare.com/ajax/libs/vazir-font/30.1.0/Vazir-Bold.woff2",
      "note": "external font URL; local binary unavailable"
    },
    {
      "kind": "local_asset",
      "locator": "assets/fonts/vazir/Vazir-Regular.eot",
      "note": "Exact bytes from rastikerdar/vazirmatn v30.1.0 at 68833b2c255d96d38b517acdf327b6367e9e8d67; 100434 bytes; Git blob SHA-1 1359456073c9ba1038c848bbc3f8fafd1653ec93; SHA-256 d9793ae87f3e7d6f420a669dc63af6ba5debd0dfa69dceef8714556dd8b8a4a4; redistributed under SIL Open Font License 1.1."
    }
  ],
  "provenance": {
    "origin": "legacy_migration",
    "recorded_at": "2026-12-18T00:00:00Z",
    "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
    "source_repository": "p1458/phdnews",
    "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
    "source_build_commit": "31e75b2f20d89b7b19db34a005246ea83cd8fae3",
    "source_path": "migration/inventory/assets/remote-creative-asset-snapshot.json",
    "extractor_version": "canonical-markdown-promoter/1",
    "mapping_rule_version": "build-to-canonical/1"
  }
}
---
