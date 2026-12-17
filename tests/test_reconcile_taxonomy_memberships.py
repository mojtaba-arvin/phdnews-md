from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from reconcile_taxonomy_memberships import build_indexes, build_uri_index, normalize_uri, reconcile_edges


class TaxonomyMembershipReconciliationTests(unittest.TestCase):
    def record(self, stable_id, kind, uri, aliases=None):
        return {"id": stable_id, "type": kind, "uri_locator": uri, "aliases": aliases or [], "path": f"{kind}/{stable_id}.md"}

    def edge(self, **overrides):
        row = {
            "from_type": "article", "from_key": "38f1", "relation": "tag_reference",
            "to_type": "hashtag", "to_key": "/hashtags/%d8%a2%d8%b2%d9%85%d9%88%d9%86/",
            "to_key_kind": "uri_locator", "observations": "2",
            "source_payload_paths_json": "[\"page-data.json\"]", "evidence_path": "result.data.pq.posts[].tags.nodes[].uri",
        }
        row.update(overrides)
        return row

    def test_percent_encoded_uri_matches_unicode_draft_locator(self):
        self.assertEqual(normalize_uri("/hashtags/%d8%a2%d8%b2%d9%85%d9%88%d9%86/"),
                         "/hashtags/آزمون/")
        edges, summary = reconcile_edges([self.edge()], [self.record("tag:one", "tag", "/hashtags/آزمون/")])
        self.assertEqual(edges[0]["disposition"], "resolved")
        self.assertEqual(edges[0]["taxonomy_record_id"], "tag:one")
        self.assertEqual(summary["dispositions"]["resolved"], 1)

    def test_wrong_taxonomy_type_is_not_resolved(self):
        edges, summary = reconcile_edges([self.edge()], [self.record("category:one", "category", "/hashtags/آزمون/")])
        self.assertEqual(edges[0]["disposition"], "unresolved")
        self.assertEqual(summary["dispositions"]["wrong_type"], 1)

    def test_duplicate_uri_candidates_are_ambiguous(self):
        records = [self.record("tag:one", "tag", "/hashtags/آزمون/"),
                   self.record("tag:two", "tag", "/hashtags/آزمون/")]
        edges, summary = reconcile_edges([self.edge()], records)
        self.assertEqual(edges[0]["disposition"], "ambiguous")
        self.assertEqual(summary["dispositions"]["ambiguous"], 1)

    def test_aliases_are_indexed_without_name_based_matching(self):
        index = build_uri_index([self.record("tag:one", "tag", "/hashtags/primary/", ["/hashtags/old/"])])
        self.assertEqual(index[normalize_uri("/hashtags/old/")][0]["id"], "tag:one")

    def test_missing_locator_is_unavailable(self):
        edges, _ = reconcile_edges([self.edge(to_key="", to_key_kind="")], [])
        self.assertEqual(edges[0]["disposition"], "unavailable")

    def test_forward_and_reverse_indexes_are_deterministic(self):
        records = [self.record("tag:one", "tag", "/hashtags/آزمون/")]
        edges, _ = reconcile_edges([self.edge()], records)
        forward, reverse = build_indexes(edges)
        self.assertEqual(list(forward), ["tag:one"])
        self.assertEqual(list(reverse), ["article:38f1"])
        self.assertEqual(forward["tag:one"][0]["edge_id"], reverse["article:38f1"][0]["edge_id"])


if __name__ == "__main__":
    unittest.main()
