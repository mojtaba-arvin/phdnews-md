---
{
  "id": "migration_exception:external-font-02bd01c0fb02",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "site_setting:external-font-urls",
  "field_path": "value[5]",
  "disposition": "unavailable",
  "resolution_status": "resolved",
  "reason": "The original external font URL is superseded by the exact locally vendored binary; the face is linked to the canonical Vazir font-family token.",
  "evidence": [
    {
      "locator": "https://cdnjs.cloudflare.com/ajax/libs/vazir-font/30.1.0/Vazir-Bold.woff2",
      "note": "Original external font URL retained as migration evidence; no remote runtime dependency remains."
    },
    {
      "locator": "assets/fonts/vazir/Vazir-Bold.woff2",
      "digest": "3b2277e82a583c9f91de41aa9e198a14d7ef7f4ccd04828abdd623acd116a88b",
      "note": "Exact upstream v30.1.0 bytes; Git blob SHA-1 f6789731d49013e1b7c4aaf07ba345b733960061; OFL 1.1."
    }
  ],
  "provenance": {
    "origin": "editorial",
    "recorded_at": "2026-12-20T10:57:33+04:00",
    "extractor_version": "phdnews-font-asset-vendor/1",
    "mapping_rule_version": "font-family-to-media-asset/1",
    "notes": [
      "Links the preserved Vazir font-family token to exact local Regular and Bold font faces."
    ]
  }
}
---
