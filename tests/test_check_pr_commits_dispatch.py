from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_pr_commits


class CheckPRCommitsDispatchTests(unittest.TestCase):
    def setUp(self):
        self.pr = {
            "number": 123,
            "title": "fix(preview): validate generated pull request commits",
            "state": "open",
            "head": {"sha": "a" * 40, "repo": {"full_name": "owner/repo"}},
            "base": {"sha": "b" * 40, "ref": "main"},
        }

    def test_workflow_dispatch_loads_live_pr_and_checks_exact_head_and_base(self):
        with patch.object(check_pr_commits, "api_get", return_value=self.pr) as api:
            context = check_pr_commits.load_pull_request_context(
                {},
                "owner/repo",
                "token",
                pr_number_env="123",
                expected_head_sha="a" * 40,
                expected_base_sha="b" * 40,
            )
        self.assertEqual(context["number"], 123)
        self.assertEqual(context["head_sha"], "a" * 40)
        self.assertEqual(context["base_sha"], "b" * 40)
        api.assert_called_once_with("https://api.github.com/repos/owner/repo/pulls/123", "token")

    def test_workflow_dispatch_fails_closed_for_stale_head(self):
        with patch.object(check_pr_commits, "api_get", return_value=self.pr):
            with self.assertRaisesRegex(ValueError, "head SHA changed"):
                check_pr_commits.load_pull_request_context(
                    {},
                    "owner/repo",
                    "token",
                    pr_number_env="123",
                    expected_head_sha="c" * 40,
                    expected_base_sha="b" * 40,
                )

    def test_workflow_dispatch_fails_closed_for_stale_base(self):
        with patch.object(check_pr_commits, "api_get", return_value=self.pr):
            with self.assertRaisesRegex(ValueError, "base SHA changed"):
                check_pr_commits.load_pull_request_context(
                    {},
                    "owner/repo",
                    "token",
                    pr_number_env="123",
                    expected_head_sha="a" * 40,
                    expected_base_sha="c" * 40,
                )


if __name__ == "__main__":
    unittest.main()
