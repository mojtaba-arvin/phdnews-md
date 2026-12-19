"""Tests for source-backed per-route SEO metadata dispositions."""
from __future__ import annotations

import hashlib
import unittest

from scripts.build_seo_discovery_artifacts import load_canonical_records
from scripts.build_seo_route_disposition_report import build_report
from scripts.build_seo_route_metadata import build_route_metadata


class SeoRouteMetadataTests(unittest.TestCase):
    def setUp(self):
        self.report = build_report()
        self.records, _ = load_canonical_records(__import__("pathlib").Path(__file__).resolve().parents[1])
        self.digest = hashlib.sha256(b"pinned route report").hexdigest()

    def test_every_pinned_route_has_a_deterministic_metadata_disposition(self):
        first = build_route_metadata(self.report, self.records, self.digest)
        second = build_route_metadata(self.report, self.records, self.digest)
        self.assertEqual(first, second)
        self.assertEqual(first["summary"]["route_count"], 421)
        self.assertEqual(first["summary"]["indexable_count"], 0)
        self.assertEqual(first["summary"]["sitemap_eligible_count"], 0)
        self.assertEqual(first["summary"]["news_sitemap_eligible_count"], 0)
        self.assertEqual(len(first["routes"]), 421)

    def test_article_metadata_is_source_backed_but_not_published(self):
        report = build_route_metadata(self.report, self.records, self.digest)
        articles = [item for item in report["routes"] if item["family"] == "article_post"]
        self.assertEqual(len(articles), 33)
        self.assertTrue(all(item["source_record_id"].startswith("article:") for item in articles))
        self.assertTrue(all(item["title"] for item in articles))
        self.assertTrue(all(item["description"] for item in articles))
        self.assertTrue(all(item["canonical_url"] is None for item in articles))
        self.assertTrue(all(item["canonical_url_candidate"] for item in articles))
        self.assertTrue(all(item["robots"].startswith("noindex") for item in articles))

    def test_taxonomy_metadata_uses_exact_uri_locator_only(self):
        report = build_route_metadata(self.report, self.records, self.digest)
        categories = [item for item in report["routes"] if item["family"] == "category_index"]
        self.assertEqual(len(categories), 13)
        self.assertTrue(all(item["source_record_id"].startswith("category:") for item in categories))
        self.assertTrue(all(item["title"] for item in categories))
        self.assertTrue(all(item["canonical_url"] is None for item in categories))

    def test_routes_without_exact_metadata_keep_nulls(self):
        report = build_route_metadata(self.report, self.records, self.digest)
        home = next(item for item in report["routes"] if item["route"] == "/")
        self.assertEqual(home["metadata_disposition"], "unavailable")
        self.assertIsNone(home["title"])
        self.assertIsNone(home["description"])
        self.assertIsNone(home["canonical_url"])


if __name__ == "__main__":
    unittest.main()
