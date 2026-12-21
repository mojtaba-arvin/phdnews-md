from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from materialize_taxonomy_route_payloads import git_blob_sha, run_materialization


class TaxonomyPayloadMaterializationTests(unittest.TestCase):
    def manifest(self, source: bytes, source_path="gatsby-site/public/page-data/example/page-data.json"):
        return {"files": [{
            "source_path": source_path,
            "source_git_blob_sha": git_blob_sha(source),
            "destination_path": "migration/snapshots/build/taxonomy-route-payloads/" + source_path,
        }]}

    def test_digest_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_root = root / "source"
            source = source_root / "gatsby-site/public/page-data/example/page-data.json"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"tampered")
            manifest = self.manifest(b"original")
            result = run_materialization(manifest, source_root, root, apply=True)
            self.assertFalse(result["success"])
            self.assertEqual(result["summary"]["digest_mismatch"], 1)

    def test_missing_source_is_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = run_materialization(self.manifest(b"original"), root / "source", root, apply=True)
            self.assertFalse(result["success"])
            self.assertEqual(result["summary"]["unavailable"], 1)

    def test_duplicate_identity_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = self.manifest(b"original")
            manifest["files"].append(dict(manifest["files"][0]))
            result = run_materialization(manifest, root / "source", root, apply=True)
            self.assertFalse(result["success"])
            self.assertIn("duplicate payload identity/path", result["errors"][0])

    def test_repeat_execution_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_root = root / "source"
            source = source_root / "gatsby-site/public/page-data/example/page-data.json"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"original")
            manifest = self.manifest(b"original")
            first = run_materialization(manifest, source_root, root, apply=True)
            second = run_materialization(manifest, source_root, root, apply=True)
            self.assertTrue(first["success"])
            self.assertEqual(first["summary"]["added"], 1)
            self.assertTrue(second["success"])
            self.assertEqual(second["summary"]["unchanged"], 1)


    def test_check_mode_verifies_existing_payloads_without_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_root = root / "source"
            source = source_root / "gatsby-site/public/page-data/example/page-data.json"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"original")
            manifest = self.manifest(b"original")
            first = run_materialization(manifest, source_root, root, apply=True)
            destination = root / manifest["files"][0]["destination_path"]
            original = destination.read_bytes()
            checked = run_materialization(manifest, source_root, root, apply=False)
            self.assertTrue(first["success"])
            self.assertTrue(checked["success"])
            self.assertEqual(checked["mode"], "check")
            self.assertEqual(checked["summary"]["unchanged"], 1)
            self.assertEqual(destination.read_bytes(), original)

    def test_check_mode_detects_missing_payload_without_creating_it(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_root = root / "source"
            source = source_root / "gatsby-site/public/page-data/example/page-data.json"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"original")
            manifest = self.manifest(b"original")
            checked = run_materialization(manifest, source_root, root, apply=False)
            destination = root / manifest["files"][0]["destination_path"]
            self.assertFalse(checked["success"])
            self.assertEqual(checked["mode"], "check")
            self.assertEqual(checked["files"][0]["status"], "missing_destination")
            self.assertFalse(destination.exists())

    def test_check_mode_detects_changed_destination_without_overwriting(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_root = root / "source"
            source = source_root / "gatsby-site/public/page-data/example/page-data.json"
            source.parent.mkdir(parents=True)
            source.write_bytes(b"original")
            manifest = self.manifest(b"original")
            run_materialization(manifest, source_root, root, apply=True)
            destination = root / manifest["files"][0]["destination_path"]
            destination.write_bytes(b"local-change")
            checked = run_materialization(manifest, source_root, root, apply=False)
            self.assertFalse(checked["success"])
            self.assertEqual(checked["files"][0]["status"], "changed")
            self.assertEqual(destination.read_bytes(), b"local-change")


if __name__ == "__main__":
    unittest.main()
