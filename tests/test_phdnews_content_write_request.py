from __future__ import annotations

import copy
import unittest
from unittest.mock import patch

from scripts import phdnews_content_write_request as writer


BASE_SHA = "a" * 40
PAYLOAD_SHA = "b" * 64


def create_request():
    return {
        "request_id": "create-tag-research-methods-01",
        "operation": "create",
        "expected_base_sha": BASE_SHA,
        "type": "tag",
        "record": {
            "id": "tag:research-methods",
            "type": "tag",
            "schema_version": 1,
            "name": "Research methods",
            "slug": "research-methods",
            "provenance": {
                "origin": "editorial",
                "recorded_at": "2026-12-22T00:00:00Z",
            },
        },
    }


def update_request():
    return {
        "request_id": "update-tag-research-methods-01",
        "operation": "update",
        "expected_base_sha": BASE_SHA,
        "type": "tag",
        "id": "tag:research-methods",
        "patch": {"name": "Updated research methods"},
    }


def metadata(request_id="create-tag-research-methods-01", payload_sha=PAYLOAD_SHA, base=BASE_SHA):
    return {
        "request_id": request_id,
        "payload_sha256": payload_sha,
        "expected_base_sha": base,
    }


class ContentWriteRequestTests(unittest.TestCase):
    def test_request_schema_accepts_create_and_update(self):
        self.assertEqual(writer.validate_request(create_request())["operation"], "create")
        self.assertEqual(writer.validate_request(update_request())["operation"], "update")

    def test_request_schema_rejects_untrusted_destination_fields(self):
        request = create_request()
        request["path"] = "database/records/tags/attacker.md"
        with self.assertRaisesRegex(writer.RequestError, "Additional properties"):
            writer.validate_request(request)

    def test_request_schema_rejects_invalid_request_id_and_base_sha(self):
        request = create_request()
        request["request_id"] = "Bad_Request_ID"
        with self.assertRaises(writer.RequestError):
            writer.validate_request(request)
        request = create_request()
        request["expected_base_sha"] = "not-a-commit"
        with self.assertRaises(writer.RequestError):
            writer.validate_request(request)

    def test_create_type_must_match_record_type(self):
        request = create_request()
        request["record"]["type"] = "article"
        with self.assertRaisesRegex(writer.RequestError, "must match"):
            writer.validate_request(request)

    def test_update_type_must_match_existing_canonical_record(self):
        records = {"tag:research-methods": ({"type": "tag"}, None, None)}
        with patch.object(writer.content_module, "load_dataset", return_value=(records, [])):
            writer.validate_request_target_type(update_request())
            wrong_type = update_request()
            wrong_type["type"] = "article"
            with self.assertRaisesRegex(writer.RequestError, "does not match"):
                writer.validate_request_target_type(wrong_type)

    def test_update_target_must_exist_and_dataset_must_be_valid(self):
        with patch.object(writer.content_module, "load_dataset", return_value=({}, [])):
            with self.assertRaisesRegex(writer.RequestError, "does not exist"):
                writer.validate_request_target_type(update_request())
        with patch.object(writer.content_module, "load_dataset", return_value=({}, ["bad record"])):
            with self.assertRaisesRegex(writer.RequestError, "cannot be safely indexed"):
                writer.validate_request_target_type(update_request())

    def test_create_target_type_check_does_not_read_existing_dataset(self):
        with patch.object(writer.content_module, "load_dataset", side_effect=AssertionError("unexpected read")):
            writer.validate_request_target_type(create_request())

    def test_create_cannot_supply_update_only_fields(self):
        request = create_request()
        request["id"] = "tag:other"
        with self.assertRaises(writer.RequestError):
            writer.validate_request(request)

    def test_update_requires_type_id_and_patch(self):
        request = update_request()
        del request["patch"]
        with self.assertRaises(writer.RequestError):
            writer.validate_request(request)

    def test_update_can_replace_body_without_record_patch_fields(self):
        request = update_request()
        request["patch"] = {}
        request["body"] = "Updated Markdown body"
        self.assertEqual(writer.validate_request(request)["body"], "Updated Markdown body")

    def test_comment_parser_requires_exact_marker_and_json(self):
        valid = writer.parse_request_comment(
            writer.REQUEST_MARKER + "\n" + __import__("json").dumps(create_request())
        )
        self.assertEqual(valid["request_id"], create_request()["request_id"])
        with self.assertRaises(writer.RequestError):
            writer.parse_request_comment("please " + writer.REQUEST_MARKER + "\n{}")
        with self.assertRaisesRegex(writer.RequestError, "JSON is invalid"):
            writer.parse_request_comment(writer.REQUEST_MARKER + "\n{bad")

    def test_payload_hash_is_independent_of_json_object_key_order(self):
        request = create_request()
        reversed_request = dict(reversed(list(request.items())))
        self.assertEqual(
            writer.canonical_payload_sha256(request),
            writer.canonical_payload_sha256(reversed_request),
        )

    def test_branch_name_is_deterministic_and_issue_scoped(self):
        branch = writer.build_branch_name(266, "create-tag-research-methods-01")
        self.assertEqual(branch, "feat/issue-266-content-write-create-tag-research-methods-01")

    def test_commit_subject_is_conventional_and_derived_from_record_identity(self):
        self.assertEqual(
            writer.commit_subject(create_request()),
            "feat(database): create tag research-methods",
        )
        self.assertEqual(
            writer.commit_subject(update_request()),
            "fix(database): update tag research-methods",
        )

    def test_commit_metadata_round_trips(self):
        request = create_request()
        raw = writer.commit_metadata(request, PAYLOAD_SHA)
        parsed = writer.parse_metadata(raw)
        self.assertTrue(
            writer.metadata_matches(
                parsed,
                request["request_id"],
                PAYLOAD_SHA,
                request["expected_base_sha"],
            )
        )

    def test_result_comment_round_trips(self):
        result = {
            "request_id": "create-tag-research-methods-01",
            "payload_sha256": PAYLOAD_SHA,
            "status": "PR_OPENED",
        }
        body = writer.result_comment_body(result)
        self.assertEqual(writer.parse_result_comment(body), result)
        self.assertIsNone(writer.parse_result_comment("ordinary human comment"))

    def test_retry_resumes_matching_pushed_branch_after_pr_creation_failure(self):
        request_id = "create-tag-research-methods-01"
        decision = writer.idempotency_decision(
            request_id=request_id,
            payload_sha256=PAYLOAD_SHA,
            expected_base_sha=BASE_SHA,
            prior_result={
                "request_id": request_id,
                "payload_sha256": PAYLOAD_SHA,
                "status": "ERROR",
            },
            existing_branch_metadata=metadata(request_id),
        )
        self.assertEqual(decision, "resume_branch")

    def test_retry_recovers_matching_pr_after_result_comment_failure(self):
        request_id = "create-tag-research-methods-01"
        decision = writer.idempotency_decision(
            request_id=request_id,
            payload_sha256=PAYLOAD_SHA,
            expected_base_sha=BASE_SHA,
            existing_pr_metadata=metadata(request_id),
        )
        self.assertEqual(decision, "existing_pr")

    def test_request_id_reuse_with_different_payload_is_conflict(self):
        decision = writer.idempotency_decision(
            request_id="create-tag-research-methods-01",
            payload_sha256="c" * 64,
            expected_base_sha=BASE_SHA,
            prior_result={
                "request_id": "create-tag-research-methods-01",
                "payload_sha256": PAYLOAD_SHA,
                "status": "ERROR",
            },
        )
        self.assertEqual(decision, "conflict")

    def test_mismatched_existing_branch_or_pr_metadata_is_conflict(self):
        self.assertEqual(
            writer.idempotency_decision(
                request_id="create-tag-research-methods-01",
                payload_sha256=PAYLOAD_SHA,
                expected_base_sha=BASE_SHA,
                existing_branch_metadata={},
            ),
            "conflict",
        )
        self.assertEqual(
            writer.idempotency_decision(
                request_id="create-tag-research-methods-01",
                payload_sha256=PAYLOAD_SHA,
                expected_base_sha=BASE_SHA,
                existing_pr_metadata=metadata(payload_sha="c" * 64),
            ),
            "conflict",
        )

    def test_terminal_result_is_not_replayed(self):
        self.assertEqual(
            writer.idempotency_decision(
                request_id="create-tag-research-methods-01",
                payload_sha256=PAYLOAD_SHA,
                expected_base_sha=BASE_SHA,
                prior_result={
                    "request_id": "create-tag-research-methods-01",
                    "payload_sha256": PAYLOAD_SHA,
                    "status": "PR_OPENED",
                },
            ),
            "done",
        )

    def test_error_without_branch_or_pr_is_retryable(self):
        self.assertEqual(
            writer.idempotency_decision(
                request_id="create-tag-research-methods-01",
                payload_sha256=PAYLOAD_SHA,
                expected_base_sha=BASE_SHA,
                prior_result={
                    "request_id": "create-tag-research-methods-01",
                    "payload_sha256": PAYLOAD_SHA,
                    "status": "VALIDATION_FAILED",
                },
            ),
            "retry",
        )

    def test_owner_only_issue_comment_authorization(self):
        event = {
            "repository": {"owner": {"id": 42}},
            "issue": {"number": 266, "state": "open"},
            "comment": {"user": {"id": 42}, "body": writer.REQUEST_MARKER + "\n{}"},
        }
        self.assertTrue(writer.authorized_issue_comment(event))
        wrong_actor = copy.deepcopy(event)
        wrong_actor["comment"]["user"]["id"] = 43
        self.assertFalse(writer.authorized_issue_comment(wrong_actor))
        closed_issue = copy.deepcopy(event)
        closed_issue["issue"]["state"] = "closed"
        self.assertFalse(writer.authorized_issue_comment(closed_issue))
        pull_request = copy.deepcopy(event)
        pull_request["issue"]["pull_request"] = {"url": "https://api.github.com/pulls/1"}
        self.assertFalse(writer.authorized_issue_comment(pull_request))
        wrong_marker = copy.deepcopy(event)
        wrong_marker["comment"]["body"] = "content-write:v2\n{}"
        self.assertFalse(writer.authorized_issue_comment(wrong_marker))

    def test_result_lookup_ignores_human_comments_and_selects_latest_bot_result(self):
        comments = [
            {
                "created_at": "2026-12-22T00:00:00Z",
                "user": {"login": "mojtaba-arvin"},
                "body": writer.result_comment_body({"request_id": "x", "status": "ERROR"}),
            },
            {
                "created_at": "2026-12-22T00:01:00Z",
                "user": {"login": "github-actions[bot]"},
                "body": writer.result_comment_body(
                    {"request_id": "x", "payload_sha256": PAYLOAD_SHA, "status": "ERROR"}
                ),
            },
            {
                "created_at": "2026-12-22T00:02:00Z",
                "user": {"login": "github-actions[bot]"},
                "body": writer.result_comment_body(
                    {"request_id": "x", "payload_sha256": PAYLOAD_SHA, "status": "VALIDATION_FAILED"}
                ),
            },
        ]
        self.assertEqual(
            writer.find_prior_result(comments, "x")["status"],
            "VALIDATION_FAILED",
        )

    def test_record_path_from_pr_body_accepts_only_canonical_roots(self):
        body = "- Canonical path: database/records/tags/research-methods.md"
        self.assertEqual(
            writer.record_path_from_pr_body(body),
            "database/records/tags/research-methods.md",
        )
        with self.assertRaises(writer.RequestError):
            writer.record_path_from_pr_body("- Canonical path: ../../outside.md")

    def test_cli_payload_keeps_operation_shape_strict(self):
        self.assertEqual(
            writer.build_cli_payload(create_request()),
            {"record": create_request()["record"]},
        )
        update = update_request()
        update["body"] = "Body"
        self.assertEqual(
            writer.build_cli_payload(update),
            {"patch": update["patch"], "body": "Body"},
        )

    def test_pr_body_contains_issue_and_idempotency_metadata(self):
        request = create_request()
        body = writer.build_pr_body(
            issue_number=266,
            request=request,
            payload_sha256=PAYLOAD_SHA,
            record_path="database/records/tags/research-methods.md",
        )
        self.assertIn("Refs #266", body)
        self.assertIn("Content-Write-Request: " + request["request_id"], body)
        self.assertIn("Payload-SHA256: " + PAYLOAD_SHA, body)
        self.assertIn("Canonical path: database/records/tags/research-methods.md", body)


if __name__ == "__main__":
    unittest.main()
