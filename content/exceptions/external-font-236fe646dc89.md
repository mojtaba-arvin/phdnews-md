---
{
  "id": "migration_exception:external-font-236fe646dc89",
  "type": "migration_exception",
  "schema_version": 1,
  "subject_id": "site_setting:external-font-urls",
  "field_path": "value[0]",
  "disposition": "unavailable",
  "resolution_status": "resolved",
  "reason": "The original external font URL is superseded by the exact locally vendored binary; the face is linked to the canonical Vazir font-family token.",
  "evidence": [
    {
      "locator": "https://cdnjs.cloudflare.com/ajax/libs/vazir-font/30.1.0/Vazir-Regular.eot",
      "note": "Original external font URL retained as migration evidence; no remote runtime dependency remains."
    },
    {
      "locator": "assets/fonts/vazir/Vazir-Regular.eot",
      "digest": "d9793ae87f3e7d6f420a669dc63af6ba5debd0dfa69dceef8714556dd8b8a4a4",
      "note": "Exact upstream v30.1.0 bytes; Git blob SHA-1 1359456073c9ba1038c848bbc3f8fafd1653ec93; OFL 1.1."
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
