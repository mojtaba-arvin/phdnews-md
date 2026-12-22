from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import scripts.phdnews_content as content
import scripts.phdnews_content_writes as writes


class GenericRecordWriteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.records = self.root / "database" / "records"
        self.relationships = self.root / "database" / "relationships"
        self.records.mkdir(parents=True)
        self.relationships.mkdir(parents=True)
        self.patchers = [
            patch.object(content, "ROOT", self.root),
            patch.object(content, "CONTENT", self.records),
            patch.object(content, "RELATIONSHIPS", self.relationships),
            patch.object(content, "SCHEMAS", content.SCHEMAS),
        ]
        for item in self.patchers:
            item.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(lambda: [item.stop() for item in reversed(self.patchers)])

    def provenance(self):
        return {"origin": "editorial", "recorded_at": "2026-12-22T00:00:00Z"}

    def save_record(self, root, folder, record, body=""):
        path = root / folder / (record["id"].split(":", 1)[1] + ".md")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content.serialize_document(record, body), encoding="utf-8")
        return path

    def input_file(self, name, payload):
        path = self.root / name
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return str(path)

    def run_write(self, function, args):
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/test")):
            return function(args, content)

    def test_record_path_maps_every_supported_record_family(self):
        self.assertEqual(set(writes.RECORD_FOLDERS), set(content.SCHEMA_FILES) - {"relationship"})
        for kind, folder in writes.RECORD_FOLDERS.items():
            prefix = writes.ID_PREFIXES.get(kind, kind)
            record = {"id": f"{prefix}:sample-1", "type": kind}
            with self.subTest(kind=kind):
                self.assertEqual(
                    writes.record_path(content, kind, record),
                    self.records / folder / "sample-1.md",
                )

    def test_relationship_paths_are_deterministic_and_typed(self):
        cases = {
            "navigates_to": ("menu", "page_definition", "navigation"),
            "maps_icon": ("icon_map", "icon", "navigation"),
            "uses_design_token": ("theme", "design_token", "design"),
            "uses_breakpoint": ("responsive_contract", "design_token", "design"),
            "uses_creative": ("placement", "creative", "advertising"),
            "uses_font_face": ("design_token", "media_asset", "presentation"),
        }
        for relation, (source_type, target_type, folder) in cases.items():
            record = {
                "id": f"relationship:{relation}-sample",
                "type": "relationship",
                "relationship_type": relation,
                "from": {"id": f"{source_type}:source", "type": source_type},
                "to": {"id": f"{writes.ID_PREFIXES.get(target_type, target_type)}:target", "type": target_type},
            }
            with self.subTest(relationship_type=relation):
                self.assertEqual(
                    writes.record_path(content, "relationship", record),
                    self.relationships / folder / f"{relation}-sample.md",
                )

    def test_relationship_rejects_unknown_type_and_mismatched_endpoints(self):
        unknown = {
            "id": "relationship:unknown", "type": "relationship",
            "relationship_type": "invented_relation",
            "from": {"id": "menu:main", "type": "menu"},
            "to": {"id": "page:home", "type": "page_definition"},
        }
        with self.assertRaisesRegex(content.ContentError, "unsupported relationship_type"):
            writes.record_path(content, "relationship", unknown)

        mismatched = {
            "id": "relationship:wrong", "type": "relationship",
            "relationship_type": "uses_creative",
            "from": {"id": "placement:sidebar", "type": "placement"},
            "to": {"id": "media_asset:hero", "type": "media_asset"},
        }
        with self.assertRaisesRegex(content.ContentError, "requires to.type"):
            writes.record_path(content, "relationship", mismatched)

    def test_record_path_rejects_unsafe_identity_suffix(self):
        record = {"id": "tag:../../outside", "type": "tag"}
        with self.assertRaisesRegex(content.ContentError, "unsafe stable ID suffix"):
            writes.record_path(content, "tag", record)

    def test_create_validates_schema_provenance_and_unique_slug(self):
        payload = {
            "record": {
                "id": "tag:new-tag", "type": "tag", "schema_version": 1,
                "name": "New tag", "slug": "new-tag", "provenance": self.provenance(),
            },
            "body": "",
        }
        args = argparse.Namespace(
            type="tag", expected_base_sha="a" * 40,
            input=self.input_file("create.json", payload),
        )
        with contextlib.redirect_stdout(io.StringIO()):
            self.run_write(writes.command_create, args)
        created = self.records / "taxonomy" / "tags" / "new-tag.md"
        self.assertTrue(created.is_file())
        saved, body = content.parse_document(created)
        self.assertEqual(saved["id"], "tag:new-tag")
        self.assertEqual(saved["provenance"], self.provenance())
        self.assertEqual(body, "")

        duplicate = {
            "record": {
                "id": "tag:duplicate", "type": "tag", "schema_version": 1,
                "name": "Different label", "slug": "new-tag", "provenance": self.provenance(),
            }
        }
        args.input = self.input_file("duplicate.json", duplicate)
        with self.assertRaisesRegex(content.ContentError, "duplicate tag.slug"):
            self.run_write(writes.command_create, args)
        self.assertFalse((self.records / "taxonomy" / "tags" / "duplicate.md").exists())

    def test_create_rejects_missing_provenance_without_writing(self):
        payload = {"record": {
            "id": "tag:missing-provenance", "type": "tag", "schema_version": 1,
            "name": "No provenance", "slug": "no-provenance",
        }}
        args = argparse.Namespace(
            type="tag", expected_base_sha="a" * 40,
            input=self.input_file("invalid.json", payload),
        )
        with self.assertRaises(content.ContentError):
            self.run_write(writes.command_create, args)
        self.assertFalse((self.records / "taxonomy" / "tags" / "missing-provenance.md").exists())

    def test_update_preserves_provenance_and_rejects_immutable_fields(self):
        record = {
            "id": "tag:existing", "type": "tag", "schema_version": 1,
            "name": "Before", "slug": "before", "provenance": self.provenance(),
        }
        path = self.save_record(self.records, "taxonomy/tags", record)
        args = argparse.Namespace(
            id="tag:existing", expected_base_sha="a" * 40,
            expected_record_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            input=self.input_file("update.json", {"patch": {"name": "After"}}),
        )
        with contextlib.redirect_stdout(io.StringIO()):
            self.run_write(writes.command_update, args)
        updated, _body = content.parse_document(path)
        self.assertEqual(updated["name"], "After")
        self.assertEqual(updated["provenance"], self.provenance())
        self.assertEqual(updated["slug"], "before")

        original = path.read_bytes()
        args.input = self.input_file("immutable.json", {"patch": {"provenance": self.provenance()}})
        args.expected_record_sha256 = None
        with self.assertRaisesRegex(content.ContentError, "immutable identity/provenance"):
            self.run_write(writes.command_update, args)
        self.assertEqual(path.read_bytes(), original)

    def test_update_rejects_stale_record_sha_and_dangling_typed_reference(self):
        tag = {
            "id": "tag:known", "type": "tag", "schema_version": 1,
            "name": "Known", "slug": "known", "provenance": self.provenance(),
        }
        article = {
            "id": "article:story", "type": "article", "schema_version": 1,
            "title": "Story", "body_format": "markdown", "tag_ids": ["tag:known"],
            "provenance": self.provenance(),
        }
        tag_path = self.save_record(self.records, "taxonomy/tags", tag)
        article_path = self.save_record(self.records, "articles", article, "Body")
        stale = argparse.Namespace(
            id="tag:known", expected_base_sha="a" * 40, expected_record_sha256="0" * 64,
            input=self.input_file("stale.json", {"patch": {"name": "Overwrite"}}),
        )
        original_tag = tag_path.read_bytes()
        with self.assertRaisesRegex(content.ContentError, "stale record"):
            self.run_write(writes.command_update, stale)
        self.assertEqual(tag_path.read_bytes(), original_tag)

        dangling = argparse.Namespace(
            id="article:story", expected_base_sha="a" * 40, expected_record_sha256=None,
            input=self.input_file("dangling.json", {"patch": {"tag_ids": ["tag:missing"]}}),
        )
        original_article = article_path.read_bytes()
        with self.assertRaises(content.ContentError):
            self.run_write(writes.command_update, dangling)
        self.assertEqual(article_path.read_bytes(), original_article)

    def test_update_rejects_noncanonical_existing_path(self):
        record = {
            "id": "tag:existing", "type": "tag", "schema_version": 1,
            "name": "Existing", "slug": "existing", "provenance": self.provenance(),
        }
        path = self.save_record(self.records, "taxonomies/tags", record)
        args = argparse.Namespace(
            id="tag:existing", expected_base_sha="a" * 40, expected_record_sha256=None,
            input=self.input_file("path.json", {"patch": {"name": "Changed"}}),
        )
        original = path.read_bytes()
        with self.assertRaisesRegex(content.ContentError, "not stored at its canonical path"):
            self.run_write(writes.command_update, args)
        self.assertEqual(path.read_bytes(), original)

    def test_write_context_rejects_stale_base_main_branch_and_dirty_tree(self):
        expected = "a" * 40
        with patch.object(writes.subprocess, "run", side_effect=[SimpleNamespace(stdout="b" * 40)]):
            with self.assertRaisesRegex(content.ContentError, "stale base"):
                writes.verify_write_context(content, expected)

        with patch.object(writes.subprocess, "run", side_effect=[
            SimpleNamespace(stdout=expected), SimpleNamespace(stdout="main")
        ]):
            with self.assertRaisesRegex(content.ContentError, "forbidden on the default"):
                writes.verify_write_context(content, expected)

        with patch.object(writes.subprocess, "run", side_effect=[
            SimpleNamespace(stdout=expected), SimpleNamespace(stdout="feat/test"),
            SimpleNamespace(stdout=" M database/records/articles/story.md"),
        ]):
            with self.assertRaisesRegex(content.ContentError, "dirty worktree"):
                writes.verify_write_context(content, expected)

    def test_write_context_accepts_only_clean_feature_branch(self):
        expected = "a" * 40
        with patch.object(writes.subprocess, "run", side_effect=[
            SimpleNamespace(stdout=expected), SimpleNamespace(stdout="feat/issue-266-safe-record-writes"),
            SimpleNamespace(stdout=""),
        ]):
            self.assertEqual(
                writes.verify_write_context(content, expected),
                (expected, "feat/issue-266-safe-record-writes"),
            )

    def test_parser_exposes_generic_commands_and_requires_base_sha(self):
        parser = content.build_parser()
        create = parser.parse_args([
            "create", "--type", "page_definition", "--expected-base-sha", "a" * 40,
            "--input", "payload.json",
        ])
        self.assertEqual(create.type, "page_definition")
        update = parser.parse_args([
            "update", "--id", "tag:existing", "--expected-base-sha", "a" * 40,
            "--input", "patch.json",
        ])
        self.assertEqual(update.id, "tag:existing")
        with self.assertRaises(SystemExit):
            parser.parse_args(["create-tag", "--name", "missing-base"])


if __name__ == "__main__":
    unittest.main()
