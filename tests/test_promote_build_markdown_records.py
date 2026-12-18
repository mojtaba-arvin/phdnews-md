from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import promote_build_markdown_records as promotion

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from promote_build_markdown_records import (
    author_id_from_uri,
    build_relationships,
    build_taxonomy_membership_indexes,
    markdown_document,
    normalize_uri,
    parse_frontmatter,
)


class CanonicalMarkdownPromotionTests(unittest.TestCase):
    def test_author_id_is_deterministic_and_uri_based(self):
        uri = "https://phdnews.ir/#/schema/person/f0b32410b095226c884700ebe0e738ac"
        self.assertEqual(author_id_from_uri(uri), author_id_from_uri(uri))
        self.assertNotEqual(author_id_from_uri(uri), author_id_from_uri(uri + "/other"))
        self.assertTrue(author_id_from_uri(uri).startswith("author:jsonld-"))

    def test_author_identity_rejects_non_uri_values(self):
        with self.assertRaises(ValueError):
            author_id_from_uri("Mojtaba")

    def test_uri_normalization_resolves_encoded_unicode(self):
        self.assertEqual(
            normalize_uri("/hashtags/%d8%a2%d8%b2%d9%85%d9%88%d9%86/"),
            "/hashtags/آزمون/",
        )

    def test_json_frontmatter_round_trips_as_yaml_12(self):
        expected = {"id": "tag:one", "type": "tag", "name": "آزمون"}
        rendered = markdown_document(expected, "body")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.md"
            path.write_text(rendered, encoding="utf-8")
            actual, body = parse_frontmatter(path)
        self.assertEqual(actual, expected)
        self.assertEqual(body, "body")

    def test_empty_markdown_body_has_no_trailing_blank_line(self):
        rendered = markdown_document({"id": "source_record:empty", "type": "source_record"})
        self.assertTrue(rendered.endswith("\n"))
        self.assertFalse(rendered.endswith("\n\n"))

    def test_main_refuses_incomplete_promotion_before_writing_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report = {"integrity": {"success": False}, "outputs": {"file_count": 1}}
            argv = [
                "promote_build_markdown_records",
                "--input-dir", str(root / "inputs"),
                "--taxonomy-root", str(root / "taxonomies"),
                "--output-root", str(root),
            ]
            with patch.object(sys, "argv", argv), patch.object(
                promotion, "promote", return_value=({"content/partial.md": "invalid"}, report)
            ), redirect_stdout(StringIO()):
                self.assertEqual(promotion.main(), 1)
            self.assertFalse((root / "content/partial.md").exists())

    def test_relationship_ledgers_merge_same_typed_edge_once(self):
        article_ids = {"a1": "article:a1"}
        discussion_ids = {}
        taxonomy_uri = {"/channels/one/": {"id": "category:one", "type": "category"}}
        membership = [{
            "from_type": "category", "from_key": "/channels/one/", "relation": "has_article",
            "to_type": "article", "to_key": "a1", "to_key_kind": "permalink_key",
            "observations": "3", "source_payload_paths_json": '["category.json"]',
        }]
        build = [{
            "from_type": "category", "from_key": "/channels/one/", "relation": "has_article",
            "to_type": "article", "to_key": "a1", "to_key_kind": "permalink_key",
            "observations": "2", "source_payload_paths_json": '["article.json"]',
            "evidence_paths_json": '["result.data.posts"]',
        }]
        records, exceptions = build_relationships(build, membership, article_ids, discussion_ids, taxonomy_uri)
        self.assertEqual(exceptions, [])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["from"], {"id": "category:one", "type": "category"})
        self.assertEqual(records[0]["to"], {"id": "article:a1", "type": "article"})
        self.assertEqual(records[0]["relationship_metadata"]["observation_counts_by_ledger"], {
            "build_relationship_ledger": 2,
            "taxonomy_membership_ledger": 3,
        })

    def test_taxonomy_membership_indexes_include_topic_and_reply_edges(self):
        relationships = [
            {"relationship_type": relation, "from": {"id": source}, "to": {"id": target}}
            for relation, source, target in (
                ("has_article", "category:c1", "article:a1"),
                ("tag_reference", "article:a1", "tag:t1"),
                ("has_topic", "tag:t1", "discussion_entry:d1"),
                ("has_reply", "tag:t1", "discussion_entry:d2"),
                ("commented_on", "discussion_entry:d1", "source_record:s1"),
            )
        ]
        forward, reverse = build_taxonomy_membership_indexes(relationships)
        self.assertEqual(forward, {
            "article:a1": ["tag:t1"],
            "category:c1": ["article:a1"],
            "tag:t1": ["discussion_entry:d1", "discussion_entry:d2"],
        })
        self.assertEqual(reverse, {
            "article:a1": ["category:c1"],
            "discussion_entry:d1": ["tag:t1"],
            "discussion_entry:d2": ["tag:t1"],
            "tag:t1": ["article:a1"],
        })

    def test_unresolved_endpoint_is_preserved_as_exception(self):
        records, exceptions = build_relationships(
            [],
            [{
                "from_type": "category", "from_key": "/channels/missing/", "relation": "has_article",
                "to_type": "article", "to_key": "missing", "to_key_kind": "permalink_key",
                "observations": "1", "source_payload_paths_json": '["missing.json"]',
            }],
            {}, {}, {},
        )
        self.assertEqual(records, [])
        self.assertEqual(len(exceptions), 1)
        self.assertEqual(exceptions[0]["disposition"], "unresolved")


if __name__ == "__main__":
    unittest.main()
