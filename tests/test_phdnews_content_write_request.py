from __future__ import annotations

import copy
import json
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


def repair_request():
    request = update_request()
    request["request_id"] = "repair-tag-research-methods-01"
    request["operation"] = "repair"
    request["patch"] = {"name": "Repaired research methods"}
    return request


def archive_request():
    request = update_request()
    request["request_id"] = "archive-tag-research-methods-01"
    request["operation"] = "archive"
    request["expected_record_sha256"] = "b" * 64
    request["reason"] = "The taxonomy term is no longer maintained."
    request["patch"] = {"status": "archived"}
    return request


def metadata(request_id="create-tag-research-methods-01", payload_sha=PAYLOAD_SHA, base=BASE_SHA):
    return {
        "request_id": request_id,
        "payload_sha256": payload_sha,
        "expected_base_sha": base,
    }


class ContentWriteRequestTests(unittest.TestCase):
    def test_request_schema_accepts_create_update_and_repair(self):
        self.assertEqual(writer.validate_request(create_request())["operation"], "create")
        self.assertEqual(writer.validate_request(update_request())["operation"], "update")
        self.assertEqual(writer.validate_request(repair_request())["operation"], "repair")
        self.assertEqual(
            writer.commit_subject(repair_request()),
            "fix(database): repair tag research-methods",
        )
        self.assertEqual(
            writer.build_cli_payload(repair_request()),
            {"patch": {"name": "Repaired research methods"}},
        )

    def test_logical_archive_requires_record_hash_reason_and_archived_status(self):
        request = archive_request()
        self.assertEqual(writer.validate_request(request)["operation"], "archive")
        self.assertEqual(writer.commit_subject(request), "fix(database): archive tag research-methods")
        self.assertEqual(writer.build_cli_payload(request), {"patch": {"status": "archived"}})
        invalid = dict(request)
        invalid["patch"] = {"status": "deleted"}
        with self.assertRaises(writer.RequestError):
            writer.validate_request(invalid)

    def test_logical_archive_uses_guarded_update_cli(self):
        request = archive_request()
        output = {
            "action": "updated",
            "id": request["id"],
            "expected_base_sha": request["expected_base_sha"],
            "branch": "feat/issue-12-content-write-test",
            "path": "database/records/tags/research-methods.md",
        }
        with patch.object(
            writer,
            "run_command",
            side_effect=[
                writer.subprocess.CompletedProcess(
                    args=["python3"], returncode=0, stdout=json.dumps(output), stderr=""
                ),
                writer.subprocess.CompletedProcess(
                    args=["git"], returncode=0, stdout="feat/issue-12-content-write-test", stderr=""
                ),
            ],
        ) as run_command:
            path = writer.run_content_cli(request)
        self.assertEqual(path, "database/records/tags/research-methods.md")
        command = run_command.call_args_list[0].args[0]
        self.assertEqual(command[2], "update")
        self.assertIn("--expected-record-sha256", command)
        self.assertIn(request["expected_record_sha256"], command)

    def test_logical_archive_schema_applies_to_all_registered_record_families(self):
        record_types = [
            "article", "author", "media_asset", "discussion_entry",
            "category", "tag", "topic", "page_definition", "menu", "icon",
            "icon_map", "migration_exception", "design_token", "theme",
            "responsive_contract", "site_setting", "creative", "placement",
            "relationship",
        ]
        for record_type in record_types:
            request = archive_request()
            request["type"] = record_type
            request["id"] = f"{record_type}:sample"
            with self.subTest(record_type=record_type):
                self.assertEqual(writer.validate_request(request)["operation"], "archive")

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

    def test_merged_result_is_terminal(self):
        self.assertEqual(
            writer.idempotency_decision(
                request_id="create-tag-research-methods-01",
                payload_sha256=PAYLOAD_SHA,
                expected_base_sha=BASE_SHA,
                prior_result={
                    "request_id": "create-tag-research-methods-01",
                    "payload_sha256": PAYLOAD_SHA,
                    "status": "MERGED",
                },
            ),
            "done",
        )

    def test_pr_opened_result_resumes_matching_existing_pr(self):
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
                existing_pr_metadata=metadata(),
            ),
            "existing_pr",
        )

    def test_merge_pending_result_resumes_matching_existing_pr(self):
        self.assertEqual(
            writer.idempotency_decision(
                request_id="create-tag-research-methods-01",
                payload_sha256=PAYLOAD_SHA,
                expected_base_sha=BASE_SHA,
                prior_result={
                    "request_id": "create-tag-research-methods-01",
                    "payload_sha256": PAYLOAD_SHA,
                    "status": "MERGE_PENDING",
                },
                existing_pr_metadata=metadata(),
            ),
            "existing_pr",
        )

    def test_auto_merge_uses_github_checks_without_admin_or_branch_deletion(self):
        open_pr = {"state": "OPEN", "headRefOid": "c" * 40}
        merged_pr = {
            "state": "MERGED",
            "headRefOid": "c" * 40,
            "mergeCommit": {"oid": "d" * 40},
        }
        with (
            patch.object(writer, "get_pull_request_state", side_effect=[open_pr, merged_pr]),
            patch.object(writer, "run_command") as run_command,
            patch.object(writer, "verify_merge_on_main", return_value="e" * 40),
            patch.object(writer.time, "monotonic", side_effect=[0, 1]),
            patch.object(writer.time, "sleep"),
        ):
            result = writer.request_auto_merge_and_wait(
                "owner/repo", 12, "c" * 40, timeout_seconds=30
            )
        self.assertEqual(result["status"], "MERGED")
        self.assertEqual(result["merge_commit_sha"], "d" * 40)
        self.assertEqual(result["main_sha"], "e" * 40)
        command = run_command.call_args.args[0]
        self.assertIn("--auto", command)
        self.assertIn("--squash", command)
        self.assertNotIn("--admin", command)
        self.assertNotIn("--delete-branch", command)

    def test_auto_merge_pending_does_not_claim_success(self):
        with (
            patch.object(
                writer,
                "get_pull_request_state",
                return_value={
                    "state": "OPEN",
                    "headRefOid": "c" * 40,
                    "reviewDecision": "REVIEW_REQUIRED",
                    "mergeStateStatus": "BLOCKED",
                    "autoMergeRequest": {"enabledAt": "2026-12-22T00:00:00Z"},
                },
            ),
            patch.object(writer, "run_command"),
            patch.object(writer.time, "monotonic", side_effect=[0, 1801]),
            patch.object(writer.time, "sleep"),
        ):
            result = writer.request_auto_merge_and_wait(
                "owner/repo", 12, "c" * 40, timeout_seconds=1800
            )
        self.assertEqual(result["status"], "MERGE_PENDING")
        self.assertEqual(result["review_decision"], "REVIEW_REQUIRED")
        self.assertEqual(result["merge_state"], "BLOCKED")
        self.assertTrue(result["auto_merge_enabled"])
        self.assertIn("human review", result["message"])
        self.assertNotIn("merge_commit_sha", result)

    def test_auto_merge_refuses_stale_head_before_enabling_merge(self):
        with (
            patch.object(
                writer,
                "get_pull_request_state",
                return_value={"state": "OPEN", "headRefOid": "d" * 40},
            ),
            patch.object(writer, "run_command") as run_command,
        ):
            with self.assertRaisesRegex(writer.RequestError, "head changed"):
                writer.request_auto_merge_and_wait("owner/repo", 12, "c" * 40)
        run_command.assert_not_called()

    def test_failed_required_check_stops_before_merge_validation(self):
        with (
            patch.object(writer, "get_remote_sha", return_value="c" * 40),
            patch.object(
                writer,
                "dispatch_workflow_and_wait",
                side_effect=writer.ValidationFailure("canonical checks failed"),
            ),
        ):
            with self.assertRaisesRegex(writer.ValidationFailure, "canonical checks failed"):
                writer.run_required_checks("owner/repo", "feat/issue-12-content-write-test", BASE_SHA)

    def test_issue_closure_retries_transient_failure(self):
        failure = writer.subprocess.CompletedProcess(
            args=["gh"], returncode=1, stdout="", stderr="temporary API failure"
        )
        success = writer.subprocess.CompletedProcess(
            args=["gh"], returncode=0, stdout="", stderr=""
        )
        with (
            patch.object(writer, "run_command", side_effect=[failure, success]) as run_command,
            patch.object(writer.time, "sleep"),
        ):
            writer.close_tracking_issue("owner/repo", 12)
        self.assertEqual(run_command.call_count, 2)

    def test_status_transition_removes_old_status_labels_only(self):
        with (
            patch.object(writer, "gh_json", return_value={"labels": [
                {"name": "status:processing"},
                {"name": "status:received"},
                {"name": "content:create"},
            ]}),
            patch.object(writer, "run_command") as run_command,
        ):
            writer.set_issue_status("owner/repo", 12, "ready")
        command = run_command.call_args.args[0]
        self.assertIn("status:ready", command)
        self.assertIn("status:processing", command)
        self.assertIn("status:received", command)
        self.assertNotIn("content:create", command)
        self.assertIn("--remove-label", command)

    def test_classification_label_registry_is_deterministic(self):
        self.assertEqual(writer.CLASSIFICATION_LABELS, tuple(sorted(set(writer.OPERATION_LABELS.values()) | set(writer.ENTITY_LABELS.values()))))

    def test_issue_classification_labels_are_derived_and_replace_stale_classification_only(self):
        request = create_request()
        with (
            patch.object(writer, "gh_json", return_value={"labels": [
                {"name": "enhancement"}, {"name": "content:update"},
                {"name": "entity:article"}, {"name": "status:processing"},
            ]}),
            patch.object(writer, "run_command") as run_command,
        ):
            writer.set_issue_classification("owner/repo", 12, request)
        command = run_command.call_args.args[0]
        self.assertIn("content:create", command)
        self.assertIn("entity:taxonomy", command)
        self.assertIn("content:update", command)
        self.assertIn("entity:article", command)
        self.assertNotIn("enhancement", command)
        self.assertNotIn("status:processing", command)

    def test_issue_classification_is_idempotent(self):
        request = create_request()
        with (
            patch.object(writer, "gh_json", return_value={"labels": [
                {"name": "content:create"}, {"name": "entity:taxonomy"},
            ]}),
            patch.object(writer, "run_command") as run_command,
        ):
            writer.set_issue_classification("owner/repo", 12, request)
        run_command.assert_not_called()

    def test_issue_classification_maps_archive_and_non_article_families(self):
        self.assertEqual(writer.OPERATION_LABELS["archive"], "content:delete")
        self.assertEqual(writer.ENTITY_LABELS["site_setting"], "entity:site-config")
        self.assertEqual(writer.ENTITY_LABELS["discussion_entry"], "entity:discussion")

    def test_tracking_issue_closes_only_with_completed_reason(self):
        with patch.object(
            writer,
            "run_command",
            return_value=writer.subprocess.CompletedProcess(
                args=["gh"], returncode=0, stdout="", stderr=""
            ),
        ) as run_command:
            writer.close_tracking_issue("owner/repo", 12)
        command = run_command.call_args.args[0]
        self.assertEqual(command[:3], ["gh", "issue", "close"])
        self.assertIn("--reason", command)
        self.assertIn("completed", command)

    def test_terminal_success_is_not_recorded_or_closed_if_result_post_fails(self):
        result = {
            "status": "MERGED",
            "merge_commit_sha": "d" * 40,
            "main_sha": "e" * 40,
            "request_id": "create-tag-research-methods-01",
        }
        with (
            patch.object(writer, "post_result", side_effect=RuntimeError("comment API unavailable")),
            patch.object(writer, "set_issue_status") as set_status,
            patch.object(writer, "close_tracking_issue") as close_issue,
        ):
            with self.assertRaisesRegex(RuntimeError, "comment API unavailable"):
                writer.record_terminal_success("owner/repo", 12, result)
        set_status.assert_not_called()
        close_issue.assert_not_called()

    def test_result_retry_updates_existing_bot_comment_instead_of_duplicating(self):
        prior = {
            "request_id": "create-tag-research-methods-01",
            "payload_sha256": PAYLOAD_SHA,
            "status": "MERGE_PENDING",
        }
        comment = {
            "id": 99,
            "created_at": "2026-12-22T00:00:00Z",
            "user": {"login": "github-actions[bot]"},
            "body": writer.result_comment_body(prior),
        }
        result = {**prior, "status": "MERGED", "merge_commit_sha": "d" * 40}
        with (
            patch.object(writer, "get_issue_comments", return_value=[comment]),
            patch.object(writer, "run_command") as run_command,
        ):
            writer.post_result("owner/repo", 12, result)
        command = run_command.call_args.args[0]
        self.assertIn("PATCH", command)
        self.assertIn("repos/owner/repo/issues/comments/99", command)
        self.assertNotIn("repos/owner/repo/issues/12/comments", command)

    def test_result_post_creates_comment_when_no_prior_result_exists(self):
        result = {
            "request_id": "create-tag-research-methods-01",
            "payload_sha256": PAYLOAD_SHA,
            "status": "MERGE_PENDING",
        }
        with (
            patch.object(writer, "get_issue_comments", return_value=[]),
            patch.object(writer, "run_command") as run_command,
        ):
            writer.post_result("owner/repo", 12, result)
        command = run_command.call_args.args[0]
        self.assertIn("POST", command)
        self.assertIn("repos/owner/repo/issues/12/comments", command)

    def test_terminal_success_requires_a_merge_commit_sha(self):
        with (
            patch.object(writer, "post_result") as post_result,
            patch.object(writer, "set_issue_status") as set_status,
            patch.object(writer, "close_tracking_issue") as close_issue,
        ):
            with self.assertRaisesRegex(writer.ValidationFailure, "verified merge and main SHAs"):
                writer.record_terminal_success("owner/repo", 12, {"status": "MERGED"})
        post_result.assert_not_called()
        set_status.assert_not_called()
        close_issue.assert_not_called()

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


    def test_issue_form_metadata_is_additive_and_constrained(self):
        request = create_request()
        request.update({
            "request_summary": "Create a readable research-methods taxonomy term.",
            "publication_intent": "draft",
            "existing_reference": "",
        })
        self.assertEqual(writer.validate_request(request)["publication_intent"], "draft")
        invalid = dict(request)
        invalid["publication_intent"] = "archive"
        with self.assertRaises(writer.RequestError):
            writer.validate_request(invalid)
        invalid = dict(request)
        invalid["existing_reference"] = {"url": "https://example.com"}
        with self.assertRaises(writer.RequestError):
            writer.validate_request(invalid)


    def test_required_workflows_include_dispatchable_minimal_preview_validation(self):
        self.assertEqual(
            writer.WORKFLOWS,
            ("canonical-database.yml", "policy.yml", "database-preview-validation.yml"),
        )
        workflow_path = writer.ROOT / ".github" / "workflows" / "database-preview-validation.yml"
        workflow = workflow_path.read_text(encoding="utf-8")
        self.assertIn("  workflow_dispatch:\n    inputs:\n      base_sha:", workflow)
        self.assertIn("inputs.base_sha", workflow)

    def test_required_checks_dispatch_policy_with_exact_pr_head(self):
        branch = "feat/issue-12-content-write-test"
        head_sha = "c" * 40
        canonical = {"workflow": writer.WORKFLOWS[0], "run_id": 1, "head_sha": head_sha, "conclusion": "success"}
        policy = {"workflow": writer.WORKFLOWS[1], "run_id": 2, "head_sha": head_sha, "conclusion": "success"}
        preview = {"workflow": writer.WORKFLOWS[2], "run_id": 3, "head_sha": head_sha, "conclusion": "success"}
        with (
            patch.object(writer, "get_remote_sha", side_effect=[head_sha, head_sha, head_sha, head_sha, head_sha]),
            patch.object(writer, "fetch_remote_branch"),
            patch.object(writer, "run_command"),
            patch.object(writer, "validate_commit_history"),
            patch.object(writer, "dispatch_workflow_and_wait", side_effect=[canonical, policy, preview]) as dispatch,
        ):
            checks, final_head = writer.run_required_checks("owner/repo", branch, BASE_SHA, 123)
        self.assertEqual(final_head, head_sha)
        self.assertEqual(len(checks), 3)
        self.assertEqual(
            dispatch.call_args_list[1].kwargs["inputs"],
            {
                "pull_request_number": "123",
                "expected_head_sha": head_sha,
                "base_sha": BASE_SHA,
            },
        )


    def test_issue_classification_rejects_unsupported_mappings_before_side_effects(self):
        for field, value in (("operation", "publish"), ("type", "unknown")):
            request = create_request()
            request[field] = value
            with (
                self.subTest(field=field),
                patch.object(writer, "gh_json") as gh_json,
                patch.object(writer, "run_command") as run_command,
            ):
                with self.assertRaisesRegex(
                    writer.RequestError,
                    "no supported operation/entity label mapping",
                ):
                    writer.set_issue_classification("owner/repo", 12, request)
                gh_json.assert_not_called()
                run_command.assert_not_called()


if __name__ == "__main__":
    unittest.main()
