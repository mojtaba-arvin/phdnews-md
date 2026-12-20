---
{
  "id": "migration_exception:external-font-1f7184394e44",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "site_setting:external-font-urls",
  "field_path": "value[1]",
  "disposition": "unavailable",
  "resolution_status": "resolved",
  "reason": "The original external font URL is superseded by the exact locally vendored binary; the face is linked to the canonical Vazir font-family token.",
  "evidence": [
    {
      "locator": "https://cdnjs.cloudflare.com/ajax/libs/vazir-font/30.1.0/Vazir-Regular.woff2",
      "note": "Original external font URL retained as migration evidence; no remote runtime dependency remains."
    },
    {
      "locator": "assets/fonts/vazir/Vazir-Regular.woff2",
      "digest": "d783603a0dd07db6896ecd8a3460e2256a48dca62373a0478706a05490c1a2d8",
      "note": "Exact upstream v30.1.0 bytes; Git blob SHA-1 cb95c4f20e8b86eb9aa66b1e53f4e02b409872c7; OFL 1.1."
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
