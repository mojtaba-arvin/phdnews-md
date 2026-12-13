from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "tools" / "migration" / "extract_page_data.py"
SPEC = importlib.util.spec_from_file_location("extract_page_data", MODULE_PATH)
assert SPEC and SPEC.loader
extractor = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(extractor)


class PageDataExtractorTests(unittest.TestCase):
    def test_git_blob_sha_matches_git_object_hash(self):
        self.assertEqual(extractor.git_blob_sha(b"hello"), "b6fc4c620b67d95f953a5c1c1230aaab5db5a1b0")

    def test_classifies_paths_relative_to_page_data_root_and_prefixed_paths(self):
        cases = {
            "app-data.json": "runtime-app-metadata",
            "shared/1982/page-data.json": "article-route",
            "status/017110/page-data.json": "discussion-route",
            "channels/example/page-data.json": "channel-route",
            "hashtags/example/page-data.json": "hashtag-route",
            "topics/page-data.json": "topics-index",
            "page-data/shared/1982/page-data.json": "article-route",
            "gatsby-site/public/page-data/status/017110/page-data.json": "discussion-route",
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(extractor.classify(path), expected)

    def test_extracts_payload_provenance_and_reconciles_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "public" / "page-data"
            output = root / "output"
            source.mkdir(parents=True)
            payload = {
                "path": "/shared/1982/",
                "componentChunkName": "component---src-templates-shared-js",
                "result": {"data": {"wpPost": {"databaseId": 1982, "title": "Example"}}},
            }
            raw = json.dumps(payload, separators=(",", ":")).encode()
            (source / "shared").mkdir()
            (source / "shared" / "valid.json").write_bytes(raw)
            manifest = root / "manifest.yaml"
            manifest.write_text(
                '  - path: "gatsby-site/public/page-data/shared/valid.json"\\n'
                f'    git_blob_sha: "{extractor.git_blob_sha(raw)}"\\n',
                encoding="utf-8",
            )
            argv = [
                "extract_page_data.py", "--source-root", str(source),
                "--output-dir", str(output), "--source-commit", "a" * 40,
                "--manifest", str(manifest),
            ]
            with patch.object(sys, "argv", argv):
                self.assertEqual(extractor.main(), 0)

            ir_path = output / "page-data.ir.jsonl"
            report_path = output / "page-data-extraction-report.json"
            first_ir = ir_path.read_bytes()
            first_report = report_path.read_bytes()
            record = json.loads(first_ir.decode().splitlines()[0])
            self.assertEqual(record["route"], "/shared/1982/")
            self.assertEqual(record["payload"]["wpPost"]["databaseId"], 1982)
            self.assertEqual(record["source"]["kind"], "article-route")
            self.assertEqual(record["source"]["git_blob_sha1"], extractor.git_blob_sha(raw))
            self.assertEqual(record["source"]["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(record["source"]["commit"], "a" * 40)
            report = json.loads(first_report)
            self.assertEqual(report["manifest_reconciliation"]["manifest_files"], 1)
            self.assertEqual(report["manifest_reconciliation"]["missing_source_paths"], [])
            self.assertEqual(report["manifest_reconciliation"]["unexpected_source_paths"], [])
            self.assertEqual(report["manifest_reconciliation"]["blob_sha_mismatches"], [])

            with patch.object(sys, "argv", argv):
                self.assertEqual(extractor.main(), 0)
            self.assertEqual(ir_path.read_bytes(), first_ir)
            self.assertEqual(report_path.read_bytes(), first_report)

    def test_manifest_hash_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "page-data"
            source.mkdir()
            (source / "app-data.json").write_text("{}", encoding="utf-8")
            manifest = root / "manifest.yaml"
            manifest.write_text(
                '  - path: "gatsby-site/public/page-data/app-data.json"\\n'
                f'    git_blob_sha: "{"0" * 40}"\\n',
                encoding="utf-8",
            )
            argv = [
                "extract_page_data.py", "--source-root", str(source),
                "--output-dir", str(root / "out"), "--source-commit", "b" * 40,
                "--manifest", str(manifest),
            ]
            with patch.object(sys, "argv", argv):
                self.assertEqual(extractor.main(), 2)


if __name__ == "__main__":
    unittest.main()
