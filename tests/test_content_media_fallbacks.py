from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_content_media_fallbacks import git_blob_sha, validate


class ContentMediaFallbackTests(unittest.TestCase):
    def fixture(self, root: Path):
        data = b"same identity fallback fixture"
        blob = git_blob_sha(data)
        destination = root / "migration/assets/legacy/phdnews-m/docs/i/12345678-1234-1234-1234-123456789012/1280x1280/sample.jpg"
        destination.parent.mkdir(parents=True)
        destination.write_bytes(data)
        return {
            "summary": {"affected_url_occurrences": 3},
            "fallbacks": [{
                "missing_source_path": "docs/i/12345678-1234-1234-1234-123456789012/1280x1280/sample.webp",
                "media_id": "12345678-1234-1234-1234-123456789012",
                "rendition": "1280x1280",
                "occurrences": 3,
                "fallback_source_path": "docs/i/12345678-1234-1234-1234-123456789012/1280x1280/sample.jpg",
                "fallback_destination_path": str(destination.relative_to(root)),
                "source_blob_sha": blob,
                "destination_blob_sha": blob,
            }]
        }

    def test_accepts_same_identity_same_dimensions_and_matching_blob(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(validate(self.fixture(root), root), [])

    def test_rejects_cross_asset_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = self.fixture(root)
            report["fallbacks"][0]["fallback_source_path"] = "docs/i/other/1280x1280/sample.jpg"
            self.assertTrue(any("media UUID" in error for error in validate(report, root)))

    def test_rejects_dimension_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = self.fixture(root)
            report["fallbacks"][0]["fallback_source_path"] = "docs/i/12345678-1234-1234-1234-123456789012/640x640/sample.jpg"
            self.assertTrue(any("dimensions" in error for error in validate(report, root)))

    def test_rejects_destination_blob_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = self.fixture(root)
            report["fallbacks"][0]["destination_blob_sha"] = "0" * 40
            self.assertTrue(any("SHAs differ" in error for error in validate(report, root)))


if __name__ == "__main__":
    unittest.main()
