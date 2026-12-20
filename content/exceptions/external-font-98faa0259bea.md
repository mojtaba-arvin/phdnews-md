---
{
  "id": "migration_exception:external-font-98faa0259bea",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "site_setting:external-font-urls",
  "field_path": "value[2]",
  "disposition": "unavailable",
  "resolution_status": "resolved",
  "reason": "The original external font URL is superseded by the exact locally vendored binary; the face is linked to the canonical Vazir font-family token.",
  "evidence": [
    {
      "locator": "https://cdnjs.cloudflare.com/ajax/libs/vazir-font/30.1.0/Vazir-Regular.woff",
      "note": "Original external font URL retained as migration evidence; no remote runtime dependency remains."
    },
    {
      "locator": "assets/fonts/vazir/Vazir-Regular.woff",
      "digest": "d8ac444cba062f8881a04ae6c2c1b64f8e783d24077ccaeb3b253e45b0e3f68c",
      "note": "Exact upstream v30.1.0 bytes; Git blob SHA-1 c397650b0b1dc4ade53768460a8fc6ba0898aa7b; OFL 1.1."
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
