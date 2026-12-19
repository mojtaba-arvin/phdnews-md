"""Tests for conservative pinned-Build SEO route dispositions."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.build_seo_route_disposition_report import (
    EXPECTED,
    RouteInventoryError,
    build_report,
    classify,
    route_path,
)


class SeoRouteDispositionTests(unittest.TestCase):
    def test_route_family_examples(self):
        cases = {
            "gatsby-site/public/page-data/index/page-data.json": "home",
            "gatsby-site/public/page-data/shared/9bbe/page-data.json": "shared_landing",
            "gatsby-site/public/page-data/shared/9bbe/article-slug/page-data.json": "article_post",
            "gatsby-site/public/page-data/status/964e/page-data.json": "discussion_status",
            "gatsby-site/public/page-data/channels/phd-test/page-data.json": "category_index",
            "gatsby-site/public/page-data/channels/phd-test/page/2/page-data.json": "category_post_pagination",
            "gatsby-site/public/page-data/channels/phd-test/topics/page/2/page-data.json": "category_topic_pagination",
            "gatsby-site/public/page-data/hashtags/sample/page-data.json": "hashtag_index",
            "gatsby-site/public/page-data/hashtags/sample/page/2/page-data.json": "hashtag_post_pagination",
            "gatsby-site/public/page-data/topics/page-data.json": "topics_archive_first_page",
            "gatsby-site/public/page-data/topics/page/2/page-data.json": "topics_archive_pagination",
            "gatsby-site/public/page-data/404/page-data.json": "not_found",
            "gatsby-site/public/page-data/offline-plugin-app-shell-fallback/page-data.json": "offline_fallback",
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                self.assertEqual(classify(path)[0], expected)

    def test_route_paths(self):
        self.assertEqual(route_path("gatsby-site/public/page-data/index/page-data.json"), "/")
        self.assertEqual(route_path("gatsby-site/public/page-data/channels/phd-test/page/2/page-data.json"), "/channels/phd-test/page/2/")

    def test_unclassified_route_fails_closed(self):
        with self.assertRaises(RouteInventoryError):
            classify("gatsby-site/public/page-data/unexpected/page-data.json")

    def test_report_covers_all_routes_conservatively(self):
        report = build_report()
        summary = report["summary"]
        self.assertEqual(summary["route_count"], 421)
        self.assertEqual(summary["classified_count"], 421)
        self.assertEqual(summary["unclassified_count"], 0)
        self.assertEqual(summary["family_counts"], dict(sorted(EXPECTED.items())))
        self.assertEqual(summary["index_count"], 0)
        self.assertEqual(summary["noindex_count"], 421)
        self.assertEqual(summary["sitemap_eligible_count"], 0)
        self.assertEqual(summary["news_sitemap_eligible_count"], 0)
        self.assertTrue(all(not item["sitemap_eligible"] for item in report["routes"]))
        self.assertTrue(all(not item["news_sitemap_eligible"] for item in report["routes"]))
        self.assertTrue(all(item["robots"].startswith("noindex") for item in report["routes"]))


    def test_pagination_routes_resolve_exact_base_taxonomy_targets(self):
        report = build_report()
        routes = [
            item for item in report["routes"]
            if item["family"] in {
                "category_post_pagination", "category_topic_pagination", "hashtag_post_pagination"
            }
        ]
        self.assertEqual(len(routes), 30)
        for item in routes:
            with self.subTest(route=item["route"]):
                if item["family"] == "hashtag_post_pagination":
                    expected = item["route"].rsplit("/page/", 1)[0] + "/"
                    self.assertTrue(expected.startswith("/hashtags/"))
                    self.assertEqual(item["canonical_target"], expected)
                    self.assertIn("base_tag_record", item["reason"])
                else:
                    if item["family"] == "category_topic_pagination":
                        expected = item["route"].split("/topics/page/", 1)[0] + "/"
                    else:
                        expected = item["route"].rsplit("/page/", 1)[0] + "/"
                    self.assertTrue(expected.startswith("/channels/"))
                    self.assertEqual(item["canonical_target"], expected)
                    self.assertIn("base_category_record", item["reason"])
                self.assertTrue(item["robots"].startswith("noindex"))
                self.assertFalse(item["sitemap_eligible"])
                self.assertFalse(item["news_sitemap_eligible"])

    def test_report_is_deterministic(self):
        first = build_report()
        second = build_report()
        self.assertEqual(first, second)
        self.assertEqual(
            [item["route"] for item in first["routes"]],
            sorted(item["route"] for item in first["routes"]),
        )

    def test_feed_families_are_explicitly_omitted(self):
        report = build_report()
        self.assertEqual(set(report["feeds"]), {"rss.xml", "rss-news.xml", "rss-topics.xml", "rss-replies.xml"})
        self.assertTrue(all(feed["status"] == "omitted" for feed in report["feeds"].values()))


if __name__ == "__main__":
    unittest.main()
