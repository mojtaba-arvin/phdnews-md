from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

import scripts.phdnews_content as content


SOURCE_SHA = "a" * 40


class CanonicalExportTests(unittest.TestCase):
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
        ]
        for patcher in self.patchers:
            patcher.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(lambda: [patcher.stop() for patcher in reversed(self.patchers)])

    def add_record(self, root, filename, record, body=""):
        path = root / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content.serialize_document(record, body), encoding="utf-8")
        return path

    def export(self, source_sha=SOURCE_SHA):
        output = StringIO()
        args = Namespace(source_sha=source_sha, output="-")
        with patch.object(content, "validate_dataset", return_value=[]), \
             patch.object(content.subprocess, "run", side_effect=[
                 subprocess.CompletedProcess(
                     args=["git", "rev-parse", "HEAD"], returncode=0, stdout=SOURCE_SHA + "\n", stderr=""
                 ),
                 subprocess.CompletedProcess(
                     args=["git", "status"], returncode=0, stdout="", stderr=""
                 ),
             ]), redirect_stdout(output):
            content.command_export(args)
        return output.getvalue()

    def test_export_is_deterministic_pinned_and_includes_relationships(self):
        self.add_record(self.records, "articles/zulu.md", {
            "id": "article:zulu", "type": "article", "schema_version": 1,
            "body_grammar_version": 1, "title": "Zulu",
        }, "Article body.")
        self.add_record(self.relationships, "taxonomy/edge.md", {
            "id": "relationship:edge", "type": "relationship", "schema_version": 1,
            "from": {"id": "article:zulu", "type": "article"},
            "to": {"id": "topic:research", "type": "topic"},
        })

        first = self.export()
        second = self.export()
        self.assertEqual(first, second)
        document = json.loads(first)
        self.assertEqual(document["source_commit_sha"], SOURCE_SHA)
        self.assertEqual(document["record_count"], 2)
        self.assertEqual(
            [record["id"] for record in document["records"]],
            ["article:zulu", "relationship:edge"],
        )
        self.assertEqual(document["record_type_counts"], {"article": 1, "relationship": 1})
        self.assertEqual(
            document["schema_versions"],
            [
                {"record_type": "article", "schema_version": 1},
                {"record_type": "relationship", "schema_version": 1},
            ],
        )
        self.assertEqual(document["body_grammar_versions"], [1])
        self.assertEqual(document["records"][0]["body"], "Article body.\\n")

    def test_export_rejects_dirty_canonical_inputs(self):
        args = Namespace(source_sha=SOURCE_SHA, output="-")
        with patch.object(content.subprocess, "run", side_effect=[
            subprocess.CompletedProcess(
                args=["git", "rev-parse", "HEAD"], returncode=0, stdout=SOURCE_SHA + "\n", stderr=""
            ),
            subprocess.CompletedProcess(
                args=["git", "status"], returncode=0,
                stdout=" M database/records/articles/example.md\\n", stderr=""
            ),
        ]):
            with self.assertRaisesRegex(content.ContentError, "uncommitted or untracked"):
                content.command_export(args)

    def test_export_rejects_a_source_sha_that_does_not_match_checkout(self):
        args = Namespace(source_sha="b" * 40, output="-")
        with patch.object(content.subprocess, "run", return_value=subprocess.CompletedProcess(
            args=["git", "rev-parse", "HEAD"], returncode=0, stdout=SOURCE_SHA + "\n", stderr=""
        )):
            with self.assertRaisesRegex(content.ContentError, "source SHA mismatch"):
                content.command_export(args)

    def test_export_rejects_malformed_source_sha_before_git_lookup(self):
        args = Namespace(source_sha="not-a-commit", output="-")
        with patch.object(content.subprocess, "run") as git:
            with self.assertRaisesRegex(content.ContentError, "full lowercase 40-character"):
                content.command_export(args)
        git.assert_not_called()


if __name__ == "__main__":
    unittest.main()
