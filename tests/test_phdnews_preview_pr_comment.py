import unittest
from unittest import mock

from scripts import phdnews_preview_pr_comment as comments


HEAD = "a" * 40
BASE = "b" * 40
REPOSITORY = "mojtaba-arvin/phdnews-md"
URL = "https://mojtaba-arvin.github.io/phdnews-md/previews/pr-123/"


class PreviewCommentTests(unittest.TestCase):
    def test_updates_existing_sticky_comment_instead_of_spamming(self):
        with mock.patch.object(
            comments,
            "api_json",
            side_effect=[
                [{"id": 55, "body": "old text\\n" + comments.MARKER}],
                {"id": 55, "body": "updated"},
            ],
        ) as api:
            result = comments.update_preview_comment(
                "mojtaba-arvin/phdnews-md", 123, "token", "ready", URL, HEAD, BASE, "0.3.0"
            )
        self.assertEqual(result["id"], 55)
        self.assertEqual(api.call_args_list[1].args[0], "PATCH")
        body = api.call_args_list[1].args[3]["body"]
        self.assertIn(URL, body)
        self.assertIn(HEAD, body)
        self.assertIn("noindex", body)
        self.assertIn(REPOSITORY, body)
        self.assertIn("PR: #123", body)
        self.assertIn("Deployment result: ready", body)

    def test_creates_comment_when_marker_is_absent(self):
        with mock.patch.object(
            comments,
            "api_json",
            side_effect=[[], {"id": 77}],
        ) as api:
            result = comments.update_preview_comment(
                "mojtaba-arvin/phdnews-md", 123, "token", "ready", URL, HEAD, BASE, "0.3.0"
            )
        self.assertEqual(result["id"], 77)
        self.assertEqual(api.call_args_list[1].args[0], "POST")

    def test_marks_preview_removed_without_link(self):
        body = comments.render_body(REPOSITORY, 123, "removed", "", HEAD, BASE, "0.3.0")
        self.assertIn("preview path has been removed", body)
        self.assertIn(REPOSITORY, body)
        self.assertIn("Deployment result: removed", body)
        self.assertNotIn("https://", body)

    def test_rejects_noncanonical_preview_url(self):
        with self.assertRaises(comments.CommentError):
            comments.update_preview_comment(
                "mojtaba-arvin/phdnews-md", 123, "token", "ready",
                "https://attacker.github.io/phdnews-md/previews/pr-123/", HEAD, BASE, "0.3.0"
            )


if __name__ == "__main__":
    unittest.main()
