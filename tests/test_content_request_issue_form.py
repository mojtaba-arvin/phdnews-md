import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
FORM_PATH = ROOT / ".github" / "ISSUE_TEMPLATE" / "content_request.yml"


class ContentRequestIssueFormTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.form = yaml.safe_load(FORM_PATH.read_text(encoding="utf-8"))

    def test_form_has_stable_identity_and_existing_label(self):
        self.assertEqual(self.form["name"], "Content request")
        self.assertEqual(self.form["labels"], ["enhancement"])
        self.assertEqual(self.form["title"], "content: ")

    def test_supported_operations_are_routine_and_reversible(self):
        operation = next(item for item in self.form["body"] if item.get("id") == "operation")
        self.assertEqual(
            operation["attributes"]["options"],
            ["Create", "Update", "Repair", "Archive (logical deletion — pending Issue #326)"],
        )
        self.assertNotIn("Physical delete", operation["attributes"]["options"])

    def test_form_uses_human_readable_references_not_internal_ids(self):
        ids = {item.get("id") for item in self.form["body"] if item.get("id")}
        self.assertIn("content_title", ids)
        self.assertIn("existing_reference", ids)
        self.assertNotIn("record_id", ids)
        self.assertNotIn("repository", ids)
        self.assertNotIn("branch", ids)
        self.assertNotIn("destination_path", ids)

    def test_article_markdown_is_rendered_in_issue_body(self):
        body = next(item for item in self.form["body"] if item.get("id") == "markdown_body")
        self.assertEqual(body["attributes"]["render"], "markdown")
        self.assertTrue(body["validations"]["required"] is False)

    def test_form_captures_editorial_metadata_and_validation_context(self):
        ids = {item.get("id") for item in self.form["body"] if item.get("id")}
        self.assertTrue(
            {
                "operation", "entity", "content_title", "locale", "summary",
                "markdown_body", "author", "taxonomy", "related_content",
                "media", "sources", "seo", "publication_intent",
                "existing_reference", "validation_expectation",
            }.issubset(ids)
        )

    def test_required_fields_are_explicit(self):
        required = {
            item["id"]
            for item in self.form["body"]
            if item.get("id") and item.get("validations", {}).get("required")
        }
        self.assertEqual(required, {"operation", "entity", "content_title", "summary", "publication_intent"})


if __name__ == "__main__":
    unittest.main()
