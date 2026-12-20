import threading
import unittest

from scripts.phdnews_runtime_contracts import (
    COMMENT_POST_KEY_FALLBACK,
    CommentSubmissionController,
    build_subscription_form,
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


class CommentSubmissionStateTests(unittest.TestCase):
    def test_application_failure_preserves_editor_text_and_clears_sending(self):
        controller = CommentSubmissionController(lambda _payload: {"hasError": True})
        result = controller.submit(post_key="post-1", text="keep this")
        self.assertEqual(result, "application_error")
        self.assertEqual(controller.text, "keep this")
        self.assertEqual(controller.error, "application_error")
        self.assertFalse(controller.sending)

    def test_timeout_does_not_retry_automatically_and_manual_retry_is_explicit(self):
        calls = []
        responses = iter([TimeoutError("ambiguous timeout"), {"hasError": False}])

        def transport(payload):
            calls.append(payload.copy())
            outcome = next(responses)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        controller = CommentSubmissionController(transport)
        self.assertEqual(controller.submit(post_key="post-1", text="same text"), "network_error")
        self.assertEqual(len(calls), 1)
        self.assertEqual(controller.text, "same text")
        self.assertEqual(controller.submit(post_key="post-1", text="same text"), "success")
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], calls[1])
        self.assertEqual(controller.text, "")
        self.assertFalse(controller.sending)

    def test_duplicate_submission_while_request_is_in_flight_is_rejected(self):
        started = threading.Event()
        release = threading.Event()
        calls = []

        def transport(payload):
            calls.append(payload.copy())
            started.set()
            self.assertTrue(release.wait(timeout=2))
            return {"hasError": False}

        controller = CommentSubmissionController(transport)
        results = []
        worker = threading.Thread(
            target=lambda: results.append(
                controller.submit(post_key="post-1", text="one comment")
            )
        )
        worker.start()
        self.assertTrue(started.wait(timeout=2))
        self.assertEqual(
            controller.submit(post_key="post-1", text="duplicate click"),
            "already_sending",
        )
        release.set()
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(results, ["success"])
        self.assertEqual(len(calls), 1)

    def test_invalid_response_is_not_reported_as_success(self):
        controller = CommentSubmissionController(lambda _payload: None)
        self.assertEqual(controller.submit(post_key="post-1", text="comment"), "invalid_response")
        self.assertEqual(controller.text, "comment")
        self.assertEqual(controller.error, "invalid_response")

    def test_success_survives_local_callback_exception(self):
        controller = CommentSubmissionController(
            lambda _payload: {"hasError": False},
            on_submit=lambda: (_ for _ in ()).throw(RuntimeError("callback failed")),
        )
        self.assertEqual(controller.submit(post_key="post-1", text="comment"), "success")
        self.assertEqual(controller.text, "")
        self.assertIsNone(controller.error)


class SubscriptionFormContractTests(unittest.TestCase):
    def test_form_preserves_native_post_new_tab_and_required_email_contract(self):
        form = build_subscription_form(
            action_url="https://provider.invalid/subscribe",
            email="reader@example.invalid",
        )
        self.assertEqual(form["method"], "POST")
        self.assertEqual(form["action"], "https://provider.invalid/subscribe")
        self.assertEqual(form["target"], "_blank")
        self.assertEqual(
            form["fields"],
            [{"name": "email", "type": "email", "required": True, "value": "reader@example.invalid"}],
        )

    def test_form_rejects_missing_or_non_http_action_and_empty_email(self):
        for action in ("", "javascript:alert(1)", "/relative/path"):
            with self.subTest(action=action):
                with self.assertRaises(ValueError):
                    build_subscription_form(action_url=action, email="reader@example.invalid")
        with self.assertRaises(ValueError):
            build_subscription_form(
                action_url="https://provider.invalid/subscribe",
                email="",
            )


if __name__ == "__main__":
    unittest.main()
