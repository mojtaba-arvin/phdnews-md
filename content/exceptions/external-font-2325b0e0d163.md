---
{
  "id": "migration_exception:external-font-2325b0e0d163",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "site_setting:external-font-urls",
  "field_path": "value[3]",
  "disposition": "unavailable",
  "resolution_status": "resolved",
  "reason": "The original external font URL is superseded by the exact locally vendored binary; the face is linked to the canonical Vazir font-family token.",
  "evidence": [
    {
      "locator": "https://cdnjs.cloudflare.com/ajax/libs/vazir-font/30.1.0/Vazir-Regular.ttf",
      "note": "Original external font URL retained as migration evidence; no remote runtime dependency remains."
    },
    {
      "locator": "assets/fonts/vazir/Vazir-Regular.ttf",
      "digest": "7bc35750358416a6a7189b02d39b945605b8f2fc6a425521c41051a0209cb564",
      "note": "Exact upstream v30.1.0 bytes; Git blob SHA-1 7fd8033aecca4c5946ebd91bd3ac8af380839be4; OFL 1.1."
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
