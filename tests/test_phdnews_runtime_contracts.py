import unittest

from scripts.phdnews_runtime_contracts import (
    COMMENT_POST_KEY_FALLBACK,
    build_comment_request,
    comment_response_has_error,
    validate_comment_request,
)


class CommentRequestContractTests(unittest.TestCase):
    def test_minimum_and_maximum_text_lengths_are_accepted(self):
        validate_comment_request({"p": "post-1", "t": "x"})
        validate_comment_request({"p": "post-1", "t": "x" * 280})

    def test_empty_and_overlong_text_are_rejected(self):
        for value in ("", "x" * 281):
            with self.subTest(length=len(value)):
                with self.assertRaises(ValueError):
                    validate_comment_request({"p": "post-1", "t": value})

    def test_exact_text_is_preserved_without_trimming(self):
        payload = build_comment_request(post_key="post-1", text="  comment  ")
        self.assertEqual(payload["t"], "  comment  ")

    def test_missing_post_key_uses_observed_fallback(self):
        payload = build_comment_request(post_key=None, text="comment")
        self.assertEqual(payload["p"], COMMENT_POST_KEY_FALLBACK)

    def test_empty_post_key_uses_observed_fallback(self):
        payload = build_comment_request(post_key="", text="comment")
        self.assertEqual(payload["p"], COMMENT_POST_KEY_FALLBACK)

    def test_parent_key_is_omitted_when_missing_or_no(self):
        self.assertNotIn("c", build_comment_request(post_key="post-1", text="x"))
        self.assertNotIn(
            "c",
            build_comment_request(post_key="post-1", text="x", parent_key="no"),
        )

    def test_parent_key_is_included_when_present(self):
        payload = build_comment_request(
            post_key="post-1", text="reply", parent_key="parent-2"
        )
        self.assertEqual(payload["c"], "parent-2")

    def test_default_tag_is_omitted_when_missing_or_empty(self):
        self.assertNotIn("t0", build_comment_request(post_key="post-1", text="x"))
        self.assertNotIn(
            "t0",
            build_comment_request(
                post_key="post-1", text="x", default_tag_name=""
            ),
        )

    def test_default_tag_is_included_when_present(self):
        payload = build_comment_request(
            post_key="post-1", text="x", default_tag_name="tag-name"
        )
        self.assertEqual(payload["t0"], "tag-name")

    def test_missing_required_fields_and_invalid_types_are_rejected(self):
        for payload in ({"t": "x"}, {"p": "post-1"}, {"p": 1, "t": "x"}, {"p": "post-1", "t": 1}):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    validate_comment_request(payload)

    def test_unknown_fields_and_invalid_optional_values_are_rejected(self):
        with self.assertRaises(ValueError):
            validate_comment_request({"p": "post-1", "t": "x", "unexpected": True})
        with self.assertRaises(ValueError):
            validate_comment_request({"p": "post-1", "t": "x", "c": ""})
        with self.assertRaises(ValueError):
            validate_comment_request({"p": "post-1", "t": "x", "t0": 3})

    def test_response_has_error_truthiness_matches_client_branch(self):
        for response in ({"hasError": False}, {"hasError": 0}, {"hasError": ""}, {}):
            with self.subTest(response=response):
                self.assertFalse(comment_response_has_error(response))
        for response in ({"hasError": True}, {"hasError": "error"}, {"hasError": []}, {"hasError": {}}):
            with self.subTest(response=response):
                self.assertTrue(comment_response_has_error(response))

    def test_non_object_response_is_rejected(self):
        with self.assertRaises(ValueError):
            comment_response_has_error(None)


if __name__ == "__main__":
    unittest.main()
