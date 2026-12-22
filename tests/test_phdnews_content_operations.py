from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import scripts.phdnews_content as content


class EditorialOperationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.content_dir = self.root / "database" / "records"
        self.schema_dir = self.root / "schemas" / "phdnews"
        self.relationships_dir = self.root / "database" / "relationships"
        (self.content_dir / "articles").mkdir(parents=True)
        (self.content_dir / "discussions").mkdir(parents=True)
        (self.schema_dir).mkdir(parents=True)
        self.relationships_dir.mkdir(parents=True)
        for name in ("record-envelope-v1.schema.json", "article-v1.schema.json",
                     "author-v1.schema.json", "media-asset-v1.schema.json",
                     "discussion-entry-v1.schema.json", "taxonomy-term-v1.schema.json",
                     "relationship-v1.schema.json", "page-definition-v1.schema.json", "menu-v1.schema.json", "icon-v1.schema.json",
                     "icon-map-v1.schema.json", "migration-exception-v1.schema.json",
                      "design-token-v1.schema.json", "theme-v1.schema.json", "responsive-contract-v1.schema.json", "creative-v1.schema.json", "placement-v1.schema.json", "site-setting-v1.schema.json",):
            (self.schema_dir / name).write_bytes((content.SCHEMAS / name).read_bytes())
        self.patchers = [
            patch.object(content, "ROOT", self.root),
            patch.object(content, "CONTENT", self.content_dir),
            patch.object(content, "RELATIONSHIPS", self.relationships_dir),
            patch.object(content, "SCHEMAS", self.schema_dir),
            patch.object(content, "verify_write_context", return_value=("a" * 40, "feat/test")),
        ]
        for item in self.patchers:
            item.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(lambda: [item.stop() for item in reversed(self.patchers)])

    def provenance(self):
        return {"origin": "editorial", "recorded_at": "2026-12-18T00:00:00Z"}

    def save_record(self, folder, record, body=""):
        path = self.content_dir / folder / (record["id"].split(":", 1)[1] + ".md")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content.serialize_document(record, body), encoding="utf-8")
        return path

    def input_file(self, name, payload):
        path = self.root / name
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return str(path)

    def test_clean_dataset_validates_author_media_and_article_references(self):
        author = {"id": "author:verified", "type": "author", "schema_version": 1,
                  "display_name": "Example Author", "identity_status": "source_id_verified",
                  "provenance": self.provenance()}
        media = {"id": "media_asset:verified", "type": "media_asset", "schema_version": 1,
                 "media_type": "image", "provenance": self.provenance()}
        article = {"id": "article:linked", "type": "article", "schema_version": 1,
                   "title": "Linked article", "body_format": "markdown",
                   "author_ids": ["author:verified"], "media_ids": ["media_asset:verified"],
                   "provenance": self.provenance()}
        self.save_record("authors", author)
        self.save_record("media-assets", media)
        self.save_record("articles", article, "Body")
        self.assertEqual(content.validate_dataset(), [])

    def test_create_article_persists_body_and_existing_tag_reference(self):
        tag = {"id": "tag:known", "type": "tag", "schema_version": 1,
               "name": "Research", "provenance": self.provenance()}
        self.save_record("taxonomy/tags", tag)
        args = argparse.Namespace(expected_base_sha="a" * 40, input=self.input_file("article.json", {
            "title": "New story", "body": "# New story\n\nText.",
            "tag_ids": ["tag:known"]
        }))
        with contextlib.redirect_stdout(io.StringIO()):
            content.command_create_article(args)
        records, errors = content.load_dataset()
        self.assertEqual(errors, [])
        article = next(record for record, _path, _body in records.values()
                       if record.get("title") == "New story")
        self.assertEqual(article["tag_ids"], ["tag:known"])
        _record, path, body = records[article["id"]]
        self.assertEqual(body, "# New story\n\nText.\n")
        self.assertTrue(path.is_file())

    def test_create_tag_writes_yaml_record_to_clean_taxonomy_directory(self):
        args = argparse.Namespace(name="New canonical tag", slug="new-canonical-tag", expected_base_sha="a" * 40)
        with contextlib.redirect_stdout(io.StringIO()):
            content.command_create_tag(args)
        records, errors = content.load_dataset()
        self.assertEqual(errors, [])
        created = next(record for record, _path, _body in records.values()
                       if record.get("name") == "New canonical tag")
        path = records[created["id"]][1]
        self.assertEqual(path.parent, self.content_dir / "taxonomy" / "tags")
        self.assertTrue(path.read_text(encoding="utf-8").startswith("---"))
        self.assertIn("type: tag", path.read_text(encoding="utf-8"))

    def test_create_tag_rejects_match_in_uncurated_extraction_tree(self):
        legacy_dir = self.root / "content" / "taxonomies" / "tags"
        legacy_dir.mkdir(parents=True)
        legacy = {"id": "tag:legacy", "type": "tag", "schema_version": 1,
                  "name": "Existing source tag", "slug": "existing-source-tag",
                  "provenance": {"origin": "legacy_migration",
                                 "recorded_at": "2026-12-18T00:00:00Z",
                                 "extraction_run": "migration:fixture",
                                 "source_repository": "p1458/phdnews",
                                 "source_commit": "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4",
                                 "extractor_version": "fixture/1",
                                 "mapping_rule_version": "fixture/1"}}
        (legacy_dir / "legacy.md").write_text(content.serialize_document(legacy, ""), encoding="utf-8")
        with self.assertRaisesRegex(content.ContentError, "uncurated extraction output"):
            content.command_create_tag(argparse.Namespace(name="Existing source tag", slug=None, expected_base_sha="a" * 40))

    def test_create_tag_rejects_case_insensitive_duplicate(self):
        tag = {"id": "tag:known", "type": "tag", "schema_version": 1,
               "name": "Research", "provenance": self.provenance()}
        self.save_record("taxonomies/tags", tag)
        with self.assertRaises(content.ContentError):
            content.command_create_tag(argparse.Namespace(name="research", slug="research", expected_base_sha="a" * 40))
        records, errors = content.load_dataset()
        self.assertEqual(errors, [])
        self.assertEqual(sum(r.get("type") == "tag" for r, _p, _b in records.values()), 1)

    def test_update_article_requires_current_sha_and_persists_changes(self):
        article = {"id": "article:one", "type": "article", "schema_version": 1,
                   "title": "Before", "body_format": "markdown",
                   "provenance": self.provenance()}
        path = self.save_record("articles", article, "Before body")
        expected = hashlib.sha256(path.read_bytes()).hexdigest()
        args = argparse.Namespace(
            id="article:one", expected_sha256=expected, expected_base_sha="a" * 40,
            input=self.input_file("update.json", {
                "record": {"title": "After"}, "body": "After body"
            })
        )
        with contextlib.redirect_stdout(io.StringIO()):
            content.command_update_article(args)
        updated, body = content.parse_document(path)
        self.assertEqual(updated["title"], "After")
        self.assertEqual(body, "After body\n")

    def test_update_article_rejects_stale_sha_without_modification(self):
        article = {"id": "article:one", "type": "article", "schema_version": 1,
                   "title": "Before", "body_format": "markdown",
                   "provenance": self.provenance()}
        path = self.save_record("articles", article, "Before body")
        original = path.read_bytes()
        args = argparse.Namespace(
            id="article:one", expected_sha256="0" * 64, expected_base_sha="a" * 40,
            input=self.input_file("stale.json", {"record": {"title": "Overwrite"}})
        )
        with self.assertRaises(content.ContentError):
            content.command_update_article(args)
        self.assertEqual(path.read_bytes(), original)

    def test_reply_creates_pending_child_with_inherited_thread_target(self):
        parent = {
            "id": "discussion_entry:root", "type": "discussion_entry",
            "schema_version": 1, "permalink_key": "root",
            "comment_type": "topic", "body_format": "markdown",
            "thread_root_id": None, "commented_on_id": "article:story",
            "has_parent": False, "reply_count": 0, "moderation_status": "approved",
            "author": {"identity_status": "not_exposed", "display_name": None},
            "provenance": self.provenance()
        }
        article = {"id": "article:story", "type": "article", "schema_version": 1,
                   "title": "Story", "body_format": "markdown",
                   "provenance": self.provenance()}
        self.save_record("articles", article)
        self.save_record("discussions", parent)
        args = argparse.Namespace(expected_base_sha="a" * 40, parent_id="discussion_entry:root",
                                  input=self.input_file("reply.json", {"body": "A reply"}))
        with contextlib.redirect_stdout(io.StringIO()):
            content.command_reply(args)
        records, errors = content.load_dataset()
        self.assertEqual(errors, [])
        reply = next(record for record, _path, _body in records.values()
                     if record.get("parent_id") == "discussion_entry:root")
        self.assertEqual(reply["thread_root_id"], "discussion_entry:root")
        self.assertEqual(reply["commented_on_id"], "article:story")
        self.assertEqual(reply["moderation_status"], "pending")
        self.assertEqual(records[reply["id"]][2], "A reply\n")

    def test_list_and_show_read_records_by_stable_id(self):
        article = {"id": "article:one", "type": "article", "schema_version": 1,
                   "title": "Readable", "body_format": "markdown",
                   "provenance": self.provenance()}
        self.save_record("articles", article, "Body")
        listing = io.StringIO()
        with contextlib.redirect_stdout(listing):
            content.command_list(argparse.Namespace(type="article", tag_id=None))
        self.assertIn("article:one", listing.getvalue())
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            content.command_show(argparse.Namespace(id="article:one"))
        self.assertIn('"body": "Body', shown.getvalue())


if __name__ == "__main__":
    unittest.main()
