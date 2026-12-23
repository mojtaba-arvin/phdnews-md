from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINNED_ACTION = re.compile(r"^uses:\s+[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+@[0-9a-f]{40}\s*$", re.MULTILINE)


class WorkflowSecurityTests(unittest.TestCase):
    def test_every_shipped_workflow_declares_top_level_permissions(self):
        for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
            content = path.read_text(encoding="utf-8")
            with self.subTest(workflow=path.name):
                self.assertRegex(content, r"(?m)^permissions:\s*$")

    def test_all_third_party_action_references_are_immutable_full_shas(self):
        for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
            content = path.read_text(encoding="utf-8")
            action_lines = [line for line in content.splitlines() if re.match(r"\s*-?\s*uses:", line)]
            with self.subTest(workflow=path.name):
                for line in action_lines:
                    self.assertRegex(line.strip(), r"^-?\s*uses:\s+[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+@[0-9a-f]{40}\s*$")

    def test_policy_workflow_uses_read_only_token_and_pinned_actions(self):
        content = (ROOT / ".github/workflows/policy.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", content)
        self.assertIn("contents: read", content)
        self.assertNotIn("contents: write", content)
        self.assertNotIn("issues: write", content)
        self.assertNotIn("pull-requests: write", content)
        self.assertNotIn("actions/checkout@v4", content)
        self.assertNotIn("actions/setup-python@v5", content)

    def test_task_workflow_never_receives_write_permissions(self):
        content = (ROOT / ".github/workflows/agent-task.yml").read_text(encoding="utf-8")
        self.assertNotIn("contents: write", content)
        self.assertNotIn("pull-requests: write", content)
        self.assertNotIn("issues: write", content)
        self.assertNotIn("id-token: write", content)

    def test_task_workflow_excludes_gateway_inbox_requests(self):
        content = (ROOT / ".github/workflows/agent-task.yml").read_text(encoding="utf-8")
        guard = "!startsWith(github.event.issue.body || '', 'gateway-request:v1')"
        self.assertEqual(content.count(guard), 2)

    def test_task_workflow_does_not_receive_repository_secrets(self):
        content = (ROOT / ".github/workflows/agent-task.yml").read_text(encoding="utf-8")
        self.assertNotIn("secrets.", content)
        self.assertNotIn("pull_request_target", content)

    def test_only_explicitly_scoped_jobs_have_repository_write_permissions(self):
        initialization = (ROOT / ".github/workflows/initialize-template.yml").read_text(encoding="utf-8")
        self.assertEqual(initialization.count("contents: write"), 1)
        self.assertEqual(initialization.count("issues: write"), 1)
        self.assertEqual(initialization.count("pull-requests: write"), 1)
        self.assertIn("persist-credentials: false", initialization)

        database = (ROOT / ".github/workflows/canonical-database.yml").read_text(encoding="utf-8")
        self.assertIn("permissions:\n  contents: read", database)
        self.assertEqual(database.count("contents: write"), 1)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", database)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", database)
        self.assertNotIn("github.event.pull_request.head.ref ==", database)
        self.assertIn("workflow_dispatch:", database)
        self.assertIn("github.event_name == 'pull_request'", database)
        self.assertIn("github.event_name == 'workflow_dispatch'", database)
        self.assertIn("github.ref != 'refs/heads/main'", database)
        self.assertIn('git push origin "HEAD:${BRANCH_NAME}"', database)
        self.assertNotIn("pull_request_target", database)

    def test_content_write_workflow_is_owner_gated_and_explicitly_scoped(self):
        content_write = (ROOT / ".github/workflows/content-write-v1.yml").read_text(encoding="utf-8")
        self.assertIn("permissions:\n  contents: read\n  issues: read", content_write)
        self.assertEqual(content_write.count("contents: write"), 1)
        self.assertEqual(content_write.count("issues: write"), 1)
        self.assertEqual(content_write.count("pull-requests: write"), 1)
        self.assertEqual(content_write.count("actions: write"), 1)
        self.assertIn("github.event.issue.state == 'open'", content_write)
        self.assertIn("github.event.comment.user.id == github.event.repository.owner.id", content_write)
        self.assertIn("startsWith(github.event.comment.body, 'content-write:v1')", content_write)
        self.assertNotIn("pull_request_target", content_write)
        self.assertNotIn("secrets.", content_write)

    def test_canonical_workflow_dispatches_checks_after_generated_pr_commit(self):
        workflow = (ROOT / ".github/workflows/canonical-database.yml").read_text(encoding="utf-8")
        self.assertIn("dispatch-generated-pr-checks:", workflow)
        self.assertIn("actions: write", workflow)
        self.assertIn("needs.build.outputs.head_sha", workflow)
        self.assertIn("needs.build.outputs.head_sha != github.event.pull_request.head.sha", workflow)
        self.assertIn("gh workflow run canonical-database.yml", workflow)
        self.assertIn("gh workflow run policy.yml", workflow)
        self.assertIn("gh workflow run database-preview-validation.yml", workflow)
        self.assertIn('--field "base_sha=$BASE_SHA"', workflow)

    def test_policy_workflow_dispatch_revalidates_generated_pr_commits(self):
        policy = (ROOT / ".github/workflows/policy.yml").read_text(encoding="utf-8")
        self.assertIn("pull_request_number:", policy)
        self.assertIn("expected_head_sha:", policy)
        self.assertIn("base_sha:", policy)
        self.assertIn("github.event_name == 'workflow_dispatch' && inputs.pull_request_number != ''", policy)
        self.assertIn("GITHUB_PR_NUMBER: ${{ inputs.pull_request_number || github.event.pull_request.number }}", policy)
        self.assertIn("EXPECTED_HEAD_SHA: ${{ inputs.expected_head_sha || github.event.pull_request.head.sha }}", policy)
        self.assertIn('elif [ "$EVENT_NAME" = workflow_dispatch ] && [ -n "$PR_NUMBER" ]; then', policy)
        self.assertIn('test "$COMMITS_RESULT" = success', policy)

        canonical = (ROOT / ".github/workflows/canonical-database.yml").read_text(encoding="utf-8")
        self.assertIn('--field "pull_request_number=$PR_NUMBER"', canonical)
        self.assertIn('--field "expected_head_sha=$EXPECTED_HEAD_SHA"', canonical)
        self.assertIn('--field "base_sha=$BASE_SHA"', canonical)

    def test_pages_workflow_aggregates_paginated_pr_inventory_with_jq(self):
        workflow = (ROOT / ".github/workflows/database-preview-pages.yml").read_text(encoding="utf-8")
        steps = re.findall(
            r"(?ms)^      - name: List current eligible same-repository PRs\n.*?(?=^      - name:|\Z)",
            workflow,
        )
        self.assertEqual(len(steps), 2)
        for step in steps:
            with self.subTest(step=step.splitlines()[0]):
                self.assertIn('gh api --paginate "repos/$GITHUB_REPOSITORY/pulls?state=open&per_page=100"', step)
                expected_filter = "--jq " + "'" + '.[] | select(.base.ref == "main" and .head.repo.full_name == env.GITHUB_REPOSITORY) | .number' + "'"
                self.assertIn(expected_filter, step)
                self.assertIn("| sort -n | paste -sd, -", step)
                self.assertNotIn("--slurp", step)


if __name__ == "__main__":
    unittest.main()
