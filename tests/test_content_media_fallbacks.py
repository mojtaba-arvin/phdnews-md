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

    def test_generated_jpeg_encoder_is_deterministic_and_preserves_dimensions(self):
        from io import BytesIO
        from PIL import Image
        from scripts.generate_content_media_derivatives import encode_jpeg

        source = BytesIO()
        Image.new("RGB", (500, 889), (80, 120, 160)).save(source, format="WEBP", quality=82)
        first = encode_jpeg(source.getvalue(), (500, 889))
        second = encode_jpeg(source.getvalue(), (500, 889))
        self.assertEqual(first, second)
        with Image.open(BytesIO(first)) as image:
            self.assertEqual(image.format, "JPEG")
            self.assertEqual(image.size, (500, 889))

    def test_generated_jpeg_encoder_rejects_wrong_dimensions_and_invalid_source(self):
        from io import BytesIO
        from PIL import Image
        from scripts.generate_content_media_derivatives import DerivativeError, encode_jpeg

        wrong_size = BytesIO()
        Image.new("RGB", (640, 360)).save(wrong_size, format="WEBP")
        with self.assertRaises(DerivativeError):
            encode_jpeg(wrong_size.getvalue(), (500, 889))
        with self.assertRaises(DerivativeError):
            encode_jpeg(b"not an image", (500, 889))

    def test_validates_generated_derivative_with_independent_source_and_output_hashes(self):
        import hashlib
        from io import BytesIO
        from PIL import Image
        from scripts.generate_content_media_derivatives import encode_jpeg

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            media_id = "12345678-1234-1234-1234-123456789012"
            missing = f"docs/i/{media_id}/500x889/sample.jpg"
            webp_source = f"docs/i/{media_id}/500x889/sample.webp"
            source_destination = root / "migration/assets/legacy/phdnews-m" / webp_source
            source_destination.parent.mkdir(parents=True)
            source = BytesIO()
            Image.new("RGB", (500, 889), (50, 90, 130)).save(source, format="WEBP")
            source_bytes = source.getvalue()
            source_destination.write_bytes(source_bytes)
            jpeg_bytes = encode_jpeg(source_bytes, (500, 889))
            generated = f"migration/assets/generated/content-media-fallbacks/{media_id}/500x889/sample.jpg"
            generated_path = root / generated
            generated_path.parent.mkdir(parents=True)
            generated_path.write_bytes(jpeg_bytes)
            item = {
                "missing_source_path": missing, "media_id": media_id, "rendition": "500x889",
                "occurrences": 3, "fallback_source_path": webp_source,
                "fallback_destination_path": generated,
                "source_blob_sha": git_blob_sha(source_bytes),
                "destination_blob_sha": git_blob_sha(jpeg_bytes),
                "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
                "destination_sha256": hashlib.sha256(jpeg_bytes).hexdigest(),
                "width": 500, "height": 889, "browser_coverage": "all_browsers",
                "encoder": {"version": "13.0.0"}, "disposition": "generated_jpeg_derivative",
            }
            report = {"summary": {"affected_url_occurrences": 3}, "fallbacks": [item]}
            self.assertNotEqual(item["source_blob_sha"], item["destination_blob_sha"])
            self.assertEqual(validate(report, root), [])
            generated_path.write_bytes(jpeg_bytes + b"tampered")
            self.assertTrue(any("destination Git blob SHA mismatch" in error for error in validate(report, root)))

    def test_rejects_destination_blob_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = self.fixture(root)
            report["fallbacks"][0]["destination_blob_sha"] = "0" * 40
            self.assertTrue(any("SHAs differ" in error for error in validate(report, root)))


if __name__ == "__main__":
    unittest.main()
