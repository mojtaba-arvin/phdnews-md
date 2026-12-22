from __future__ import annotations

import unittest
from unittest.mock import patch

from scripts import phdnews_issue_status as status


def issue(operation="Create", entity="Article"):
    return {
        "number": 330,
        "state": "open",
        "title": "content: research methods",
        "body": (
            "### Content operation\n\n" + operation + "\n\n"
            "### Content type\n\n" + entity + "\n\n"
            "### Human-readable title or name\n\nResearch methods\n"
        ),
    }


class ContentRequestIssueStatusTests(unittest.TestCase):
    def test_create_article_maps_to_operation_and_entity_labels(self):
        self.assertEqual(
            status.parse_content_request_issue(issue()),
            {"operation_label": "content:create", "entity_label": "entity:article"},
        )

    def test_logical_archive_maps_to_delete_label_without_physical_delete_option(self):
        self.assertEqual(
            status.parse_content_request_issue(issue("Archive (logical deletion — pending Issue #326)", "Media asset")),
            {"operation_label": "content:delete", "entity_label": "entity:media"},
        )
        self.assertNotIn("Physical delete", status.OPERATIONS)

    def test_non_content_issues_and_pull_requests_are_ignored(self):
        ordinary = issue()
        ordinary["title"] = "bug: report"
        self.assertIsNone(status.parse_content_request_issue(ordinary))
        pull_request = issue()
        pull_request["pull_request"] = {"url": "https://api.github.com"}
        self.assertIsNone(status.parse_content_request_issue(pull_request))

    def test_unknown_form_values_fail_closed(self):
        with self.assertRaises(status.IssueFormError):
            status.parse_content_request_issue(issue("Unknown", "Article"))

    def test_issue_edits_preserve_the_most_advanced_status(self):
        self.assertEqual(status.choose_existing_status({"status:received", "status:processing"}), "status:processing")
        self.assertEqual(status.choose_existing_status({"status:ready", "status:blocked"}), "status:blocked")
        self.assertEqual(status.choose_existing_status(set()), "status:received")

    def test_label_sync_adds_current_classification_and_removes_stale_managed_labels(self):
        current = {
            "labels": [
                {"name": "status:processing"},
                {"name": "content:update"},
                {"name": "entity:author"},
                {"name": "enhancement"},
            ]
        }
        with (
            patch.object(status, "gh_json", return_value=current),
            patch.object(status, "run_command") as run_command,
        ):
            result = status.sync_issue_labels(
                "owner/repo",
                330,
                {"operation_label": "content:create", "entity_label": "entity:article"},
            )
        self.assertEqual(result, ["content:create", "entity:article", "status:processing"])
        command = run_command.call_args.args[0]
        self.assertIn("--add-label", command)
        self.assertIn("content:create", command)
        self.assertIn("entity:article", command)
        self.assertIn("--remove-label", command)
        self.assertIn("content:update", command)
        self.assertIn("entity:author", command)
        self.assertNotIn("status:processing", command)
        self.assertNotIn("enhancement", command)

    def test_label_sync_is_idempotent(self):
        current = {
            "labels": [
                {"name": "status:received"},
                {"name": "content:create"},
                {"name": "entity:article"},
            ]
        }
        with (
            patch.object(status, "gh_json", return_value=current),
            patch.object(status, "run_command") as run_command,
        ):
            result = status.sync_issue_labels(
                "owner/repo",
                330,
                {"operation_label": "content:create", "entity_label": "entity:article"},
            )
        self.assertEqual(result, ["content:create", "entity:article", "status:received"])
        run_command.assert_not_called()


if __name__ == "__main__":
    unittest.main()
