from __future__ import annotations

import io
import tarfile
import tempfile
import unittest
from unittest import mock
import zipfile
from pathlib import Path

from scripts import phdnews_preview_artifact as artifact


class PagesArtifactRecoveryTests(unittest.TestCase):
    def make_tar(self, entries):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w") as archive:
            for name, kind, value in entries:
                member = tarfile.TarInfo(name)
                if kind == "dir":
                    member.type = tarfile.DIRTYPE
                    archive.addfile(member)
                elif kind == "symlink":
                    member.type = tarfile.SYMTYPE
                    member.linkname = value
                    archive.addfile(member)
                else:
                    payload = value if isinstance(value, bytes) else value.encode()
                    member.size = len(payload)
                    member.mode = 0o755 if kind == "executable" else 0o644
                    archive.addfile(member, io.BytesIO(payload))
        return stream.getvalue()

    def make_zip(self, tar_payload, name="artifact.tar"):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            bundle.writestr(name, tar_payload)
        return stream.getvalue()

    def test_unpacks_complete_pages_artifact_and_returns_digest(self):
        payload = self.make_tar([
            (".", "dir", ""),
            ("./index.html", "file", "<html>stable</html>"),
            ("robots.txt", "file", "User-agent: *\\nAllow: /\\n"),
            (".nojekyll", "file", ""),
            ("previews/pr-12/index.html", "file", "<html>pr</html>"),
        ])
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "site"
            digest = artifact.unpack_artifact_zip(self.make_zip(payload), destination)
            self.assertEqual(len(digest), 64)
            self.assertEqual((destination / "index.html").read_text(), "<html>stable</html>")
            self.assertTrue((destination / "previews/pr-12/index.html").is_file())

    def test_rejects_path_traversal(self):
        payload = self.make_tar([
            ("../escape.txt", "file", "unsafe"),
        ])
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(artifact.ArtifactError):
                artifact.unpack_artifact_zip(self.make_zip(payload), Path(temp) / "site")
            self.assertFalse((Path(temp) / "escape.txt").exists())

    def test_rejects_symlink_entries(self):
        payload = self.make_tar([
            ("index.html", "file", "<html></html>"),
            ("robots.txt", "file", "User-agent: *\\nAllow: /\\n"),
            (".nojekyll", "file", ""),
            ("previews/pr-12/link", "symlink", "../../outside"),
        ])
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(artifact.ArtifactError):
                artifact.unpack_artifact_zip(self.make_zip(payload), Path(temp) / "site")

    def test_normalizes_executable_bit_for_static_pages_files(self):
        payload = self.make_tar([
            ("index.html", "file", "<html></html>"),
            ("robots.txt", "file", "User-agent: *\\nAllow: /\\n"),
            (".nojekyll", "file", ""),
            ("previews/pr-12/run.sh", "executable", "#!/bin/sh"),
        ])
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "site"
            artifact.unpack_artifact_zip(self.make_zip(payload), destination)
            mode = (destination / "previews/pr-12/run.sh").stat().st_mode
            self.assertEqual(mode & 0o111, 0)

    def test_does_not_fall_back_to_stale_artifact_after_latest_deployment_expires(self):
        runs = {"workflow_runs": [
            {"id": 20, "run_number": 20, "conclusion": "success", "head_sha": "a" * 40},
            {"id": 19, "run_number": 19, "conclusion": "success", "head_sha": "b" * 40},
        ]}
        deployed_jobs = {"jobs": [
            {"steps": [{"name": "Deploy validated Pages artifact", "conclusion": "success"}]}
        ]}
        latest_artifacts = {"artifacts": [
            {"name": "github-pages", "expired": True, "id": 200, "archive_download_url": "https://example.invalid/old.zip"}
        ]}
        with mock.patch.object(
            artifact, "_request",
            side_effect=[
                __import__("json").dumps(runs),
                __import__("json").dumps(deployed_jobs),
                __import__("json").dumps(latest_artifacts),
            ],
        ):
            result = artifact.find_latest_artifact(
                "mojtaba-arvin/phdnews-md", "database-preview-pages.yml", "token"
            )
        self.assertIsNone(result)

    def test_recovers_latest_artifact_when_deploy_succeeded_but_later_step_failed(self):
        runs = {"workflow_runs": [
            {"id": 31, "run_number": 31, "conclusion": "failure", "head_sha": "c" * 40}
        ]}
        deployed_jobs = {"jobs": [
            {"steps": [{"name": "Deploy complete stable-plus-PR artifact", "conclusion": "success"}]}
        ]}
        artifacts = {"artifacts": [
            {"name": "github-pages", "expired": False, "id": 310, "archive_download_url": "https://example.invalid/current.zip"}
        ]}
        with mock.patch.object(
            artifact, "_request",
            side_effect=[
                __import__("json").dumps(runs),
                __import__("json").dumps(deployed_jobs),
                __import__("json").dumps(artifacts),
            ],
        ):
            result = artifact.find_latest_artifact(
                "mojtaba-arvin/phdnews-md", "database-preview-pages.yml", "token"
            )
        self.assertEqual(result["run_id"], 31)
        self.assertEqual(result["artifact_id"], 310)

    def test_corrupt_latest_artifact_becomes_rebuild_signal(self):
        import contextlib
        import io
        import sys

        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "site"
            output = io.StringIO()
            argv = [
                "phdnews_preview_artifact.py",
                "--repository", "mojtaba-arvin/phdnews-md",
                "--workflow", "database-preview-pages.yml",
                "--token", "token",
                "--destination", str(destination),
            ]
            with (
                mock.patch.object(artifact, "find_latest_artifact", return_value={
                    "archive_download_url": "https://example.invalid/corrupt.zip"
                }),
                mock.patch.object(artifact, "_request", return_value=b"not a zip"),
                mock.patch.object(sys, "argv", argv),
                contextlib.redirect_stdout(output),
            ):
                result = artifact.main()
            self.assertEqual(result, 0)
            self.assertFalse(destination.exists())
            self.assertIn('"found": false', output.getvalue())

    def test_requires_exact_artifact_tar_name(self):
        payload = self.make_tar([
            ("index.html", "file", "<html></html>"),
            ("robots.txt", "file", "User-agent: *\\nAllow: /\\n"),
            (".nojekyll", "file", ""),
        ])
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(artifact.ArtifactError):
                artifact.unpack_artifact_zip(self.make_zip(payload, name="unexpected.bin"), Path(temp) / "site")

    def test_rejects_incomplete_previous_pages_artifact(self):
        payload = self.make_tar([
            ("index.html", "file", "<html></html>"),
        ])
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(artifact.ArtifactError):
                artifact.unpack_artifact_zip(self.make_zip(payload), Path(temp) / "site")


if __name__ == "__main__":
    unittest.main()
