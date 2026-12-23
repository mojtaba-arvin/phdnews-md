from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from promote_additional_canonical_records import (
    call_site_match,
    dimension_from_path,
    media_type_for_mime,
    parse_site_metadata,
    resolve_js_value,
    token_category,
    build_content_media_records,
    build_vazir_font_records,
)


class AdditionalCanonicalPromotionTests(unittest.TestCase):
    def test_site_metadata_resolves_constants(self):
        config = '''
const domain = "phdnews.ir";
const siteUrl = "https://phdnews.ir";
const siteName = "پی اچ دی نیوز";
const twitterSite = "phdnews_ir";
module.exports = {
  siteMetadata: {
    siteUrl: siteUrl,
    domain: domain,
    siteName: siteName,
    twitterSite: twitterSite,
    postsPerPage: 3,
  },
};
'''
        values, evidence = parse_site_metadata(config)
        self.assertEqual(values["siteUrl"], "https://phdnews.ir")
        self.assertEqual(values["siteName"], "پی اچ دی نیوز")
        self.assertEqual(values["postsPerPage"], 3)
        self.assertIn("siteUrl", evidence["expressions"])

    def test_js_value_resolves_environment_default_template(self):
        template = chr(96) + "https://" + "$" + "{domain}" + chr(96)
        constants = {"domain": '"phdnews.ir"', "siteUrl": "process.env.SITE_URL || " + template}
        self.assertEqual(resolve_js_value("siteUrl", constants), "https://phdnews.ir")

    def test_media_dimensions_and_mime_types_are_normalized(self):
        self.assertEqual(dimension_from_path("docs/i/abc/500x889/image.jpg"), (500, 889, "500x889"))
        self.assertEqual(media_type_for_mime("image/webp"), "image")
        self.assertEqual(media_type_for_mime("font/woff2"), "font")
        self.assertEqual(media_type_for_mime("video/mp4"), "video")

    def test_design_token_categories_follow_source_semantics(self):
        self.assertEqual(token_category("sass.website-background-color", "#fff"), "color")
        self.assertEqual(token_category("sass.fs-128", "8rem"), "typography")
        self.assertEqual(token_category("breakpoint.max-width-1300px", "1300px"), "breakpoint")

    def test_vazir_font_manifest_produces_two_verified_media_assets(self):
        import json

        manifest = json.loads((ROOT / "assets/fonts/vazir/manifest.json").read_text(encoding="utf-8"))
        records, files, errors = build_vazir_font_records(ROOT, manifest)
        self.assertEqual(errors, [])
        self.assertEqual(len(records), 2)
        self.assertEqual(len(files), 8)
        self.assertEqual({record["media_type"] for record in records}, {"font"})
        self.assertTrue(all(record["rights"]["permission_status"] == "verified" for record in records))


    def test_media_fallback_report_preserves_webp_and_generated_jpeg_as_distinct_variants(self):
        import hashlib
        import json
        import tempfile
        from unittest.mock import patch

        def blob_sha(data):
            return hashlib.sha1(f"blob {len(data)}".encode("utf-8") + b"\\0" + data).hexdigest()

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            media_id = "628dc425-b5ac-48cd-a4f2-c382d06bb153"
            missing_path = f"docs/i/{media_id}/500x889/image.jpg"
            webp_source = f"docs/i/{media_id}/500x889/image.webp"
            webp_destination = f"migration/assets/legacy/phdnews-m/{webp_source}"
            jpeg_destination = f"migration/assets/generated/content-media-fallbacks/{media_id}/500x889/image.jpg"
            webp_bytes = b"pinned-webp-source"
            jpeg_bytes = b"generated-jpeg-derivative"
            (root / webp_destination).parent.mkdir(parents=True, exist_ok=True)
            (root / webp_destination).write_bytes(webp_bytes)
            (root / jpeg_destination).parent.mkdir(parents=True, exist_ok=True)
            (root / jpeg_destination).write_bytes(jpeg_bytes)

            batch_path = root / "migration/reports/content-media-batches/batch-0001.json"
            batch_path.parent.mkdir(parents=True, exist_ok=True)
            batch_path.write_text(json.dumps({
                "assets": [{
                    "source_repo_path": missing_path,
                    "source_path_status": "missing",
                    "source_git_blob_sha": blob_sha(webp_bytes),
                    "url": "https://phdnews.github.io/m/i/example.jpg",
                }]
            }), encoding="utf-8")

            base = {
                "missing_source_path": missing_path,
                "media_id": media_id,
                "rendition": "500x889",
                "occurrences": 14,
                "fallback_source_path": webp_source,
                "fallback_destination_path": webp_destination,
                "source_blob_sha": blob_sha(webp_bytes),
                "destination_blob_sha": blob_sha(webp_bytes),
                "size_bytes": len(webp_bytes),
                "browser_coverage": "webp_capable_browsers_only",
                "disposition": "same_identity_webp_only_fallback",
            }
            generated = {
                "missing_source_path": missing_path,
                "media_id": media_id,
                "rendition": "500x889",
                "occurrences": 14,
                "fallback_source_path": webp_source,
                "fallback_destination_path": jpeg_destination,
                "source_blob_sha": blob_sha(webp_bytes),
                "destination_blob_sha": blob_sha(jpeg_bytes),
                "source_sha256": hashlib.sha256(webp_bytes).hexdigest(),
                "destination_sha256": hashlib.sha256(jpeg_bytes).hexdigest(),
                "source_size_bytes": len(webp_bytes),
                "size_bytes": len(jpeg_bytes),
                "mime_type": "image/jpeg",
                "width": 500,
                "height": 889,
                "browser_coverage": "all_browsers",
                "disposition": "generated_jpeg_derivative",
                "generated": True,
                "encoder": {"name": "Pillow", "version": "13.0.0"},
            }

            with patch("promote_additional_canonical_records.ROOT", root):
                records, _url_to_id, errors, _summary = build_content_media_records(
                    {"fallbacks": [base, generated]}, {"assets": []}
                )

            self.assertEqual(errors, [])
            self.assertEqual(len(records), 1)
            record = records[0]
            variants = {item["rendition"]: item for item in record["variants"]}
            self.assertEqual(
                variants["500x889-same-identity-fallback"]["asset_path"],
                webp_destination,
            )
            self.assertEqual(
                variants["500x889-same-identity-fallback"]["git_blob_sha1"],
                blob_sha(webp_bytes),
            )
            self.assertEqual(
                variants["500x889-generated-jpeg-fallback"]["asset_path"],
                jpeg_destination,
            )
            self.assertEqual(
                variants["500x889-generated-jpeg-fallback"]["git_blob_sha1"],
                blob_sha(jpeg_bytes),
            )
            self.assertEqual(
                variants["500x889-generated-jpeg-fallback"]["sha256"],
                hashlib.sha256(jpeg_bytes).hexdigest(),
            )
            self.assertEqual(record["asset_path"], jpeg_destination)
            missing = record["legacy"]["missing_exact_variants"]
            self.assertEqual(len(missing), 1)
            self.assertEqual(missing[0]["fallback_asset_path"], webp_destination)
            self.assertEqual(missing[0]["fallback_blob_sha1"], blob_sha(webp_bytes))
            self.assertEqual(
                missing[0]["resolution_status"],
                "resolved_with_generated_jpeg_and_webp_fallbacks",
            )
            self.assertEqual(missing[0]["generated_fallback"]["asset_path"], jpeg_destination)
            self.assertEqual(
                missing[0]["generated_fallback"]["source_git_blob_sha1"],
                blob_sha(webp_bytes),
            )

    def test_call_site_matching_is_one_to_one(self):
        rows = [{
            "itemTitle": "اخبار آزمون دکتری", "itemPath": "/channels/phd-test/",
            "toId": "", "iconClass": "i-lc pl-3", "source_file": "top-nav.js", "line": 10,
        }]
        used = set()
        match = call_site_match(rows, used, "اخبار آزمون دکتری", "/channels/phd-test/", None, "i-lc")
        self.assertEqual(match["line"], 10)
        self.assertIsNone(call_site_match(rows, used, "اخبار آزمون دکتری", "/channels/phd-test/", None, "i-lc"))


if __name__ == "__main__":
    unittest.main()
