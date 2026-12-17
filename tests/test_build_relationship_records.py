from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from generate_build_relationship_records import build_indexes, build_relationship_records, validate_integrity


class BuildRelationshipRecordTests(unittest.TestCase):
    def registry(self):
        return {
            ("article", "a"): {"id": "article:a", "type": "article"},
            ("discussion_entry", "d1"): {"id": "discussion_entry:d1", "type": "discussion_entry"},
            ("discussion_entry", "d2"): {"id": "discussion_entry:d2", "type": "discussion_entry"},
            ("tag", "tag:one"): {"id": "tag:one", "type": "tag"},
            ("source_record", "964e"): {"id": "source_record:wp-post-964e", "type": "source_record"},
        }

    def row(self, **overrides):
        row = {"from_type":"discussion_entry","from_key":"d2","relation":"commented_on",
               "to_type":"article","to_key":"964e","to_key_kind":"permalink_key",
               "observations":"1","source_payload_paths_json":"[\"status/d2/page-data.json\"]",
               "evidence_paths_json":"[\"result.data.status.co.node.pk\"]","route_roles":"discussion_status"}
        row.update(overrides)
        return row

    def test_partial_endpoint_is_preserved_as_exception(self):
        records, exceptions, duplicates = build_relationship_records(
            [self.row(relation="tag_reference",to_type="hashtag",to_key="/hashtags/missing/",to_key_kind="uri_locator")],
            self.registry(), {})
        self.assertEqual(records, [])
        self.assertEqual(len(exceptions), 1)
        self.assertEqual(exceptions[0]["disposition"], "unresolved")
        self.assertEqual(duplicates, [])

    def test_forward_reverse_and_adjacency_indexes_agree(self):
        records, exceptions, _ = build_relationship_records([self.row()], self.registry(), {})
        self.assertEqual(len(exceptions), 0)
        forward, reverse, adjacency = build_indexes(records)
        rid = records[0]["id"]
        self.assertEqual(forward["discussion_entry:d2"], [rid])
        self.assertEqual(reverse["source_record:wp-post-964e"], [rid])
        self.assertIn(rid, adjacency["discussion_entry:d2"]["outgoing"])

    def test_parent_cycle_is_rejected(self):
        registry = self.registry()
        rows = [
            self.row(from_key="d1",relation="parent",to_type="discussion_entry",to_key="d2"),
            self.row(from_key="d2",relation="parent",to_type="discussion_entry",to_key="d1"),
            self.row(from_key="d1",relation="thread_root",to_type="discussion_entry",to_key="d1"),
            self.row(from_key="d2",relation="thread_root",to_type="discussion_entry",to_key="d1"),
        ]
        records, exceptions, _ = build_relationship_records(rows, registry, {})
        errors = validate_integrity(records, registry)
        self.assertTrue(any("parent cycle" in error for error in errors))

    def test_parent_and_thread_root_consistency_is_enforced(self):
        registry = self.registry()
        rows = [
            self.row(from_key="d1",relation="thread_root",to_type="discussion_entry",to_key="d1"),
            self.row(from_key="d2",relation="thread_root",to_type="discussion_entry",to_key="d2"),
            self.row(from_key="d2",relation="parent",to_type="discussion_entry",to_key="d1"),
        ]
        records, _, _ = build_relationship_records(rows, registry, {})
        errors = validate_integrity(records, registry)
        self.assertTrue(any("parent/thread_root inconsistency" in error for error in errors))

    def test_wrong_type_endpoint_is_rejected(self):
        registry = self.registry()
        records, _, _ = build_relationship_records([self.row()], registry, {})
        records[0]["to"]["type"] = "article"
        errors = validate_integrity(records, registry)
        self.assertTrue(any("wrong-type endpoint prefix" in error for error in errors))

    def test_parent_cardinality_rejects_multiple_parents(self):
        registry = self.registry()
        rows = [
            self.row(from_key="d2",relation="parent",to_type="discussion_entry",to_key="d1"),
            self.row(from_key="d2",relation="parent",to_type="discussion_entry",to_key="d2"),
        ]
        records, _, _ = build_relationship_records(rows, registry, {})
        errors = validate_integrity(records, registry)
        self.assertTrue(any("parent cardinality" in error for error in errors))



    def test_missing_discussion_relationship_cardinality_is_rejected(self):
        registry = self.registry()
        records, _, _ = build_relationship_records([], registry, {})
        errors = validate_integrity(records, registry)
        self.assertTrue(any("commented_on cardinality" in error for error in errors))
        self.assertTrue(any("thread_root cardinality" in error for error in errors))

if __name__ == "__main__":
    unittest.main()
