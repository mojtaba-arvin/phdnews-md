from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import phdnews_preview as preview
from scripts import phdnews_preview_incremental as incremental


def record(identity, kind, **fields):
    value = {"id": identity, "type": kind, "locale": "en", **fields}
    return (value, preview.ROOT / "database" / "records" / f"{kind}s" / f"{identity.split(':', 1)[1]}.md", "")


def fixture_records():
    article_a = record(
        "article:a", "article", title="Article A", status="draft",
        author_ids=["author:one"], category_ids=["category:one"], tag_ids=["tag:one"],
    )
    article_b = record("article:b", "article", title="Article B", status="draft")
    author = record("author:one", "author", display_name="Author One")
    category = record("category:one", "category", name="Category One")
    tag = record("tag:one", "tag", name="Tag One")
    return {
        "article:a": (article_a[0], article_a[1], "# Article A\nBody A."),
        "article:b": (article_b[0], article_b[1], "# Article B\nBody B."),
        "author:one": author,
        "category:one": category,
        "tag:one": tag,
    }


class PreviewIncrementalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.out = Path(self.temp.name) / "preview"
        self.schema = json.loads((preview.ROOT / "schemas/phdnews/block-v1.schema.json").read_text(encoding="utf-8"))
        self.copy_fonts = patch.object(preview, "copy_fonts", side_effect=lambda _root, _out: None)
        self.copy_icon_font = patch.object(
            preview.preview_families, "copy_icon_font",
            return_value={"font_ready": False, "valid_icons": set(), "license_name": None, "source_commit": None},
        )
        self.copy_fonts.start()
        self.copy_icon_font.start()
        self.addCleanup(self.copy_fonts.stop)
        self.addCleanup(self.copy_icon_font.stop)

    def tearDown(self):
        self.temp.cleanup()

    def build(self, records, sha, changed_paths=None):
        return preview.build_site(
            records, preview.ROOT, self.out, sha, self.schema,
            initial_warnings=[], changed_paths=changed_paths,
        )

    def read_page(self, relative):
        return (self.out / relative).read_text(encoding="utf-8")

    def test_record_pages_do_not_change_only_because_source_sha_changes(self):
        page = preview.document("Article", "en", "<p>Body</p>", preview.PurePosixPath("articles/a/index.html"), "a" * 40)
        same = preview.document("Article", "en", "<p>Body</p>", preview.PurePosixPath("articles/a/index.html"), "b" * 40)
        self.assertEqual(page, same)
        root_a = preview.document("Index", "en", "<p>Root</p>", preview.PurePosixPath("index.html"), "a" * 40)
        root_b = preview.document("Index", "en", "<p>Root</p>", preview.PurePosixPath("index.html"), "b" * 40)
        self.assertNotEqual(root_a, root_b)

    def test_changed_article_renders_only_its_dependency_neighborhood(self):
        records = fixture_records()
        self.build(records, "1" * 40)
        unrelated_before = self.read_page("articles/b/index.html")
        changed = copy.deepcopy(records)
        changed_record = copy.deepcopy(changed["article:a"][0])
        changed_record["title"] = "Article A Updated"
        changed["article:a"] = (changed_record, changed["article:a"][1], changed["article:a"][2])

        result = self.build(changed, "2" * 40, ["database/records/articles/a.md"])

        self.assertEqual(result["build_mode"], "incremental")
        self.assertTrue(result["cache_hit"])
        self.assertGreater(result["pages_reused"], 0)
        self.assertLess(result["pages_rendered"], result["rendered_html_count"])
        self.assertEqual(self.read_page("articles/b/index.html"), unrelated_before)
        self.assertIn("Article A Updated", self.read_page("articles/a/index.html"))
        self.assertIn("Article A Updated", self.read_page("authors/one/index.html"))
        self.assertIn("Article A Updated", self.read_page("categories/one/index.html"))
        self.assertIn("Article A Updated", self.read_page("tags/one/index.html"))

    def test_manifest_is_byte_identical_for_identical_source_and_inputs(self):
        records = fixture_records()
        first = self.build(records, "3" * 40)
        manifest_path = self.out.parent / "preview-state" / "manifest.json"
        first_manifest = manifest_path.read_bytes()
        second = self.build(records, "3" * 40, [])
        second_manifest = manifest_path.read_bytes()
        self.assertEqual(first_manifest, second_manifest)
        self.assertEqual(second["build_mode"], "incremental")
        self.assertEqual(second["pages_reused"], second["rendered_html_count"] - 2)

    def test_corrupt_cached_html_forces_a_full_build(self):
        records = fixture_records()
        self.build(records, "4" * 40)
        target = self.out / "articles/a/index.html"
        target.write_text("corrupted", encoding="utf-8")
        result = self.build(records, "5" * 40, ["database/records/articles/a.md"])
        self.assertEqual(result["build_mode"], "full")
        self.assertFalse(result["cache_hit"])
        self.assertIn("digest mismatch", result["cache_miss_reason"])

    def test_deleted_record_page_is_removed_from_complete_output(self):
        records = fixture_records()
        self.build(records, "6" * 40)
        self.assertTrue((self.out / "articles/b/index.html").exists())
        reduced = {key: value for key, value in records.items() if key != "article:b"}
        result = self.build(reduced, "7" * 40, ["database/records/articles/b.md"])
        self.assertFalse((self.out / "articles/b/index.html").exists())
        self.assertGreaterEqual(result["pages_deleted"], 1)

    def test_asset_only_change_reuses_all_record_and_family_pages(self):
        records = fixture_records()
        self.build(records, "8" * 40)
        result = self.build(records, "9" * 40, ["assets/fonts/vazir/Vazir-Regular.woff2"])
        self.assertEqual(result["build_mode"], "asset-only")
        self.assertGreater(result["pages_reused"], result["rendered_html_count"] - 3)
        self.assertEqual(result["pages_rendered"], 2)

    def test_body_and_nested_record_references_are_in_dependency_graph(self):
        records = fixture_records()
        records["media_asset:photo"] = record(
            "media_asset:photo", "media_asset", title="Photo", media_type="image",
            rights={"permission_status": "unknown"},
        )
        menu = {
            "id": "menu:main", "type": "menu",
            "items": [{
                "destination": {"kind": "internal", "target_id": "article:a"},
                "action": {"setting_id": "site_setting:home"},
                "icon_id": "icon:home",
            }],
        }
        records["menu:main"] = (menu, preview.ROOT / "menu.md", "[Photo](phdnews://media/photo)")
        records["site_setting:home"] = record("site_setting:home", "site_setting", key="home")
        records["icon:home"] = record("icon:home", "icon", name="Home")
        records["icon_map:main"] = (
            {"id": "icon_map:main", "type": "icon_map", "mappings": [{"semantic_key": "home", "icon_id": "icon:home"}]},
            preview.ROOT / "icon-map.md", "",
        )
        refs = incremental.preview_reference_fields(menu, records["menu:main"][2], records, preview.parse_blocks)
        targets = {target for _field, target in refs}
        self.assertTrue({"article:a", "site_setting:home", "icon:home", "media_asset:photo"}.issubset(targets))
        reverse = incremental.build_reverse_references(records, preview.parse_blocks)
        self.assertIn(("menu:main", "record.items[0].destination.target_id"), reverse["article:a"])
        dependencies = incremental.build_page_dependencies(
            records, reverse, preview.FAMILIES, preview.TYPE_FAMILY, preview.route, preview.parse_blocks
        )
        self.assertIn("icon_map:main", dependencies["menus/main/index.html"])
        self.assertIn("icon_map:main", dependencies["icons/index.html"])
        icon_fp = incremental.family_page_fingerprint(
            "icons", ("icon",), records, "config", dependencies["icons/index.html"]
        )
        changed_map = copy.deepcopy(records)
        changed_map["icon_map:main"][0]["mappings"][0]["context"] = "updated"
        changed_fp = incremental.family_page_fingerprint(
            "icons", ("icon",), changed_map, "config", dependencies["icons/index.html"]
        )
        self.assertNotEqual(icon_fp, changed_fp)

    def test_cache_path_traversal_and_symlinks_are_rejected(self):
        with self.assertRaises(ValueError):
            incremental.safe_page_path(self.out, "../../outside.html")
        records = fixture_records()
        self.build(records, "a" * 40)
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("outside", encoding="utf-8")
        (self.out / "escape").symlink_to(outside)
        manifest = json.loads((self.out.parent / "preview-state" / "manifest.json").read_text(encoding="utf-8"))
        expected = {
            "schema_version": manifest["schema_version"],
            "renderer_version": manifest["renderer_version"],
            "dependency_graph_version": manifest["dependency_graph_version"],
            "config_fingerprint": manifest["config_fingerprint"],
            "schema_digest": manifest["schema_digest"],
            "toolchain_digest": manifest["toolchain_digest"],
        }
        previous, reason = incremental.validate_previous_state(
            self.out, self.out.parent / "preview-state", expected
        )
        self.assertIsNone(previous)
        self.assertIn("symlink", reason)

    def test_media_binary_state_is_part_of_dependent_page_fingerprint(self):
        records = fixture_records()
        media_dir = preview.ROOT / "assets" / "media"
        media_dir.mkdir(parents=True, exist_ok=True)
        asset = media_dir / "__mdp_incremental_test.png"
        original = bytes([137, 80, 78, 71, 13, 10, 26, 10]) + b"first"
        asset.write_bytes(original)
        self.addCleanup(lambda: asset.unlink(missing_ok=True))
        sha = hashlib.sha256(original).hexdigest()
        blob = hashlib.sha1(b"blob " + str(len(original)).encode("ascii") + bytes([0]) + original).hexdigest()
        media_record = {
            "id": "media_asset:photo", "type": "media_asset", "schema_version": 2, "title": "Photo",
            "media_type": "image",
            "mime_type": "image/png", "byte_size": len(original), "sha256": sha,
            "git_blob_sha1": blob, "rights": {"permission_status": "verified"},
        }
        records["media_asset:photo"] = (media_record, preview.ROOT / "media.md", "")
        article = copy.deepcopy(records["article:a"][0])
        article["media_ids"] = ["media_asset:photo"]
        records["article:a"] = (article, records["article:a"][1], "![Photo](phdnews://media/photo)")
        build_input = {"primary_path": "assets/media/__mdp_incremental_test.png", "variants": []}
        with patch.object(preview.media_asset_manifest, "media_build_inputs", return_value=build_input):
            first = self.build(records, "b" * 40)
        article_page = self.read_page("articles/a/index.html")
        self.assertIn("<img", article_page)
        changed_bytes = bytes([137, 80, 78, 71, 13, 10, 26, 10]) + b"changed"
        asset.write_bytes(changed_bytes)
        with patch.object(preview.media_asset_manifest, "media_build_inputs", return_value=build_input):
            second = self.build(records, "c" * 40, ["assets/media/__mdp_incremental_test.png"])
        self.assertEqual(second["build_mode"], "asset-only")
        self.assertIn("Image unavailable", self.read_page("articles/a/index.html"))
        self.assertGreater(second["pages_rendered"], 2)
        self.assertGreater(first["rendered_html_count"], second["pages_rendered"])


class ChangedPathDetectionTests(unittest.TestCase):
    def test_change_classification_is_fail_closed(self):
        self.assertEqual(incremental.classify_changed_paths(["database/records/articles/a.md"]), ("incremental", None))
        self.assertEqual(incremental.classify_changed_paths(["assets/fonts/vazir/Vazir-Regular.woff2"]), ("asset-only", None))
        mode, reason = incremental.classify_changed_paths(["scripts/phdnews_preview.py"])
        self.assertEqual(mode, "full")
        self.assertIn("non-incremental", reason)
        mode, reason = incremental.classify_changed_paths(None)
        self.assertEqual(mode, "full")
        self.assertIn("unavailable", reason)

    def test_git_diff_reports_exact_changed_paths_and_renames(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.email", "preview-test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.name", "Preview Test"], check=True)
            file_a = root / "database/records/articles/a.md"
            file_a.parent.mkdir(parents=True)
            file_a.write_text("a", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-qm", "base"], check=True)
            base = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            file_a.write_text("b", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-qm", "change"], check=True)
            head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            paths, reason = preview.detect_changed_paths(root, base, head)
            self.assertIsNone(reason)
            self.assertEqual(paths, ["database/records/articles/a.md"])
            renamed = root / "database/records/articles/b.md"
            subprocess.run(["git", "-C", str(root), "mv", "database/records/articles/a.md", "database/records/articles/b.md"], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-qm", "rename"], check=True)
            renamed_head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            rename_paths, reason = preview.detect_changed_paths(root, head, renamed_head)
            self.assertIsNone(reason)
            self.assertEqual(set(rename_paths), {"database/records/articles/a.md", "database/records/articles/b.md"})
            paths, reason = preview.detect_changed_paths(root, "0" * 40, head)
            self.assertIsNone(paths)
            self.assertIn("history unavailable", reason)


if __name__ == "__main__":
    unittest.main()
