from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

import scripts.phdnews_content as content


class CanonicalSearchTests(unittest.TestCase):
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
        for patcher in self.patchers:
            patcher.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(lambda: [patcher.stop() for patcher in reversed(self.patchers)])

    def add_record(self, root, filename, record, body=""):
        path = root / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content.serialize_document(record, body), encoding="utf-8")
        return path

    def search(self, query, record_type=None, page=1, page_size=50):
        output = StringIO()
        args = Namespace(query=query, type=record_type, page=page, page_size=page_size)
        with redirect_stdout(output):
            content.command_search(args)
        return json.loads(output.getvalue())

    def test_search_is_case_insensitive_across_frontmatter_and_markdown_body(self):
        self.add_record(self.records, "articles/one.md", {
            "id": "article:one", "type": "article", "title": "Research Notes",
            "status": "draft", "provenance": {"origin": "editorial"},
        }, "A deterministic Searchable phrase in the body.")
        result = self.search("DETERMINISTIC searchable")
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["results"][0]["id"], "article:one")
        self.assertEqual(result["results"][0]["title"], "Research Notes")

    def test_search_includes_typed_relationship_endpoints_and_type_filter(self):
        self.add_record(self.records, "articles/one.md", {
            "id": "article:one", "type": "article", "title": "Topic article",
            "provenance": {"origin": "editorial"},
        })
        self.add_record(self.relationships, "taxonomy/edge.md", {
            "id": "relationship:edge", "type": "relationship",
            "relation": "has_topic",
            "from": {"id": "article:one", "type": "article"},
            "to": {"id": "topic:research", "type": "topic"},
            "provenance": {"origin": "editorial"},
        })
        all_matches = self.search("topic:research")
        self.assertEqual([item["id"] for item in all_matches["results"]], ["relationship:edge"])
        articles_only = self.search("topic:research", record_type="article")
        self.assertEqual(articles_only["total"], 0)

    def test_search_order_and_pagination_are_stable_by_canonical_id(self):
        for identity in ("article:zulu", "article:alpha", "article:middle"):
            self.add_record(self.records, f"articles/{identity.split(':')[1]}.md", {
                "id": identity, "type": "article", "title": "Shared term",
                "provenance": {"origin": "editorial"},
            })
        first = self.search("shared term", page=1, page_size=2)
        second = self.search("shared term", page=2, page_size=2)
        self.assertEqual([item["id"] for item in first["results"]],
                         ["article:alpha", "article:middle"])
        self.assertEqual([item["id"] for item in second["results"]], ["article:zulu"])
        self.assertEqual(first["total"], 3)
        self.assertEqual(first["total_pages"], 2)

    def test_empty_query_and_invalid_pagination_fail_closed(self):
        with self.assertRaisesRegex(content.ContentError, "query cannot be empty"):
            self.search("   ")
        with self.assertRaisesRegex(content.ContentError, "page must be at least 1"):
            self.search("anything", page=0)
        with self.assertRaisesRegex(content.ContentError, "page size must be between 1 and 100"):
            self.search("anything", page_size=101)


if __name__ == "__main__":
    unittest.main()
