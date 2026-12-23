from __future__ import annotations

import io
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

from scripts import phdnews_preview_pr_snapshot as snapshot


class PullRequestSnapshotTests(unittest.TestCase):
    def setUp(self):
        if not shutil.which("git"):
            self.skipTest("git is required for worktree snapshot tests")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Snapshot Test")
        self.git("config", "user.email", "snapshot@example.invalid")
        self.write("database/records/old.md", "old content")
        self.write("content/menus/menu.json", '{"menu":"old"}')
        self.write("content/icons/home.svg", '<svg></svg>')
        self.write("scripts/trusted_renderer.py", "TRUSTED = True\n")
        self.git("add", "-A")
        self.git("commit", "-m", "base")
        self.base_sha = self.git("rev-parse", "HEAD")

    def tearDown(self):
        subprocess.run(["git", "-C", str(self.repo), "worktree", "prune"], check=False)
        self.temp.cleanup()

    def git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.repo), *args],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def write(self, relative, value):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        return path

    def make_pr_commit(self):
        self.write("database/records/old.md", "updated by PR")
        self.write("database/records/new.md", "new record")
        self.write("content/menus/menu.json", '{"menu":"new"}')
        self.write("content/icons/home.svg", '<svg viewBox="0 0 1 1"></svg>')
        self.write("scripts/trusted_renderer.py", "raise RuntimeError('PR code must never run')\n")
        self.write(".github/workflows/untrusted.yml", "run: echo untrusted")
        (self.repo / "database/records/old.md").unlink()
        self.git("add", "-A")
        self.git("commit", "-m", "PR data and hostile code changes")
        return self.git("rev-parse", "HEAD")

    def test_snapshot_uses_pr_data_but_keeps_all_executable_code_from_base(self):
        head_sha = self.make_pr_commit()
        self.git("reset", "--hard", self.base_sha)
        self.write("database/records/main-new.md", "main changed after PR branched")
        self.git("add", "-A")
        self.git("commit", "-m", "advance main independently")
        current_base_sha = self.git("rev-parse", "HEAD")
        workspace = self.root / "snapshot"
        result = snapshot.prepare_snapshot(self.repo, head_sha, current_base_sha, "42", workspace)

        self.assertEqual(result["pr_head_sha"], head_sha)
        self.assertEqual(result["base_sha"], current_base_sha)
        self.assertTrue((workspace / "database/records/main-new.md").is_file())
        self.assertEqual(snapshot.git(workspace, "rev-parse", "HEAD"), result["render_tree_sha"])
        self.assertNotEqual(result["render_tree_sha"], head_sha)
        self.assertEqual((workspace / "scripts/trusted_renderer.py").read_text(), "TRUSTED = True\n")
        self.assertFalse((workspace / ".github/workflows/untrusted.yml").exists())
        self.assertFalse((workspace / "database/records/old.md").exists())
        self.assertEqual((workspace / "database/records/new.md").read_text(), "new record")
        self.assertEqual((workspace / "content/menus/menu.json").read_text(), '{"menu":"new"}')
        self.assertIn('viewBox="0 0 1 1"', (workspace / "content/icons/home.svg").read_text())
        changed = snapshot.git(workspace, "diff", "--name-only", f"{current_base_sha}...HEAD").splitlines()
        self.assertEqual(changed, [
            "content/icons/home.svg",
            "content/menus/menu.json",
            "database/records/new.md",
            "database/records/old.md",
        ])

        subprocess.run(
            ["git", "-C", str(self.repo), "worktree", "remove", "--force", str(workspace)],
            check=True,
        )
        second_workspace = self.root / "snapshot-repeat"
        repeated = snapshot.prepare_snapshot(self.repo, head_sha, current_base_sha, "42", second_workspace)
        self.assertEqual(repeated["render_tree_sha"], result["render_tree_sha"])
        subprocess.run(
            ["git", "-C", str(self.repo), "worktree", "remove", "--force", str(second_workspace)],
            check=True,
        )

    def test_rejects_merge_conflicts_in_canonical_data(self):
        self.write("database/records/old.md", "PR version")
        self.git("add", "-A")
        self.git("commit", "-m", "PR edits canonical record")
        head_sha = self.git("rev-parse", "HEAD")
        self.git("reset", "--hard", self.base_sha)
        self.write("database/records/old.md", "main version")
        self.git("add", "-A")
        self.git("commit", "-m", "main edits same canonical record")
        base_sha = self.git("rev-parse", "HEAD")
        workspace = self.root / "conflicted-snapshot"
        with self.assertRaises(snapshot.SnapshotError):
            snapshot.prepare_snapshot(self.repo, head_sha, base_sha, "44", workspace)
        self.assertFalse(workspace.exists())

    def test_rejects_symlink_in_pr_data_and_removes_failed_worktree(self):
        target = self.root / "outside.txt"
        target.write_text("outside")
        link = self.repo / "database/records/escape.md"
        link.symlink_to(target)
        self.git("add", "-A")
        self.git("commit", "-m", "PR adds data symlink")
        head_sha = self.git("rev-parse", "HEAD")
        self.git("reset", "--hard", self.base_sha)
        workspace = self.root / "bad-snapshot"
        with self.assertRaises(snapshot.SnapshotError):
            snapshot.prepare_snapshot(self.repo, head_sha, self.base_sha, "43", workspace)
        self.assertFalse(workspace.exists())

    def test_archive_extraction_rejects_path_traversal(self):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w") as archive:
            member = tarfile.TarInfo("../escape.txt")
            member.size = 1
            archive.addfile(member, io.BytesIO(b"x"))
        with self.assertRaises(snapshot.SnapshotError):
            snapshot._extract_archive(stream.getvalue(), self.root / "extract")

    def test_archive_extraction_rejects_symlinks(self):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w") as archive:
            member = tarfile.TarInfo("database/records/link.md")
            member.type = tarfile.SYMTYPE
            member.linkname = "../../outside"
            archive.addfile(member)
        with self.assertRaises(snapshot.SnapshotError):
            snapshot._extract_archive(stream.getvalue(), self.root / "extract")


if __name__ == "__main__":
    unittest.main()
