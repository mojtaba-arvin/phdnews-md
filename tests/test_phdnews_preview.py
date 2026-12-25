import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from unittest.mock import patch

from scripts import phdnews_preview as preview
from scripts import phdnews_preview_families as families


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
            "id": "media_asset:m1", "type": "media_asset", "schema_version": 2, "media_type": "image",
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

    def test_unknown_rights_media_uses_public_source_without_copying(self):
        record = dict(self.records["media_asset:m1"][0], source_url="https://phdnews.github.io/m/i/m1/640x360/photo.jpg")
        records = dict(self.records)
        records["media_asset:m1"] = (record, Path("record.md"), "")
        warnings, copied = [], {}
        result = preview.media_figure("media_asset:m1", "تصویر", "", PurePosixPath("media/m1/index.html"), records, self.root, self.out, copied, warnings, "media_asset:m1")
        self.assertIn('src="https://phdnews.github.io/m/i/m1/640x360/photo.jpg"', result)
        self.assertIn('referrerpolicy="no-referrer"', result)
        self.assertFalse((self.out / "assets/media/m1.jpg").exists())
        self.assertEqual(copied, {})

    def test_markdown_body_renders_bold_and_legacy_html_stays_escaped(self):
        current = PurePosixPath("articles/a1/index.html")
        markdown = preview.render_body("متن **پررنگ**", self.records["article:a1"][0], current, self.records, self.schema, self.root, self.out, {}, [])
        self.assertIn("<strong>پررنگ</strong>", markdown)
        legacy_record = dict(self.records["article:a1"][0], body_format="legacy_html")
        legacy = preview.render_body("<p>**not bold**</p>", legacy_record, current, self.records, self.schema, self.root, self.out, {}, [])
        self.assertIn("&lt;p&gt;**not bold**&lt;/p&gt;", legacy)
        self.assertNotIn("<strong>", legacy)

    def test_verified_media_requires_digest_and_is_copied(self):
        source = self.root / "assets/source.png"
        source.parent.mkdir(parents=True)
        data = b"image bytes"
        source.write_bytes(data)
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        record = {
            "id": "media_asset:verified", "type": "media_asset", "schema_version": 2, "media_type": "image",
            "mime_type": "image/png",
            "byte_size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "git_blob_sha1": blob, "rights": {"permission_status": "verified"},
        }
        records = {"media_asset:verified": (record, Path("record.md"), "")}
        manifest_path = self.root / "migration/manifests/media-asset-build-inputs.json"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps({
            "schema_version": 1,
            "kind": "phdnews-media-asset-build-inputs",
            "assets": {
                "media_asset:verified": {
                    "build_inputs": {"primary_path": "assets/source.png", "variants": []},
                    "source_provenance": {},
                }
            },
        }), encoding="utf-8")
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


    def test_all_canonical_records_have_a_stable_preview_route(self):
        records, errors = preview.phdnews_content.load_dataset()
        self.assertEqual(errors, [])
        self.assertGreater(len(records), 900)
        routes = [preview.route(entry[0]) for entry in records.values()]
        self.assertEqual(len(routes), len(set(routes)))
        self.assertTrue(all(route.name == "index.html" for route in routes))
        family_counts = {
            family: sum(1 for entry in records.values() if entry[0].get("type") in kinds)
            for family, kinds in preview.FAMILIES.items()
        }
        unknown = {entry[0].get("type") for entry in records.values()} - set(preview.TYPE_FAMILY)
        if unknown:
            family_counts["other-records"] = sum(1 for entry in records.values() if entry[0].get("type") in unknown)
        self.assertEqual(sum(family_counts.values()), len(records))

    def test_pinned_icon_font_license_and_cmap_are_verified(self):
        records, errors = preview.phdnews_content.load_dataset()
        self.assertEqual(errors, [])
        warnings = []
        output = self.root / "icon-output"
        context = families.copy_icon_font(preview.ROOT, output, records, warnings)
        icon_count = sum(1 for entry in records.values() if entry[0].get("type") == "icon")
        self.assertTrue(context["font_ready"], warnings)
        self.assertEqual(len(context["valid_icons"]), icon_count)
        self.assertTrue((output / "assets/fonts/phdnews-icons/ico.woff2").is_file())
        self.assertIn("MIT License", (output / "assets/fonts/phdnews-icons/LICENSE").read_text())

    def test_menu_tree_preserves_parent_order_and_resolves_typed_destination(self):
        menu = {
            "id": "menu:footer", "type": "menu", "name": "Footer", "location": "footer", "locale": "fa",
            "items": [
                {"id": "menu_item:parent", "label": "والد", "position": 0,
                 "destination": {"kind": "internal", "target_id": "page:home", "target_type": "page_definition", "anchor": "بخش"}},
                {"id": "menu_item:child", "label": "فرزند", "position": 0, "parent_id": "menu_item:parent",
                 "action": {"kind": "scroll_to_top"}},
            ],
        }
        page = {"id": "page:home", "type": "page_definition", "route": "/"}
        records = {
            "menu:footer": (menu, Path("menu.md"), ""),
            "page:home": (page, Path("home.md"), ""),
        }
        warnings = []
        current = PurePosixPath("menus/footer/index.html")
        result = families.render_special_record(menu, "menu:footer", current, records, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, warnings)
        self.assertLess(result.index("والد"), result.index("فرزند"))
        self.assertIn("../../pages/home/index.html#%D8%A8%D8%AE%D8%B4", result)
        self.assertIn("Action (not executed)", result)
        self.assertNotIn("<script>", result)
        self.assertEqual(warnings, [])

    def test_menu_unsafe_external_url_is_not_rendered_as_link(self):
        menu = {
            "id": "menu:unsafe", "type": "menu", "name": "Unsafe", "items": [
                {"id": "menu_item:unsafe", "label": "Unsafe", "position": 0,
                 "destination": {"kind": "external", "url": "javascript:alert(1)"}}
            ],
        }
        records = {"menu:unsafe": (menu, Path("menu.md"), "")}
        warnings = []
        result = families.render_special_record(menu, "menu:unsafe", PurePosixPath("menus/unsafe/index.html"), records, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, warnings)
        self.assertNotIn('href="javascript:', result)
        self.assertTrue(any("unsafe" in warning.lower() for warning in warnings))

    def test_page_definition_component_declarations_are_inspectable(self):
        component = {"id": "component_definition:hero", "type": "component_definition", "component_version": 1, "renderer_key": "hero.banner", "props_schema": {"type": "object"}}
        page = {
            "id": "page:home", "type": "page_definition", "route": "/",
            "component_instances": [{"component_id": "component_definition:hero", "position": 0, "region": "main", "props": {"heading": "سلام"}}],
        }
        records = {
            "page:home": (page, Path("home.md"), ""),
            "component_definition:hero": (component, Path("hero.md"), ""),
        }
        warnings = []
        result = families.render_special_record(page, "page:home", PurePosixPath("pages/home/index.html"), records, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, warnings)
        self.assertIn("hero.banner", result)
        self.assertIn("سلام", result)
        self.assertIn("../../component-definitions/hero/index.html", result)
        self.assertEqual(warnings, [])

    def test_relationship_record_displays_both_typed_endpoints(self):
        relationship = {
            "id": "relationship:r1", "type": "relationship", "relationship_type": "categorizes",
            "from": {"id": "article:a1", "type": "article"},
            "to": {"id": "category:c1", "type": "category"},
            "role": "primary",
        }
        records = dict(self.records)
        records["relationship:r1"] = (relationship, Path("r1.md"), "")
        warnings = []
        result = families.render_special_record(relationship, "relationship:r1", PurePosixPath("relationships/r1/index.html"), records, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, warnings)
        self.assertIn("../../articles/a1/index.html", result)
        self.assertIn("../../categories/c1/index.html", result)
        self.assertIn("categorizes", result)
        self.assertEqual(warnings, [])

    def test_creative_html_is_escaped_and_placement_is_metadata_only(self):
        creative = {"id": "creative:c1", "type": "creative", "creative_kind": "html", "html": "<script>alert(1)</script>"}
        records = {"creative:c1": (creative, Path("creative.md"), "")}
        warnings = []
        result = families.render_special_record(creative, "creative:c1", PurePosixPath("ad-creatives/c1/index.html"), records, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, warnings)
        self.assertNotIn("<script>", result)
        self.assertIn("&lt;script&gt;", result)
        self.assertTrue(any("escaped source" in warning for warning in warnings))

    def test_family_index_shows_menu_and_icon_metadata(self):
        menu = {"id": "menu:footer", "type": "menu", "name": "Footer", "location": "footer", "items": [{"id": "menu_item:one"}]}
        entries = [("menu:footer", menu)]
        result = families.render_family_index("menus", entries, PurePosixPath("menus/index.html"), {"menu:footer": (menu, Path("menu.md"), "")}, preview.route, preview.rel, preview.title, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, [])
        self.assertIn("footer", result)
        self.assertIn("1 items", result)


    def test_menu_action_references_are_linked_without_execution(self):
        menu = {"id": "menu:actions", "type": "menu", "name": "Actions", "items": [
            {"id": "menu_item:newsletter", "label": "خبرنامه", "position": 0,
             "action": {"kind": "open_modal", "setting_id": "site_setting:instagram",
                        "media_ids": ["media_asset:m1"]}}
        ]}
        setting = {"id": "site_setting:instagram", "type": "site_setting", "key": "instagram", "value": "https://example.com"}
        records = dict(self.records)
        records["menu:actions"] = (menu, Path("menu.md"), "")
        records["site_setting:instagram"] = (setting, Path("instagram.md"), "")
        warnings = []
        result = families.render_special_record(menu, "menu:actions", PurePosixPath("menus/actions/index.html"), records, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, warnings)
        self.assertIn("../../site-settings/instagram/index.html", result)
        self.assertIn("../../media/m1/index.html", result)
        self.assertIn("Action (not executed)", result)
        self.assertNotIn("<button", result)
        self.assertEqual(warnings, [])

    def test_creative_relative_destination_is_not_linked_to_live_site(self):
        creative = {"id": "creative:relative", "type": "creative", "creative_kind": "native", "destination_url": "/shared/example/"}
        result = families.render_special_record(creative, "creative:relative", PurePosixPath("ad-creatives/relative/index.html"), {"creative:relative": (creative, Path("creative.md"), "")}, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, [])
        self.assertIn("Legacy route", result)
        self.assertIn("<code dir=\"ltr\">/shared/example/</code>", result)
        self.assertNotIn('href="/shared/example/"', result)

    def test_theme_and_responsive_contract_link_design_tokens(self):
        token = {"id": "design_token:breakpoint.max-width-1120px", "type": "design_token", "token_name": "breakpoint.max-width-1120px", "value": "1120px"}
        theme = {"id": "theme:legacy-default", "type": "theme", "mode": "unknown", "token_values": [{"token_id": token["id"], "value": "1120px"}]}
        responsive = {"id": "responsive_contract:navigation", "type": "responsive_contract", "scope": "navigation", "breakpoint_ids": [token["id"]], "rules": [{"id": "nav-1", "state": "documented_behavior", "query": "max-width: 1120px", "source_path": "legacy.scss", "line_start": 1, "line_end": 2, "description": "navigation collapses", "breakpoint_ids": [token["id"]]}]}
        records = {token["id"]: (token, Path("token.md"), ""), theme["id"]: (theme, Path("theme.md"), ""), responsive["id"]: (responsive, Path("responsive.md"), "")}
        warnings = []
        theme_html = families.render_special_record(theme, theme["id"], PurePosixPath("themes/legacy-default/index.html"), records, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, warnings)
        responsive_html = families.render_special_record(responsive, responsive["id"], PurePosixPath("responsive-contracts/navigation/index.html"), records, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, warnings)
        self.assertIn("../../design-tokens/breakpoint.max-width-1120px/index.html", theme_html)
        self.assertIn("../../design-tokens/breakpoint.max-width-1120px/index.html", responsive_html)
        self.assertIn("navigation collapses", responsive_html)
        self.assertEqual(warnings, [])

    def test_site_setting_value_is_escaped(self):
        setting = {"id": "site_setting:snippet", "type": "site_setting", "key": "snippet", "value_type": "html", "value": "<script>alert(1)</script>", "scope": "global", "status": "active"}
        result = families.render_special_record(setting, setting["id"], PurePosixPath("site-settings/snippet/index.html"), {setting["id"]: (setting, Path("setting.md"), "")}, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, [])
        self.assertNotIn("<script>", result)
        self.assertIn("&lt;script&gt;", result)

    def test_placement_links_creatives_and_keeps_runtime_inert(self):
        creative = {"id": "creative:c1", "type": "creative", "creative_kind": "native"}
        placement = {"id": "placement:p1", "type": "placement", "slot_key": "AP-001", "status": "active", "position": 0, "page_scope": {"context": "topics-widget"}, "visibility_conditions": {"source_status": "active"}, "creative_ids": ["creative:c1"]}
        records = {"creative:c1": (creative, Path("creative.md"), ""), "placement:p1": (placement, Path("placement.md"), "")}
        result = families.render_special_record(placement, "placement:p1", PurePosixPath("ad-placements/p1/index.html"), records, preview.route, preview.rel, preview.title, preview.safe_link, {"font_ready": False, "valid_icons": set(), "semantic_keys": {}}, [])
        self.assertIn("../../ad-creatives/c1/index.html", result)
        self.assertIn("topics-widget", result)
        self.assertIn("metadata only", result)


    def test_icon_map_renders_semantic_key_and_linked_glyph(self):
        icon = {"id": "icon:i-rb", "type": "icon", "name": "i-rb", "glyph": "\ue801", "legacy": {"codepoint": "\\e801"}}
        icon_map = {"id": "icon_map:legacy-css-font", "type": "icon_map", "mappings": [{"semantic_key": "brand.rubika", "icon_id": "icon:i-rb", "context": "social"}]}
        records = {"icon:i-rb": (icon, Path("icon.md"), ""), "icon_map:legacy-css-font": (icon_map, Path("map.md"), "")}
        context = {"font_ready": True, "valid_icons": {"icon:i-rb"}, "semantic_keys": {"icon:i-rb": ["brand.rubika"]}}
        result = families.render_special_record(icon_map, icon_map["id"], PurePosixPath("icon-maps/legacy-css-font/index.html"), records, preview.route, preview.rel, preview.title, preview.safe_link, context, [])
        self.assertIn("brand.rubika", result)
        self.assertIn("../../icons/i-rb/index.html", result)
        self.assertIn('class="phdnews-icon"', result)


    def test_task_v1_build_bootstraps_preview_dependencies_only_once(self):
        makefile = (preview.ROOT / "Makefile").read_text(encoding="utf-8")
        self.assertIn("\t@python3 scripts/phdnews_preview.py build", makefile)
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



    def test_media_without_verified_rights_shows_metadata_placeholder(self):
        media = {
            "id": "media_asset:unknown-image", "type": "media_asset", "schema_version": 2, "media_type": "image",
            "alt_text": "تصویر نمونه", "caption": "شرح تصویر",
            "rights": {"permission_status": "unknown"},
            "source_url": "https://example.com/image.jpg",
        }
        records = {"media_asset:unknown-image": (media, Path("image.md"), "")}
        warnings = []
        result = preview.media_figure(
            "media_asset:unknown-image", "", "", PurePosixPath("media/unknown-image/index.html"),
            records, self.root, self.root / "out", {}, warnings, "media_asset:unknown-image"
        )
        self.assertIn('src="https://example.com/image.jpg"', result)
        self.assertIn('alt="تصویر نمونه"', result)
        self.assertIn("<figcaption>شرح تصویر</figcaption>", result)
        self.assertIn('referrerpolicy="no-referrer"', result)
        self.assertFalse((self.root / "out/assets/media/unknown-image.jpg").exists())
        self.assertTrue(any("rights are unknown" in warning for warning in warnings))



if __name__ == "__main__":
    unittest.main()
