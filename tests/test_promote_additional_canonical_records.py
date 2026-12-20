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
