import unittest

from scripts import phdnews_preview_lifecycle as lifecycle


HEAD = "a" * 40
NEW_HEAD = "c" * 40
BASE = "b" * 40
REPOSITORY = "mojtaba-arvin/phdnews-md"


def pr(*, state="open", head=HEAD, base=BASE, base_ref="main", head_repo=REPOSITORY):
    return {
        "state": state,
        "head": {"sha": head, "repo": {"full_name": head_repo}},
        "base": {"sha": base, "ref": base_ref},
    }


class PRLifecycleGuardTests(unittest.TestCase):
    def test_accepts_exact_current_synchronize_event(self):
        lifecycle.validate_pr_state(
            action="synchronize", pr=pr(), repository=REPOSITORY,
            expected_head_sha=HEAD, expected_base_sha=BASE,
        )

    def test_rejects_out_of_order_old_head_after_new_synchronize(self):
        with self.assertRaisesRegex(lifecycle.LifecycleError, "head/state changed"):
            lifecycle.validate_pr_state(
                action="synchronize", pr=pr(head=NEW_HEAD), repository=REPOSITORY,
                expected_head_sha=HEAD, expected_base_sha=BASE,
            )

    def test_rejects_synchronize_event_that_races_with_close(self):
        with self.assertRaisesRegex(lifecycle.LifecycleError, "head/state changed"):
            lifecycle.validate_pr_state(
                action="synchronize", pr=pr(state="closed"), repository=REPOSITORY,
                expected_head_sha=HEAD, expected_base_sha=BASE,
            )

    def test_rejects_close_event_that_races_with_reopen(self):
        with self.assertRaisesRegex(lifecycle.LifecycleError, "reopened"):
            lifecycle.validate_pr_state(
                action="closed", pr=pr(state="open"), repository=REPOSITORY,
                expected_head_sha=HEAD, expected_base_sha=BASE,
            )

    def test_accepts_close_only_when_pr_is_still_closed(self):
        lifecycle.validate_pr_state(
            action="closed", pr=pr(state="closed"), repository=REPOSITORY,
            expected_head_sha=HEAD, expected_base_sha=BASE,
        )

    def test_accepts_open_pr_with_historical_base_sha(self):
        lifecycle.validate_pr_state(
            action="synchronize", pr=pr(base=NEW_HEAD), repository=REPOSITORY,
            expected_head_sha=HEAD, expected_base_sha=BASE,
        )

    def test_accepts_closed_pr_with_historical_base_sha(self):
        lifecycle.validate_pr_state(
            action="closed", pr=pr(state="closed", base=NEW_HEAD), repository=REPOSITORY,
            expected_head_sha=HEAD, expected_base_sha=BASE,
        )

    def test_rejects_base_ref_change_during_build(self):
        with self.assertRaisesRegex(lifecycle.LifecycleError, "base ref changed"):
            lifecycle.validate_pr_state(
                action="synchronize", pr=pr(base_ref="release"), repository=REPOSITORY,
                expected_head_sha=HEAD, expected_base_sha=BASE,
            )

    def test_rejects_malformed_pr_base_sha(self):
        with self.assertRaisesRegex(lifecycle.LifecycleError, "base SHA is missing or malformed"):
            lifecycle.validate_pr_state(
                action="synchronize", pr=pr(base="not-a-sha"), repository=REPOSITORY,
                expected_head_sha=HEAD, expected_base_sha=BASE,
            )

    def test_rejects_close_event_after_head_changed(self):
        with self.assertRaisesRegex(lifecycle.LifecycleError, "head changed"):
            lifecycle.validate_pr_state(
                action="closed", pr=pr(state="closed", head=NEW_HEAD), repository=REPOSITORY,
                expected_head_sha=HEAD, expected_base_sha=BASE,
            )

    def test_pages_workflow_serializes_every_composite_mutation(self):
        from pathlib import Path
        workflow = (Path(__file__).parents[1] / ".github/workflows/database-preview-pages.yml").read_text()
        self.assertIn("group: phdnews-mdp-pages-composite", workflow)
        self.assertIn("cancel-in-progress: false", workflow)
        self.assertIn("workflow_run:", workflow)
        self.assertIn("Resolve validated PR event from trusted GitHub state", workflow)
        self.assertIn("workflow_run.head_sha", workflow)
        self.assertIn("workflow_run.conclusion == 'success'", workflow)
        self.assertIn("EXPECTED_BASE_SHA: ${{ github.sha }}", workflow)
        self.assertIn("base_sha={os.environ['EXPECTED_BASE_SHA']}", workflow)
        resolver_line = next(
            line for line in workflow.splitlines()
            if "--jq '.[] | select(.base.ref == \"main\" and .head.ref == env.EXPECTED_HEAD_BRANCH" in line
        )
        self.assertEqual(len(resolver_line) - len(resolver_line.rstrip(chr(92))), 1)
        resolver_api_line = next(
            line for line in workflow.splitlines()
            if 'gh api --paginate "repos/$GITHUB_REPOSITORY/pulls?state=all&per_page=100"' in line
        )
        self.assertEqual(len(resolver_api_line) - len(resolver_api_line.rstrip(chr(92))), 1)
        self.assertIn("| @json", resolver_line)
        self.assertIn("value = json.loads(line)", workflow)
        self.assertIn("candidates.append(json.loads(value) if isinstance(value, str) else value)", workflow)
        validation = (Path(__file__).parents[1] / ".github/workflows/database-preview-validation.yml").read_text()
        self.assertIn("types: [opened, synchronize, reopened, ready_for_review, closed]", validation)
        self.assertIn("types: [completed]", workflow)

    def test_main_pr_inventory_uses_supported_paginated_gh_api_output(self):
        from pathlib import Path
        workflow = (Path(__file__).parents[1] / ".github/workflows/database-preview-pages.yml").read_text()
        self.assertIn('gh api --paginate "repos/$GITHUB_REPOSITORY/pulls?state=open&per_page=100"', workflow)
        self.assertIn("--jq '.[] | select(.base.ref == \"main\" and .head.repo.full_name == env.GITHUB_REPOSITORY) | .number'", workflow)
        self.assertIn("| sort -n | paste -sd, -)", workflow)
        self.assertNotIn("--slurp", workflow)

    def test_missing_or_corrupt_composite_state_rebuilds_from_github(self):
        from pathlib import Path
        workflow = (Path(__file__).parents[1] / ".github/workflows/database-preview-pages.yml").read_text()
        self.assertIn("steps.validate_previous.outputs.found != 'true'", workflow)
        self.assertIn("scripts/phdnews_preview_rebuild_all_prs.py", workflow)
        self.assertIn("rm -rf \"$SITE_DIR\"", workflow)
        self.assertIn('echo "found=false" >> "$GITHUB_OUTPUT"', workflow)

    def test_failed_build_does_not_replace_the_current_pages_artifact(self):
        from pathlib import Path
        workflow = (Path(__file__).parents[1] / ".github/workflows/database-preview-pages.yml").read_text()
        self.assertIn("  deploy:\n    if: github.ref == 'refs/heads/main' && github.event_name != 'workflow_run'\n    needs: build", workflow)
        self.assertIn("Deploy validated Pages artifact", workflow)
        self.assertIn("Deploy complete stable-plus-PR artifact", workflow)

    def test_both_pr_jobs_are_restricted_to_same_repository_main_prs(self):
        from pathlib import Path
        workflow = (Path(__file__).parents[1] / ".github/workflows/database-preview-pages.yml").read_text()
        self.assertIn("head.repo.full_name == env.GITHUB_REPOSITORY", workflow)
        self.assertIn("needs.resolve_pr.outputs.eligible", workflow)
        self.assertIn("pull-requests: write", workflow)
        self.assertIn("needs.resolve_pr.outputs.head_sha", workflow)
        self.assertNotIn("pull_request_target:", workflow)
        self.assertIn("validate_pr_state(", workflow)

    def test_rejects_fork_even_when_head_sha_matches(self):
        with self.assertRaisesRegex(lifecycle.LifecycleError, "fork previews"):
            lifecycle.validate_pr_state(
                action="opened", pr=pr(head_repo="contributor/phdnews-md"),
                repository=REPOSITORY, expected_head_sha=HEAD, expected_base_sha=BASE,
            )


if __name__ == "__main__":
    unittest.main()
