import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from unittest.mock import patch

from scripts import phdnews_preview as preview


def fixtures():
    return {
        "article:a1": ({
            "id": "article:a1", "type": "article", "title": "سلام دنیا",
            "status": "draft", "locale": "fa-IR", "body_format": "markdown",
            "author_ids": ["author:au1"], "category_ids": ["category:c1"],
        }, Path("database/records/articles/a1.md"),
            "# سلام\n\nمتن فارسی و [دسته](phdnews://category/c1)\n\n::: quote\ntext: یک نقل قول\nattribution: نویسنده\n:::"),
        "author:au1": ({
            "id": "author:au1", "type": "author", "display_name": "نویسنده",
            "locale": "fa-IR", "biography": "زندگی‌نامه",
        }, Path("database/records/authors/au1.md"), ""),
        "category:c1": ({
            "id": "category:c1", "type": "category", "name": "آموزش",
            "locale": "fa-IR", "description": "توضیح دسته",
        }, Path("database/records/taxonomy/categories/c1.md"), ""),
        "media_asset:m1": ({
            "id": "media_asset:m1", "type": "media_asset", "media_type": "image",
            "rights": {"permission_status": "unknown"}, "alt_text": "تصویر",
        }, Path("database/records/media/m1.md"), ""),
    }


class PreviewRendererTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.out = self.root / "site"
        self.records = fixtures()
        self.schema = json.loads((preview.ROOT / "schemas/phdnews/block-v1.schema.json").read_text())

    def tearDown(self):
        self.temp.cleanup()

    def test_typed_block_parser_keeps_markdown_and_quote(self):
        parts, warnings = preview.parse_blocks("متن\n\n::: quote\ntext: نقل قول\n:::\n", "article:a1")
        self.assertEqual(warnings, [])
        self.assertEqual([p[0] for p in parts], ["markdown", "block"])
        self.assertEqual(parts[1][1], "quote")

    def test_escaped_directive_is_plain_markdown(self):
        parts, warnings = preview.parse_blocks(r"\::: literal", "article:a1")
        self.assertEqual(warnings, [])
        self.assertEqual(parts[0], ("markdown", "::: literal"))

    def test_unclosed_directive_is_diagnostic(self):
        parts, warnings = preview.parse_blocks("::: quote\ntext: x", "article:a1")
        self.assertTrue(warnings)
        self.assertEqual(parts[0][0], "invalid")

    def test_persian_page_has_rtl_and_noindex(self):
        html = preview.document("سلام", "fa-IR", "<p>متن</p>", PurePosixPath("articles/a1/index.html"), "a" * 40)
        self.assertIn('<html lang="fa-IR" dir="rtl">', html)
        self.assertIn('name="robots" content="noindex, nofollow, noarchive, nosnippet, noimageindex"', html)

    def test_raw_html_is_escaped(self):
        result = preview.render_markdown("<script>alert(1)</script>", PurePosixPath("articles/a1/index.html"), self.records, self.root, self.out, {}, [], "article:a1")
        self.assertNotIn("<script>", result)
        self.assertIn("&lt;script&gt;", result)

    def test_internal_links_resolve_to_relative_stable_route(self):
        result = preview.render_markdown("[دسته](phdnews://category/c1)", PurePosixPath("articles/a1/index.html"), self.records, self.root, self.out, {}, [], "article:a1")
        self.assertIn("../../categories/c1/index.html", result)

    def test_unresolved_internal_link_is_visible_warning(self):
        warnings = []
        result = preview.render_markdown("[گم](phdnews://article/missing)", PurePosixPath("articles/a1/index.html"), self.records, self.root, self.out, {}, warnings, "article:a1")
        self.assertIn('href="#"', result)
        self.assertTrue(any("unresolved" in item for item in warnings))

    def test_unknown_media_rights_never_copy_binary(self):
        warnings, copied = [], {}
        asset = preview.copy_media("media_asset:m1", self.records, self.root, self.out, copied, warnings)
        self.assertIsNone(asset)
        self.assertFalse((self.out / "assets/media/m1.jpg").exists())
        self.assertTrue(any("rights" in item for item in warnings))

    def test_verified_media_requires_digest_and_is_copied(self):
        source = self.root / "assets/source.png"
        source.parent.mkdir(parents=True)
        data = b"image bytes"
        source.write_bytes(data)
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        record = {
            "id": "media_asset:verified", "type": "media_asset", "media_type": "image",
            "asset_path": "assets/source.png", "mime_type": "image/png",
            "byte_size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "git_blob_sha1": blob, "rights": {"permission_status": "verified"},
        }
        records = {"media_asset:verified": (record, Path("record.md"), "")}
        target = preview.copy_media("media_asset:verified", records, self.root, self.out, {}, [])
        self.assertEqual(target, PurePosixPath("assets/media/verified.png"))
        self.assertEqual((self.out / "assets/media/verified.png").read_bytes(), data)

    def test_all_supported_typed_blocks_have_static_renderers(self):
        blocks = {
            "image": {"media_id": "media_asset:m1", "alt": "تصویر"},
            "gallery": {"items": [{"media_id": "media_asset:m1", "alt": "تصویر"}]},
            "quote": {"text": "نقل قول", "attribution": "نویسنده"},
            "table": {"columns": ["A"], "rows": [["B"]]},
            "embed": {"provider": "youtube", "url": "https://example.com/video", "title": "Video"},
            "faq": {"items": [{"question": "Q?", "answer": "A."}]},
            "related_content": {"items": ["article:a1"]},
            "subscription": {"offer_id": "newsletter", "heading": "عضویت"},
            "source": {"label": "Source", "url": "https://example.com/source", "accessed_at": "2026-12-23T00:00:00Z"},
            "form": {"form_id": "contact", "title": "Contact"},
            "legacy_html": {"html": "<script>alert(1)</script>", "trust": "untrusted"},
        }
        warnings = []
        current = PurePosixPath("articles/a1/index.html")
        for kind, props in blocks.items():
            with self.subTest(block=kind):
                result = preview.render_block(kind, props, self.schema, current, self.records, self.root, self.out, {}, warnings, "article:a1")
                self.assertTrue(result)
        legacy = preview.render_block("legacy_html", blocks["legacy_html"], self.schema, current, self.records, self.root, self.out, {}, warnings, "article:a1")
        self.assertNotIn("<script>", legacy)

    def test_incoming_relationships_are_visible(self):
        reverse = preview.build_reverse_references(self.records)
        result = preview.render_incoming("category:c1", PurePosixPath("categories/c1/index.html"), reverse, self.records)
        self.assertIn("../../articles/a1/index.html", result)
        self.assertIn("سلام دنیا", result)

    def test_local_vazir_font_and_license_are_copied(self):
        target = self.root / "font-output"
        preview.copy_fonts(preview.ROOT, target)
        self.assertTrue((target / "assets/fonts/vazir/OFL.txt").is_file())
        self.assertTrue(list((target / "assets/fonts/vazir").glob("*.woff2")))

    def test_asset_path_escape_is_rejected(self):
        with self.assertRaises(preview.PreviewError):
            preview.checked_path(self.root, "../outside.png")

    def test_full_build_is_deterministic_and_every_html_is_noindex(self):
        with patch.object(preview, "copy_fonts"):
            first = preview.build_site(self.records, self.root, self.out, "a" * 40, self.schema)
            first_files = {p.relative_to(self.out).as_posix(): p.read_bytes() for p in self.out.rglob("*") if p.is_file()}
            second_out = self.root / "site-second"
            second = preview.build_site(self.records, self.root, second_out, "a" * 40, self.schema)
            second_files = {p.relative_to(second_out).as_posix(): p.read_bytes() for p in second_out.rglob("*") if p.is_file()}
        self.assertEqual(first["rendered_html_count"], second["rendered_html_count"])
        self.assertEqual(first_files, second_files)
        html_files = [p for p in self.out.rglob("*.html")]
        self.assertTrue(html_files)
        for path in html_files:
            self.assertIn(b'name="robots" content="noindex, nofollow, noarchive, nosnippet, noimageindex"', path.read_bytes())
        self.assertEqual((self.out / "robots.txt").read_text(), "User-agent: *\nAllow: /\n")
        manifest = json.loads((self.root / "site-state/manifest.json").read_text())
        self.assertEqual(manifest["source_sha"], "a" * 40)
        self.assertEqual(manifest["record_counts"]["articles"], 1)
        self.assertFalse((self.out / "data/manifest.json").exists())


if __name__ == "__main__":
    unittest.main()

    def test_task_v1_build_bootstraps_preview_dependencies_only_once(self):
        build = subprocess.run(
            ["make", "-n", "build"],
            cwd=preview.ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertIn(
            "python3 -m pip install --disable-pip-version-check -r requirements-preview.txt",
            build.stdout,
        )
        self.assertIn("python3 scripts/phdnews_preview.py build", build.stdout)

        preview_build = subprocess.run(
            ["make", "-n", "preview-build"],
            cwd=preview.ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertNotIn("pip install", preview_build.stdout)
        self.assertIn("python3 scripts/phdnews_preview.py build", preview_build.stdout)
