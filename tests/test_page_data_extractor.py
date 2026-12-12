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
        self.assertEqual(
            extractor.git_blob_sha(b"hello"),
            "b6fc4c620b67d95f953a5c1c1230aaab5db5a1b0",
        )

    def test_classifies_known_page_data_route_families(self):
        cases = {
            "page-data/app-data.json": "runtime-app-metadata",
            "page-data/shared/1982/page-data.json": "article-route",
            "page-data/status/017110/page-data.json": "discussion-route",
            "page-data/channels/example/page-data.json": "channel-route",
            "page-data/hashtags/example/page-data.json": "hashtag-route",
            "page-data/topics/page-data.json": "topics-index",
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(extractor.classify(path), expected)

    def test_extracts_payload_provenance_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "page-data"
            output = root / "output"
            source.mkdir()
            payload = {
                "path": "/shared/1982/",
                "componentChunkName": "component---src-templates-shared-js",
                "result": {"data": {"wpPost": {"databaseId": 1982, "title": "Example"}}},
            }
            raw = json.dumps(payload, separators=(",", ":")).encode()
            (source / "valid.json").write_bytes(raw)
            (source / "broken.json").write_text("{invalid", encoding="utf-8")

            argv = [
                "extract_page_data.py",
                "--source-root", str(source),
                "--output-dir", str(output),
                "--source-commit", "a" * 40,
            ]
            with patch.object(sys, "argv", argv):
                self.assertEqual(extractor.main(), 2)

            ir_path = output / "page-data.ir.jsonl"
            report_path = output / "page-data-extraction-report.json"
            first_ir = ir_path.read_bytes()
            first_report = report_path.read_bytes()
            record = json.loads(first_ir.decode().splitlines()[0])
            self.assertEqual(record["route"], "/shared/1982/")
            self.assertEqual(record["payload"]["wpPost"]["databaseId"], 1982)
            self.assertEqual(record["source"]["git_blob_sha1"], extractor.git_blob_sha(raw))
            self.assertEqual(record["source"]["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(record["source"]["commit"], "a" * 40)
            report = json.loads(first_report)
            self.assertEqual(report["discovered_json_files"], 2)
            self.assertEqual(report["valid_objects"], 1)
            self.assertEqual(report["invalid_objects"], 1)
            self.assertEqual(report["errors"][0]["path"], "broken.json")

            with patch.object(sys, "argv", argv):
                self.assertEqual(extractor.main(), 2)
            self.assertEqual(ir_path.read_bytes(), first_ir)
            self.assertEqual(report_path.read_bytes(), first_report)


if __name__ == "__main__":
    unittest.main()
