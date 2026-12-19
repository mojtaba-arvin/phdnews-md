"""Tests for source-backed per-route SEO metadata dispositions."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

from scripts.build_seo_discovery_artifacts import load_canonical_records
from scripts.build_seo_route_disposition_report import build_report
from scripts.build_seo_route_metadata import (
    build_route_metadata,
    canonical_urls_equivalent,
    load_article_route_metadata_snapshots,
)


class SeoRouteMetadataTests(unittest.TestCase):
    def setUp(self):
        self.report = build_report()
        self.records, _ = load_canonical_records(Path(__file__).resolve().parents[1])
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

    def test_taxonomy_social_and_structured_data_use_exact_canonical_record(self):
        category = next(
            record for record in self.records.values()
            if record.get("type") == "category"
            and record.get("uri_locator") == "/channels/azad-university-phdtest/"
        )
        category["seo"]["canonical_url"] = "https://phdnews.ir/channels/azad-university-phdtest/"
        category["seo"]["open_graph"] = {
            "title": "Source-backed OG title",
            "description": "Source-backed OG description",
            "image_url_candidate": "https://phdnews.ir/media/category.jpg",
        }
        category["seo"]["twitter"] = {
            "title": "Source-backed Twitter title",
            "description": "Source-backed Twitter description",
        }
        category["seo"]["schema_raw"] = '{"@context":"https://schema.org","@type":"CollectionPage"}'

        report = build_route_metadata(self.report, self.records, self.digest)
        route = next(
            item for item in report["routes"]
            if item["route"] == "/channels/azad-university-phdtest/"
        )

        self.assertEqual(route["canonical_url_candidate"], "https://phdnews.ir/channels/azad-university-phdtest/")
        self.assertIsNone(route["canonical_url"])
        self.assertEqual(route["open_graph"]["title"], "Source-backed OG title")
        self.assertEqual(route["twitter"]["description"], "Source-backed Twitter description")
        self.assertEqual(route["structured_data"]["@type"], "CollectionPage")
        self.assertTrue(route["robots"].startswith("noindex"))
        self.assertFalse(route["sitemap_eligible"])


    def test_pagination_inherits_exact_base_taxonomy_metadata_without_indexing(self):
        report = build_route_metadata(self.report, self.records, self.digest)
        by_route = {item["route"]: item for item in report["routes"]}
        pagination = [
            item for item in report["routes"]
            if item["family"] in {
                "category_post_pagination", "category_topic_pagination", "hashtag_post_pagination"
            }
        ]
        self.assertEqual(len(pagination), 30)
        for item in pagination:
            with self.subTest(route=item["route"]):
                inheritance = item["metadata_inheritance"]
                self.assertEqual(inheritance["type"], "exact_base_taxonomy_record")
                base = by_route[inheritance["source_route"]]
                self.assertEqual(item["source_record_id"], base["source_record_id"])
                self.assertEqual(inheritance["source_record_id"], base["source_record_id"])
                self.assertEqual(item["title"], base["title"])
                self.assertEqual(item["description"], base["description"])
                self.assertEqual(item["canonical_url_candidate"], base["canonical_url_candidate"])
                self.assertEqual(item["open_graph"], base["open_graph"])
                self.assertEqual(item["twitter"], base["twitter"])
                self.assertEqual(item["structured_data"], base["structured_data"])
                self.assertIsNone(item["canonical_url"])
                self.assertTrue(item["robots"].startswith("noindex"))
                self.assertFalse(item["sitemap_eligible"])
                self.assertFalse(item["news_sitemap_eligible"])


    def test_shared_landing_inherits_exact_article_record_without_indexing(self):
        report = build_route_metadata(self.report, self.records, self.digest)
        routes = {item["route"]: item for item in report["routes"]}
        shared = [item for item in report["routes"] if item["family"] == "shared_landing"]
        articles = [item for item in report["routes"] if item["family"] == "article_post"]
        snapshots, build_commit = load_article_route_metadata_snapshots(
            __import__("pathlib").Path(__file__).resolve().parents[1]
        )
        self.assertEqual(len(shared), 33)
        self.assertEqual(len(articles), 33)
        self.assertEqual(build_commit, self.report["source"]["build_commit"])
        self.assertEqual(len(snapshots), 66)
        for item in shared:
            with self.subTest(route=item["route"]):
                snapshot = snapshots[item["route"]]
                record = self.records[snapshot["post_id"]]
                article = next(x for x in articles if x["source_record_id"] == snapshot["post_id"])
                inheritance = item["metadata_inheritance"]
                self.assertEqual(item["source_record_id"], snapshot["post_id"])
                self.assertEqual(snapshot["post_uri"], record["route"])
                self.assertEqual(inheritance["type"], "exact_article_record")
                self.assertEqual(inheritance["source_route"], record["route"])
                self.assertEqual(inheritance["source_record_id"], record["id"])
                for field in ("title", "description", "canonical_url_candidate", "open_graph", "twitter", "structured_data"):
                    self.assertEqual(item[field], article[field])
                self.assertIsNone(item["canonical_url"])
                self.assertTrue(item["robots"].startswith("noindex"))
                self.assertFalse(item["sitemap_eligible"])
                self.assertFalse(item["news_sitemap_eligible"])

    def test_canonical_url_candidates_compare_by_components_and_decoded_path_segments(self):
        self.assertTrue(canonical_urls_equivalent(
            "https://phdnews.ir/shared/01e9/عنوان-خبر/",
            "https://phdnews.ir/shared/01e9/%D8%B9%D9%86%D9%88%D8%A7%D9%86-%D8%AE%D8%A8%D8%B1/",
        ))
        self.assertFalse(canonical_urls_equivalent(
            "https://phdnews.ir/shared/01e9/article/",
            "https://other.example/shared/01e9/article/",
        ))

    def test_article_route_comparison_preserves_semantic_url_normalizations(self):
        root = Path(__file__).resolve().parents[1]
        comparison = json.loads(
            (root / "migration/reports/seo-legacy-build-route-comparison.json").read_text(encoding="utf-8")
        )
        article_routes = [
            item for item in comparison["routes"]
            if item["family"] in {"article_post", "shared_landing"}
        ]
        self.assertEqual(len(article_routes), 66)
        self.assertEqual(comparison["summary"]["exact_metadata_match_count"], 421)
        self.assertEqual(comparison["summary"]["metadata_difference_count"], 0)
        self.assertTrue(all(not item["difference_fields"] for item in article_routes))
        normalized = [
            item for item in article_routes
            if "canonical_url_candidate" in item.get("normalizations", {})
        ]
        self.assertEqual(len(normalized), 62)
        self.assertTrue(all(
            item["normalizations"]["canonical_url_candidate"]["rule"]
            == "same_scheme_authority_and_decoded_path_segments"
            for item in normalized
        ))
        shared = [item for item in article_routes if item["family"] == "shared_landing"]
        self.assertEqual(len(shared), 33)
        self.assertTrue(all(
            item["current_metadata_inheritance"]["type"] == "exact_article_record"
            and item["current_robots"].startswith("noindex")
            and not item["current_sitemap_eligible"]
            and not item["current_news_sitemap_eligible"]
            for item in shared
        ))

    def test_routes_without_exact_metadata_keep_nulls(self):
        report = build_route_metadata(self.report, self.records, self.digest)
        home = next(item for item in report["routes"] if item["route"] == "/")
        self.assertEqual(home["metadata_disposition"], "unavailable")
        self.assertIsNone(home["title"])
        self.assertIsNone(home["description"])
        self.assertIsNone(home["canonical_url"])


if __name__ == "__main__":
    unittest.main()
