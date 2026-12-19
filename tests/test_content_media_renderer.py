from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.migration.render_content_media import (
    MediaAssetMissing,
    MediaMimeMismatch,
    MediaRenderError,
    MediaUnsupportedForBrowser,
    detect_mime_type,
    git_blob_sha,
    render_img_tag,
    resolve_media_url,
)


JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"
WEBP_BYTES = b"RIFF\x16\x00\x00\x00WEBPVP8 \x0a\x00\x00\x00\x00\x00\x00\x9d\x01\x2a\x01\x00\x01\x00\x00\x00"


class ContentMediaRendererTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.media_id = "2dd67fca-3527-4804-a849-5e345691f615"
        self.rendition = "1280x1280"
        self.filename = "sample-image"
        self.source_path = f"docs/i/{self.media_id}/{self.rendition}/{self.filename}.jpg"
        self.url = f"https://phdnews.github.io/m/i/{self.media_id}/{self.rendition}/{self.filename}.jpg"
        self.destination_path = f"migration/assets/legacy/phdnews-m/{self.source_path}"
        self.asset_path = self.root / self.destination_path
        self.asset_path.parent.mkdir(parents=True, exist_ok=True)
        self.asset_path.write_bytes(JPEG_BYTES)
        self.sha = git_blob_sha(JPEG_BYTES)
        self.index = {
            self.url: {
                "url": self.url,
                "source_repo_path": self.source_path,
                "source_path_status": "found",
                "source_git_blob_sha": self.sha,
                "occurrences": 1,
            }
        }
        self.plan = {
            self.source_path: {
                "source_repo_path": self.source_path,
                "destination_path": self.destination_path,
                "source_git_blob_sha": self.sha,
            }
        }
        self.fallbacks = {}

    def tearDown(self):
        self.tempdir.cleanup()

    def resolve(self, supports_webp=True):
        return resolve_media_url(
            self.url,
            root=self.root,
            index_by_url=self.index,
            plan_by_source_path=self.plan,
            fallback_by_missing_path=self.fallbacks,
            supports_webp=supports_webp,
        )

    def test_detects_supported_jpeg_and_webp_formats(self):
        self.assertEqual(detect_mime_type("photo.jpg", JPEG_BYTES), "image/jpeg")
        self.assertEqual(detect_mime_type("photo.webp", WEBP_BYTES), "image/webp")

    def test_rejects_extension_and_binary_mime_mismatch(self):
        with self.assertRaises(MediaMimeMismatch):
            detect_mime_type("photo.jpg", WEBP_BYTES)

    def test_rejects_unsupported_media_format(self):
        with self.assertRaises(MediaRenderError):
            detect_mime_type("photo.png", b"\x89PNG\r\n\x1a\n")

    def test_missing_exact_file_is_not_silently_substituted(self):
        self.asset_path.unlink()
        with self.assertRaises(MediaAssetMissing):
            self.resolve()

    def test_resolves_exact_user_avatar_path(self):
        source_path = "docs/u/48-mojtaba.jpg"
        url = "https://phdnews.github.io/m/u/48-mojtaba.jpg"
        destination = f"migration/assets/legacy/phdnews-m/{source_path}"
        path = self.root / destination
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(JPEG_BYTES)
        sha = git_blob_sha(JPEG_BYTES)
        resolved = resolve_media_url(
            url,
            root=self.root,
            index_by_url={
                url: {
                    "url": url,
                    "source_repo_path": source_path,
                    "source_path_status": "found",
                    "source_git_blob_sha": sha,
                    "occurrences": 79,
                }
            },
            plan_by_source_path={
                source_path: {
                    "source_repo_path": source_path,
                    "destination_path": destination,
                    "source_git_blob_sha": sha,
                }
            },
            fallback_by_missing_path={},
        )
        self.assertEqual(resolved.destination_path, destination)
        self.assertEqual(resolved.mime_type, "image/jpeg")

    def test_resolves_exact_asset_and_renders_escaped_local_img_tag(self):
        resolved = self.resolve()
        self.assertEqual(resolved.disposition, "exact_source_asset")
        self.assertEqual(resolved.mime_type, "image/jpeg")
        tag = render_img_tag(
            self.url,
            'A "quoted" image',
            root=self.root,
            index_by_url=self.index,
            plan_by_source_path=self.plan,
            fallback_by_missing_path=self.fallbacks,
        )
        self.assertIn("data-media-mime=\"image/jpeg\"", tag)
        self.assertIn("alt=\"A &quot;quoted&quot; image\"", tag)
        self.assertIn("migration/assets/legacy/phdnews-m", tag)

    def test_resolves_verified_same_identity_jpeg_rendition_fallback(self):
        missing_path = f"docs/i/{self.media_id}/{self.rendition}/{self.filename}.jwebp"
        missing_url = f"https://phdnews.github.io/m/i/{self.media_id}/{self.rendition}/{self.filename}.jwebp"
        fallback = dict(
            missing_source_path=missing_path,
            media_id=self.media_id,
            rendition=self.rendition,
            fallback_source_path=self.source_path,
            fallback_destination_path=self.destination_path,
            source_blob_sha=self.sha,
            destination_blob_sha=self.sha,
            browser_coverage="all_browsers",
            disposition="same_identity_jpeg_fallback",
        )
        index = {
            missing_url: {
                "url": missing_url,
                "source_repo_path": missing_path,
                "source_path_status": "missing",
                "source_git_blob_sha": None,
                "occurrences": 3,
            }
        }
        resolved = resolve_media_url(
            missing_url,
            root=self.root,
            index_by_url=index,
            plan_by_source_path={},
            fallback_by_missing_path={missing_path: fallback},
        )
        self.assertEqual(resolved.destination_path, self.destination_path)
        self.assertEqual(resolved.disposition, "same_identity_jpeg_fallback")
        self.assertEqual(resolved.browser_coverage, "all_browsers")

    def test_webp_only_fallback_is_refused_for_non_webp_browser(self):
        missing_path = f"docs/i/{self.media_id}/{self.rendition}/{self.filename}.jpg"
        fallback_path = f"docs/i/{self.media_id}/{self.rendition}/{self.filename}.webp"
        missing_url = f"https://phdnews.github.io/m/i/{self.media_id}/{self.rendition}/{self.filename}.jpg"
        fallback_destination = f"migration/assets/legacy/phdnews-m/{fallback_path}"
        fallback_file = self.root / fallback_destination
        fallback_file.parent.mkdir(parents=True, exist_ok=True)
        fallback_file.write_bytes(WEBP_BYTES)
        sha = git_blob_sha(WEBP_BYTES)
        fallback = {
            "missing_source_path": missing_path,
            "media_id": self.media_id,
            "rendition": self.rendition,
            "fallback_source_path": fallback_path,
            "fallback_destination_path": fallback_destination,
            "source_blob_sha": sha,
            "destination_blob_sha": sha,
            "browser_coverage": "webp_capable_browsers_only",
            "disposition": "same_identity_webp_only_fallback",
        }
        index = {
            missing_url: {
                "url": missing_url,
                "source_repo_path": missing_path,
                "source_path_status": "missing",
                "source_git_blob_sha": None,
                "occurrences": 14,
            }
        }
        with self.assertRaises(MediaUnsupportedForBrowser):
            resolve_media_url(
                missing_url,
                root=self.root,
                index_by_url=index,
                plan_by_source_path={},
                fallback_by_missing_path={missing_path: fallback},
                supports_webp=False,
            )
        resolved = resolve_media_url(
            missing_url,
            root=self.root,
            index_by_url=index,
            plan_by_source_path={},
            fallback_by_missing_path={missing_path: fallback},
            supports_webp=True,
        )
        self.assertEqual(resolved.mime_type, "image/webp")
        self.assertEqual(resolved.browser_coverage, "webp_capable_browsers_only")

    def test_rejects_cross_identity_fallback(self):
        missing_path = f"docs/i/{self.media_id}/{self.rendition}/{self.filename}.jwebp"
        missing_url = f"https://phdnews.github.io/m/i/{self.media_id}/{self.rendition}/{self.filename}.jwebp"
        other_path = f"docs/i/628dc425-b5ac-48cd-a4f2-c382d06bb153/{self.rendition}/{self.filename}.jpg"
        fallback = {
            "missing_source_path": missing_path,
            "media_id": self.media_id,
            "rendition": self.rendition,
            "fallback_source_path": other_path,
            "fallback_destination_path": f"migration/assets/legacy/phdnews-m/{other_path}",
            "source_blob_sha": self.sha,
            "destination_blob_sha": self.sha,
            "browser_coverage": "all_browsers",
            "disposition": "same_identity_jpeg_fallback",
        }
        index = {
            missing_url: {
                "url": missing_url,
                "source_repo_path": missing_path,
                "source_path_status": "missing",
                "source_git_blob_sha": None,
                "occurrences": 1,
            }
        }
        with self.assertRaises(MediaRenderError):
            resolve_media_url(
                missing_url,
                root=self.root,
                index_by_url=index,
                plan_by_source_path={},
                fallback_by_missing_path={missing_path: fallback},
            )

    def test_rejects_rendition_mismatch(self):
        missing_path = f"docs/i/{self.media_id}/{self.rendition}/{self.filename}.jwebp"
        missing_url = f"https://phdnews.github.io/m/i/{self.media_id}/{self.rendition}/{self.filename}.jwebp"
        other_path = f"docs/i/{self.media_id}/640x640/{self.filename}.jpg"
        fallback = {
            "missing_source_path": missing_path,
            "media_id": self.media_id,
            "rendition": self.rendition,
            "fallback_source_path": other_path,
            "fallback_destination_path": f"migration/assets/legacy/phdnews-m/{other_path}",
            "source_blob_sha": self.sha,
            "destination_blob_sha": self.sha,
            "browser_coverage": "all_browsers",
            "disposition": "same_identity_jpeg_fallback",
        }
        index = {
            missing_url: {
                "url": missing_url,
                "source_repo_path": missing_path,
                "source_path_status": "missing",
                "source_git_blob_sha": None,
                "occurrences": 1,
            }
        }
        with self.assertRaises(MediaRenderError):
            resolve_media_url(
                missing_url,
                root=self.root,
                index_by_url=index,
                plan_by_source_path={},
                fallback_by_missing_path={missing_path: fallback},
            )


if __name__ == "__main__":
    unittest.main()
