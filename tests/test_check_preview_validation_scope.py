import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import check_preview_validation_scope as scope


BASE = "b" * 40
HEAD = "c" * 40


class PreviewValidationScopeTests(unittest.TestCase):
    def test_every_exact_workflow_path_is_relevant(self):
        for path in scope.EXACT_PATHS:
            with self.subTest(path=path):
                self.assertTrue(scope.is_preview_relevant(path))

    def test_every_relevant_prefix_is_recognized(self):
        for prefix in scope.PREFIXES:
            with self.subTest(prefix=prefix):
                self.assertTrue(scope.is_preview_relevant(prefix + "example.json"))

    def test_preview_test_glob_is_recognized(self):
        self.assertTrue(scope.is_preview_relevant("tests/test_phdnews_preview_lifecycle.py"))

    def test_documentation_and_readme_changes_are_not_preview_relevant(self):
        for path in (
            "docs/phdnews/database-work-plan.md",
            "docs/repository-governance.md",
            "README.md",
            "LICENSE",
        ):
            with self.subTest(path=path):
                self.assertFalse(scope.is_preview_relevant(path))

    def test_classification_is_sorted_deduplicated_and_relevant_if_any_path_matches(self):
        paths = [
            "docs/phdnews/database-work-plan.md",
            "content/articles/example.md",
            "content/articles/example.md",
        ]
        run_preview, relevant = scope.classify_paths(paths)
        self.assertTrue(run_preview)
        self.assertEqual(relevant, ("content/articles/example.md",))
        empty_run_preview, empty_relevant = scope.classify_paths(())
        self.assertFalse(empty_run_preview)
        self.assertEqual(empty_relevant, ())

    def test_empty_or_unsafe_paths_fail_closed(self):
        for path in ("", "../outside.txt", "/absolute.txt", "content\\file.md", "content/file\nname.md"):
            with self.subTest(path=path):
                with self.assertRaises(scope.ScopeError):
                    scope.is_preview_relevant(path)

    def test_changed_paths_uses_exact_three_dot_diff_and_nul_delimiters(self):
        result = SimpleNamespace(
            returncode=0,
            stdout="content/articles/a.md\0docs/notes.md\0",
            stderr="",
        )
        with patch.object(scope.subprocess, "run", return_value=result) as run:
            paths = scope.changed_paths(BASE, HEAD, repo_root=".")
        self.assertEqual(paths, ("content/articles/a.md", "docs/notes.md"))
        self.assertEqual(
            run.call_args.args[0],
            ["git", "diff", "--name-only", "--no-renames", "-z", f"{BASE}...{HEAD}"],
        )
        self.assertEqual(run.call_args.kwargs["cwd"], ".")

    def test_changed_paths_rejects_missing_or_malformed_shas(self):
        for base, head in (("", HEAD), (BASE, "not-a-sha"), ("A" * 40, HEAD)):
            with self.subTest(base=base, head=head):
                with self.assertRaises(scope.ScopeError):
                    scope.changed_paths(base, head)

    def test_changed_paths_fails_closed_when_git_diff_fails(self):
        result = SimpleNamespace(returncode=128, stdout="", stderr="bad revision")
        with patch.object(scope.subprocess, "run", return_value=result):
            with self.assertRaisesRegex(scope.ScopeError, "git diff failed"):
                scope.changed_paths(BASE, HEAD)

    def test_github_output_contains_boolean_and_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "github-output"
            scope.write_outputs(
                output,
                run_preview=False,
                changed_path_count=3,
                relevant_path_count=0,
            )
            self.assertEqual(
                output.read_text(encoding="utf-8"),
                "run_preview=false\nchanged_path_count=3\nrelevant_path_count=0\n",
            )

    def test_pull_request_workflow_always_creates_preview_job(self):
        root = Path(__file__).parents[1]
        workflow = (root / ".github/workflows/database-preview-validation.yml").read_text(encoding="utf-8")
        pull_request = workflow.split("  pull_request:\n", 1)[1].split("  push:\n", 1)[0]
        self.assertNotIn("\n    paths:", pull_request)
        self.assertIn("  push:\n    branches: [main]\n    paths:", workflow)
        self.assertIn("needs: scope", workflow)
        self.assertIn("name: preview", workflow)
        self.assertIn("needs.scope.outputs.run_preview == 'true'", workflow)
        self.assertIn("needs.scope.result != 'success'", workflow)
        self.assertIn("scripts/check_preview_validation_scope.py", workflow)
        self.assertIn("tests/test_check_preview_validation_scope.py", workflow)

    def test_policy_workflow_parses_preview_validation_yaml(self):
        root = Path(__file__).parents[1]
        policy = (root / ".github/workflows/policy.yml").read_text(encoding="utf-8")
        self.assertIn(".github/workflows/database-preview-validation.yml", policy)


if __name__ == "__main__":
    unittest.main()
