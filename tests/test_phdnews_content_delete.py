from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from jsonschema import Draft202012Validator

import scripts.phdnews_content as content
import scripts.phdnews_content_writes as writes
import scripts.phdnews_content_write_request as writer


class ContentDeleteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.records = self.root / "database" / "records"
        self.relationships = self.root / "database" / "relationships"
        self.records.mkdir(parents=True)
        self.relationships.mkdir(parents=True)
        self.patchers = [
            patch.object(content, "ROOT", self.root),
            patch.object(content, "CONTENT", self.records),
            patch.object(content, "RELATIONSHIPS", self.relationships),
        ]
        for item in self.patchers:
            item.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(lambda: [item.stop() for item in reversed(self.patchers)])

    def record(self, identity, *, name=None, parent_ids=None, references=None):
        value = {
            "id": identity,
            "type": identity.split(":", 1)[0],
            "schema_version": 1,
            "provenance": {"origin": "editorial", "recorded_at": "2026-12-22T00:00:00Z"},
            "name": name or identity,
        }
        if parent_ids is not None:
            value["parent_ids"] = parent_ids
        if references is not None:
            value["references"] = references
        return value

    def save(self, record, body=""):
        path = writes.record_path(content, record["type"], record)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content.serialize_document(record, body), encoding="utf-8")
        return path

    def args(self, record_id, path, mode, payload_path):
        return SimpleNamespace(
            id=record_id,
            expected_base_sha="a" * 40,
            expected_record_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            mode=mode,
            request_id="delete-tag-target-01",
            payload_sha256="c" * 64,
            input=str(payload_path),
        )

    def test_reference_inventory_finds_typed_generic_and_markdown_inbound_edges(self):
        target = self.record("tag:target", name="Target")
        source = self.record(
            "tag:source",
            name="Source",
            parent_ids=["tag:target"],
            references=[{"target_id": "tag:target", "target_type": "tag"}],
        )
        self.save(target)
        source_path = self.save(source, "[target](phdnews://tag/target)")
        records, errors = content.load_dataset()
        self.assertEqual(errors, [])
        inbound = writes.find_inbound_references(content, "tag:target", records)
        self.assertEqual(
            {item["field"] for item in inbound},
            {"parent_ids", "references.target_id", "markdown_body.internal_link"},
        )
        self.assertTrue(all(item["source_path"] == str(source_path.relative_to(self.root)) for item in inbound))

    def test_logical_delete_archives_and_preserves_record_body(self):
        path = self.save(self.record("tag:target", name="Target"), "Retained body.")
        payload = self.root / "approval.json"
        payload.write_text(json.dumps({}), encoding="utf-8")
        args = self.args("tag:target", path, "logical", payload)
        output = io.StringIO()
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle")), patch.object(
            writes, "validate_candidate"
        ), contextlib.redirect_stdout(output):
            writes.command_delete(args, content)
        updated, body = content.parse_document(path)
        self.assertEqual(updated["status"], "archived")
        self.assertEqual(body, "Retained body.\n")
        self.assertTrue(path.exists())
        self.assertEqual(json.loads(output.getvalue())["action"], "archived")

    def test_logical_delete_preserves_inbound_references(self):
        target_path = self.save(self.record("tag:target", name="Target"), "Retained body.")
        source_path = self.save(self.record("tag:source", name="Source", parent_ids=["tag:target"]))
        payload = self.root / "approval.json"
        payload.write_text(json.dumps({}), encoding="utf-8")
        args = self.args("tag:target", target_path, "logical", payload)
        output = io.StringIO()
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle-v2")), patch.object(
            writes, "validate_candidate"
        ), contextlib.redirect_stdout(output):
            writes.command_delete(args, content)
        archived, _ = content.parse_document(target_path)
        source_after, _ = content.parse_document(source_path)
        self.assertEqual(archived["status"], "archived")
        self.assertEqual(source_after["parent_ids"], ["tag:target"])

    def test_logical_delete_supports_every_configured_record_and_relationship_family(self):
        families = []
        for kind in writes.RECORD_FOLDERS:
            prefix = writes.ID_PREFIXES.get(kind, kind)
            families.append({
                "id": f"{prefix}:archive-{kind.replace('_', '-')}",
                "type": kind,
                "schema_version": 1,
                "provenance": {"origin": "editorial", "recorded_at": "2026-12-22T00:00:00Z"},
                "name": f"Archive test {kind}",
            })
        for relationship_type, (from_type, to_type) in writes.RELATIONSHIP_ENDPOINTS.items():
            target_type = to_type or "article"
            families.append({
                "id": f"relationship:archive-{relationship_type.replace('_', '-')}",
                "type": "relationship",
                "schema_version": 1,
                "provenance": {"origin": "editorial", "recorded_at": "2026-12-22T00:00:00Z"},
                "relationship_type": relationship_type,
                "from": {"type": from_type, "id": f"{writes.ID_PREFIXES.get(from_type, from_type)}:from"},
                "to": {"type": target_type, "id": f"{writes.ID_PREFIXES.get(target_type, target_type)}:to"},
            })
        for record in families:
            with self.subTest(record_type=record["type"], record_id=record["id"]):
                path = writes.record_path(content, record["type"], record)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content.serialize_document(record, "Retained body."), encoding="utf-8")
                payload = self.root / "approval.json"
                payload.write_text(json.dumps({}), encoding="utf-8")
                args = self.args(record["id"], path, "logical", payload)
                records = {record["id"]: (record, path, "Retained body.")}
                output = io.StringIO()
                with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle-v2")), patch.object(
                    writes, "validate_candidate"
                ), patch.object(content, "load_dataset", return_value=(records, [])), contextlib.redirect_stdout(output):
                    writes.command_delete(args, content)
                archived, body = content.parse_document(path)
                self.assertEqual(archived["status"], "archived")
                self.assertEqual(body, "Retained body.\n")
                self.assertEqual(json.loads(output.getvalue())["action"], "archived")

    def test_stale_record_digest_is_rejected_without_mutation(self):
        path = self.save(self.record("tag:target", name="Target"))
        payload = self.root / "approval.json"
        payload.write_text(json.dumps({}), encoding="utf-8")
        args = self.args("tag:target", path, "logical", payload)
        args.expected_record_sha256 = "0" * 64
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle")):
            with self.assertRaisesRegex(content.ContentError, "stale record"):
                writes.command_delete(args, content)
        self.assertTrue(path.exists())

    def test_physical_delete_requires_separate_owner_approval(self):
        path = self.save(self.record("tag:target", name="Target"))
        payload = self.root / "approval.json"
        payload.write_text(json.dumps({}), encoding="utf-8")
        args = self.args("tag:target", path, "physical", payload)
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle")), patch.dict(
            os.environ, {"GITHUB_REPOSITORY_OWNER_ID": "6056661"}
        ):
            with self.assertRaisesRegex(content.ContentError, "separate owner-authored"):
                writes.command_delete(args, content)
        self.assertTrue(path.exists())

    def test_physical_delete_fails_closed_when_any_inbound_reference_exists(self):
        path = self.save(self.record("tag:target", name="Target"))
        self.save(self.record("tag:source", name="Source", parent_ids=["tag:target"]))
        payload = self.root / "approval.json"
        payload.write_text(json.dumps({"approval": {
            "confirm_physical_delete": True,
            "approval_comment_id": "123",
            "approved_by_id": "6056661",
            "request_id": "delete-tag-target-01",
            "payload_sha256": "c" * 64,
            "expected_base_sha": "a" * 40,
        }}), encoding="utf-8")
        args = self.args("tag:target", path, "physical", payload)
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle")), patch.dict(
            os.environ, {"GITHUB_REPOSITORY_OWNER_ID": "6056661"}
        ):
            with self.assertRaisesRegex(content.ContentError, "inbound references"):
                writes.command_delete(args, content)
        self.assertTrue(path.exists())

    def test_physical_delete_blocks_typed_relationship_endpoint_references(self):
        target = self.record("icon:target", name="Target icon")
        source = self.record("icon_map:source", name="Source map")
        relationship = {
            "id": "relationship:edge",
            "type": "relationship",
            "schema_version": 1,
            "provenance": {"origin": "editorial", "recorded_at": "2026-12-22T00:00:00Z"},
            "relationship_type": "maps_icon",
            "from": {"type": "icon_map", "id": "icon_map:source"},
            "to": {"type": "icon", "id": "icon:target"},
        }
        target_path = self.save(target)
        source_path = self.save(source)
        relationship_path = self.save(relationship)
        records = {
            "icon:target": (target, target_path, ""),
            "icon_map:source": (source, source_path, ""),
            "relationship:edge": (relationship, relationship_path, ""),
        }
        payload = self.root / "approval.json"
        payload.write_text(json.dumps({"approval": {
            "confirm_physical_delete": True,
            "approval_comment_id": "123",
            "approved_by_id": "6056661",
            "request_id": "delete-tag-target-01",
            "payload_sha256": "c" * 64,
            "expected_base_sha": "a" * 40,
        }}), encoding="utf-8")
        args = self.args("icon:target", target_path, "physical", payload)
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle-v2")), patch.dict(
            os.environ, {"GITHUB_REPOSITORY_OWNER_ID": "6056661"}
        ), patch.object(content, "load_dataset", return_value=(records, [])):
            with self.assertRaisesRegex(content.ContentError, "inbound references"):
                writes.command_delete(args, content)
        self.assertTrue(target_path.exists())

    def test_physical_delete_rejects_mismatched_approval_digest(self):
        path = self.save(self.record("tag:target", name="Target"))
        payload = self.root / "approval.json"
        payload.write_text(json.dumps({"approval": {
            "confirm_physical_delete": True,
            "approval_comment_id": "123",
            "approved_by_id": "6056661",
            "request_id": "delete-tag-target-01",
            "payload_sha256": "d" * 64,
            "expected_base_sha": "a" * 40,
        }}), encoding="utf-8")
        args = self.args("tag:target", path, "physical", payload)
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle")), patch.dict(
            os.environ, {"GITHUB_REPOSITORY_OWNER_ID": "6056661"}
        ):
            with self.assertRaisesRegex(content.ContentError, "separate owner-authored"):
                writes.command_delete(args, content)
        self.assertTrue(path.exists())

    def test_physical_delete_removes_only_unreferenced_record_after_approval(self):
        path = self.save(self.record("tag:target", name="Target"))
        payload = self.root / "approval.json"
        payload.write_text(json.dumps({"approval": {
            "confirm_physical_delete": True,
            "approval_comment_id": "123",
            "approved_by_id": "6056661",
            "request_id": "delete-tag-target-01",
            "payload_sha256": "c" * 64,
            "expected_base_sha": "a" * 40,
        }}), encoding="utf-8")
        args = self.args("tag:target", path, "physical", payload)
        output = io.StringIO()
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle")), patch.dict(
            os.environ, {"GITHUB_REPOSITORY_OWNER_ID": "6056661"}
        ), contextlib.redirect_stdout(output):
            writes.command_delete(args, content)
        self.assertFalse(path.exists())
        result = json.loads(output.getvalue())
        self.assertEqual(result["action"], "deleted")
        self.assertEqual(result["inbound_references"], 0)

    def test_delete_request_and_approval_contracts_are_versioned_and_strict(self):
        request = {
            "request_id": "delete-tag-target-01",
            "operation": "delete",
            "expected_base_sha": "a" * 40,
            "type": "tag",
            "id": "tag:target",
            "delete_mode": "physical",
            "expected_record_sha256": "b" * 64,
            "reason": "The duplicate record is no longer referenced.",
        }
        parsed = writer.parse_request_comment("content-delete:v1\n" + json.dumps(request))
        self.assertEqual(parsed, request)
        approval_schema = writer.load_request_schema(
            writer.ROOT / "schemas" / "phdnews" / "content-delete-approval-v1.schema.json"
        )
        approval = {
            "request_id": request["request_id"],
            "payload_sha256": writer.canonical_payload_sha256(request),
            "expected_base_sha": request["expected_base_sha"],
            "confirm_physical_delete": True,
        }
        self.assertEqual(list(Draft202012Validator(approval_schema).iter_errors(approval)), [])
        self.assertFalse(writer.authorized_issue_comment({
            "repository": {"owner": {"id": 1}},
            "issue": {"state": "open"},
            "comment": {"user": {"id": 2}, "body": "content-delete-approval:v1\n{}"},
        }))


    def test_generic_references_require_matching_target_type(self):
        target = self.record("tag:target", name="Target")
        source = self.record(
            "tag:source",
            name="Source",
            references=[{"target_id": "tag:target", "target_type": "article"}],
        )
        target_path = self.save(target)
        source_path = self.save(source)
        records = {
            "tag:target": (target, target_path, ""),
            "tag:source": (source, source_path, ""),
        }
        errors = content.validate_references(source, records, source_path)
        self.assertTrue(any("has type tag, expected article" in error for error in errors))

    def test_physical_delete_blocks_a_reference_cycle(self):
        target = self.record(
            "tag:target",
            name="Target",
            references=[{"target_id": "tag:source", "target_type": "tag"}],
        )
        source = self.record(
            "tag:source",
            name="Source",
            references=[{"target_id": "tag:target", "target_type": "tag"}],
        )
        path = self.save(target)
        self.save(source)
        payload = self.root / "approval.json"
        payload.write_text(json.dumps({"approval": {
            "confirm_physical_delete": True,
            "approval_comment_id": "123",
            "approved_by_id": "6056661",
            "request_id": "delete-tag-target-01",
            "payload_sha256": "c" * 64,
            "expected_base_sha": "a" * 40,
        }}), encoding="utf-8")
        args = self.args("tag:target", path, "physical", payload)
        with patch.object(writes, "verify_write_context", return_value=("a" * 40, "feat/issue-326-safe-delete-lifecycle")), patch.dict(
            os.environ, {"GITHUB_REPOSITORY_OWNER_ID": "6056661"}
        ):
            with self.assertRaisesRegex(content.ContentError, "inbound references"):
                writes.command_delete(args, content)
        self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()
