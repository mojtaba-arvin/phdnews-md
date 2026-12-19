from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import scripts.phdnews_content as content

class EditorialCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.content_dir = self.root / "database" / "records"
        self.schema_dir = self.root / "schemas" / "phdnews"
        self.relationships_dir = self.root / "database" / "relationships"
        (self.content_dir / "articles").mkdir(parents=True)
        (self.schema_dir).mkdir(parents=True)
        self.relationships_dir.mkdir(parents=True)
        for name in ("record-envelope-v1.schema.json", "article-v1.schema.json",
                     "author-v1.schema.json", "media-asset-v1.schema.json",
                     "discussion-entry-v1.schema.json", "taxonomy-term-v1.schema.json",
                     "relationship-v1.schema.json", "page-definition-v1.schema.json", "menu-v1.schema.json", "icon-v1.schema.json",
                     "icon-map-v1.schema.json", "migration-exception-v1.schema.json",
                      "design-token-v1.schema.json", "theme-v1.schema.json", "responsive-contract-v1.schema.json", "creative-v1.schema.json", "placement-v1.schema.json", "site-setting-v1.schema.json",):
            (self.schema_dir / name).write_bytes((content.SCHEMAS / name).read_bytes())
        self.patchers = [patch.object(content, "ROOT", self.root),
                         patch.object(content, "CONTENT", self.content_dir),
                         patch.object(content, "RELATIONSHIPS", self.relationships_dir),
                         patch.object(content, "SCHEMAS", self.schema_dir)]
        for p in self.patchers: p.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(lambda: [p.stop() for p in reversed(self.patchers)])

    def provenance(self):
        return {"origin": "editorial", "recorded_at": "2026-12-18T00:00:00Z"}

    def test_frontmatter_round_trip(self):
        record = {"id":"article:one","type":"article","schema_version":1,
                  "title":"Test","body_format":"markdown","provenance":self.provenance()}
        path = self.content_dir / "articles" / "one.md"
        serialized = content.serialize_document(record, "# Body")
        self.assertIn("id: article:one", serialized)
        self.assertNotIn('{\n  "id"', serialized)
        path.write_text(serialized, encoding="utf-8")
        loaded, body = content.parse_document(path)
        self.assertEqual(loaded, record)
        self.assertEqual(body, "# Body\n")

    def test_empty_body_serialization_has_no_trailing_blank_line(self):
        record = {"id": "article:empty", "type": "article", "schema_version": 1,
                  "title": "Empty body", "body_format": "markdown",
                  "provenance": self.provenance()}
        serialized = content.serialize_document(record, "")
        self.assertTrue(serialized.endswith("---\n"))
        self.assertFalse(serialized.endswith("---\n\n"))
        path = self.content_dir / "articles" / "empty.md"
        path.write_text(serialized, encoding="utf-8")
        loaded, body = content.parse_document(path)
        self.assertEqual(loaded, record)
        self.assertEqual(body, "")

    def test_author_and_media_schemas_are_registered_for_clean_database_validation(self):
        schemas, registry = content.load_schema_registry()
        self.assertIn("author", schemas)
        self.assertIn("site_setting", schemas)
        self.assertIn("media_asset", schemas)
        author = {"id": "author:verified", "type": "author", "schema_version": 1,
                  "display_name": "Example Author",
                  "provenance": self.provenance()}
        media = {"id": "media_asset:verified", "type": "media_asset",
                 "schema_version": 1, "media_type": "image",
                 "provenance": self.provenance()}
        self.assertEqual(content.validate_record(author, Path("author.md"), schemas, registry), [])
        self.assertEqual(content.validate_record(media, Path("media.md"), schemas, registry), [])

    def test_nested_media_references_are_checked(self):
        author = {"type": "author", "profile_media_id": "media_asset:missing-profile"}
        article = {"type": "article", "seo": {
            "open_graph": {"image_id": "media_asset:missing-og"},
            "twitter": {"image_id": "media_asset:missing-twitter"},
        }}
        errors = content.validate_references(author, {}, Path("author.md"))
        errors += content.validate_references(article, {}, Path("article.md"))
        self.assertTrue(any("profile_media_id reference media_asset:missing-profile" in e for e in errors))
        self.assertTrue(any("seo.open_graph.image_id reference media_asset:missing-og" in e for e in errors))
        self.assertTrue(any("seo.twitter.image_id reference media_asset:missing-twitter" in e for e in errors))

    def test_unknown_schema_field_rejected(self):
        record = {"id":"article:one","type":"article","schema_version":1,
                  "title":"Test","body_format":"markdown","provenance":self.provenance(),
                  "unknown_field":True}
        schemas, registry = content.load_schema_registry()
        self.assertTrue(content.validate_record(record, Path("one.md"), schemas, registry))

    def test_missing_reference_rejected(self):
        article = {"id":"article:one","type":"article","schema_version":1,
                   "title":"Test","body_format":"markdown","tag_ids":["tag:missing"],
                   "provenance":self.provenance()}
        self.assertTrue(content.validate_references(article, {}, Path("one.md")))

    def test_author_and_media_references_are_checked_in_clean_database(self):
        article = {"id": "article:one", "type": "article",
                   "author_ids": ["author:missing"],
                   "media_ids": ["media_asset:missing"]}
        errors = content.validate_references(article, {}, Path("article.md"))
        self.assertTrue(any("unresolved author_ids reference author:missing" in e for e in errors))
        self.assertTrue(any("unresolved media_ids reference media_asset:missing" in e for e in errors))

    def test_duplicate_identity_rejected(self):
        record = {"id":"article:one","type":"article","schema_version":1,
                  "title":"Test","body_format":"markdown","provenance":self.provenance()}
        path = self.content_dir / "articles" / "one.md"
        path.write_text(content.serialize_document(record, "one"), encoding="utf-8")
        duplicate = self.content_dir / "articles" / "two.md"
        duplicate.write_text(content.serialize_document(record, "two"), encoding="utf-8")
        _records, errors = content.load_dataset()
        self.assertTrue(any("duplicate id article:one" in e for e in errors))

    def test_clean_database_rejects_unregistered_record_types(self):
        record = {"id": "future_record:one", "type": "future_record",
                  "schema_version": 1, "provenance": self.provenance()}
        path = self.content_dir / "articles" / "unknown.md"
        path.write_text(content.serialize_document(record, ""), encoding="utf-8")
        self.assertTrue(any("unsupported record type" in error
                            for error in content.validate_dataset()))
        self.assertEqual(content.validate_dataset(allow_unknown_types=True), [])

    def test_typed_internal_link_resolves_by_stable_id_and_type(self):
        tag = {"id": "tag:abc123", "type": "tag"}
        records = {"tag:abc123": (tag, Path("tag.md"), "")}
        body = '[tag](phdnews://tag/abc123#details "taxonomy")'
        self.assertEqual(content.validate_body_links(body, records, Path("article.md")), [])

    def test_typed_internal_link_rejects_missing_target(self):
        errors = content.validate_body_links('[tag](phdnews://tag/missing)', {}, Path("article.md"))
        self.assertTrue(any("unresolved typed body link tag:missing" in error for error in errors))

    def test_typed_internal_link_rejects_wrong_target_type(self):
        category = {"id": "tag:abc123", "type": "category"}
        records = {"tag:abc123": (category, Path("category.md"), "")}
        errors = content.validate_body_links('[tag](phdnews://tag/abc123)', records, Path("article.md"))
        self.assertTrue(any("expected tag" in error for error in errors))

    def test_typed_internal_link_rejects_unknown_kind(self):
        errors = content.validate_body_links('[x](phdnews://unknown/abc123)', {}, Path("article.md"))
        self.assertTrue(any("unsupported typed internal link kind" in error for error in errors))

    def test_record_scanner_ignores_readme_files(self):
        (self.content_dir / "README.md").write_text("# Collection notes", encoding="utf-8")
        records, errors = content.load_dataset()
        self.assertEqual(records, {})
        self.assertEqual(errors, [])

    def test_serialization_is_deterministic(self):
        record = {"id":"article:one","type":"article","schema_version":1,
                  "title":"Test","body_format":"markdown","provenance":self.provenance()}
        self.assertEqual(content.serialize_document(record, "Body"),
                         content.serialize_document(record, "Body"))

if __name__ == "__main__":
    unittest.main()
