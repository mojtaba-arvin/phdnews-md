import unittest
from unittest.mock import patch

from scripts import phdnews_preview_rebuild_all_prs as rebuild


class RebuildAllPullRequestTests(unittest.TestCase):
    def test_inventory_includes_only_open_same_repository_main_prs(self):
        items = [
            {
                "number": 12,
                "head": {"sha": "a" * 40, "repo": {"full_name": "mojtaba-arvin/phdnews-md"}},
                "base": {"sha": "b" * 40, "ref": "main"},
            },
            {
                "number": 13,
                "head": {"sha": "c" * 40, "repo": {"full_name": "contributor/phdnews-md"}},
                "base": {"sha": "b" * 40, "ref": "main"},
            },
            {
                "number": 14,
                "head": {"sha": "d" * 40, "repo": {"full_name": "mojtaba-arvin/phdnews-md"}},
                "base": {"sha": "b" * 40, "ref": "release"},
            },
        ]
        with patch.object(rebuild, "api_json", side_effect=[items, []]):
            result = rebuild.open_same_repository_prs("mojtaba-arvin/phdnews-md", "token")
        self.assertEqual(result, [{"number": 12, "head_sha": "a" * 40, "base_sha": "b" * 40}])

    def test_inventory_rejects_missing_exact_sha(self):
        items = [{
            "number": 12,
            "head": {"sha": "short", "repo": {"full_name": "mojtaba-arvin/phdnews-md"}},
            "base": {"sha": "b" * 40, "ref": "main"},
        }]
        with patch.object(rebuild, "api_json", side_effect=[items]):
            with self.assertRaises(rebuild.RebuildError):
                rebuild.open_same_repository_prs("mojtaba-arvin/phdnews-md", "token")



    def test_empty_recovery_report_returns_no_optional_metrics(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            recovery = Path(temp) / "recovery.json"
            recovery.write_text("", encoding="utf-8")
            self.assertEqual(rebuild.preview_report_metrics(Path(temp) / "missing.json", recovery, 12), {})

    def test_recovery_report_without_matching_pr_returns_no_optional_metrics(self):
        import json
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            recovery = Path(temp) / "recovery.json"
            recovery.write_text(json.dumps({"rebuilt_prs": [{"number": 13, "render_metrics": {"build_mode": "full"}}]}), encoding="utf-8")
            self.assertEqual(rebuild.preview_report_metrics(Path(temp) / "missing.json", recovery, 12), {})

    def test_nonempty_malformed_recovery_report_fails_closed(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            recovery = Path(temp) / "recovery.json"
            recovery.write_text("{not-json", encoding="utf-8")
            with self.assertRaises(ValueError):
                rebuild.preview_report_metrics(Path(temp) / "missing.json", recovery, 12)

    def test_valid_recovery_report_returns_matching_pr_metrics(self):
        import json
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            recovery = Path(temp) / "recovery.json"
            expected = {"build_mode": "full", "rendered_pages": 1069}
            recovery.write_text(json.dumps({"rebuilt_prs": [{"number": 12, "render_metrics": expected}]}), encoding="utf-8")
            self.assertEqual(rebuild.preview_report_metrics(Path(temp) / "missing.json", recovery, 12), expected)

    def test_empty_render_report_falls_back_to_recovery_metrics(self):
        import json
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            render = Path(temp) / "render.json"
            recovery = Path(temp) / "recovery.json"
            render.write_text("", encoding="utf-8")
            expected = {"build_mode": "full"}
            recovery.write_text(json.dumps({"rebuilt_prs": [{"number": 12, "render_metrics": expected}]}), encoding="utf-8")
            self.assertEqual(rebuild.preview_report_metrics(render, recovery, 12), expected)


class RebuildAllIntegrationTests(unittest.TestCase):
    def git(self, cwd, *args):
        import subprocess
        return subprocess.run(
            ["git", "-C", str(cwd), *args],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def test_reconstructs_all_open_pr_previews_without_losing_stable_root(self):
        import subprocess
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "repo"
            remote = root / "remote.git"
            site = root / "site"
            temp_root = root / "pr-rebuild"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main", str(repo)], check=True, capture_output=True)
            self.git(repo, "config", "user.name", "Preview Test")
            self.git(repo, "config", "user.email", "preview-test@example.invalid")

            def write(relative, content):
                path = repo / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")

            write("content/menus/menu.json", '{"menu":"base"}')
            write("database/records/base.md", "base record")
            write("scripts/phdnews_preview.py", 'VERSION = "0.3.0"\n')
            write("scripts/audit_phdnews_preview.py", "raise SystemExit(0)\n")
            write(
                "Makefile",
                "preview-build:\n"
                "\t@mkdir -p \"$(PREVIEW_OUTPUT_DIR)\"\n"
                "\t@printf '<!doctype html><html><head></head><body><main>' > \"$(PREVIEW_OUTPUT_DIR)/index.html\"\n"
                "\t@cat content/menus/menu.json >> \"$(PREVIEW_OUTPUT_DIR)/index.html\"\n"
                "\t@printf '</main></body></html>' >> \"$(PREVIEW_OUTPUT_DIR)/index.html\"\n",
            )
            self.git(repo, "add", "-A")
            self.git(repo, "commit", "-m", "base")
            base_sha = self.git(repo, "rev-parse", "HEAD")

            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            self.git(repo, "remote", "add", "origin", str(remote))
            self.git(repo, "push", "origin", "main")

            prs = []
            for number in (12, 13):
                branch_name = f"pr-{number}"
                self.git(repo, "checkout", "-b", branch_name, base_sha)
                write("content/menus/menu.json", f'{{"menu":"pr-{number}"}}')
                write(f"database/records/pr-{number}.md", f"PR {number} record")
                self.git(repo, "add", "-A")
                self.git(repo, "commit", "-m", f"PR {number}")
                head_sha = self.git(repo, "rev-parse", "HEAD")
                self.git(repo, "push", "origin", f"HEAD:refs/pull/{number}/head")
                prs.append({"number": number, "head_sha": head_sha, "base_sha": base_sha})

            self.git(repo, "checkout", "main")
            self.git(repo, "reset", "--hard", base_sha)

            site.mkdir()
            (site / "index.html").write_text("<html>stable root</html>", encoding="utf-8")
            (site / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
            (site / ".nojekyll").write_text("", encoding="utf-8")

            with patch.object(rebuild, "open_same_repository_prs", return_value=prs):
                result = rebuild.rebuild_all(
                    "mojtaba-arvin/phdnews-md", "token", repo, base_sha, site, temp_root
                )

            self.assertEqual(result["active_pr_numbers"], [12, 13])
            self.assertEqual([item["number"] for item in result["rebuilt_prs"]], [12, 13])
            self.assertEqual((site / "index.html").read_text(), "<html>stable root</html>")
            for number in (12, 13):
                preview = (site / "previews" / f"pr-{number}" / "index.html").read_text()
                self.assertIn(f'"menu":"pr-{number}"', preview)
                self.assertIn(f"PR #{number}", preview)
            self.assertTrue((site / "robots.txt").is_file())
            self.assertTrue((site / ".nojekyll").is_file())


if __name__ == "__main__":
    unittest.main()
