"""Tests for deterministic sitemap and RSS-disposition artifacts."""
from __future__ import annotations

import json
import unittest
import xml.etree.ElementTree as ET

from scripts.build_seo_discovery_artifacts import (
    DiscoveryArtifactError,
    SITEMAP_NS,
    NEWS_NS,
    build_artifacts,
)
from scripts.build_seo_route_disposition_report import build_report


class SeoDiscoveryArtifactTests(unittest.TestCase):
    def setUp(self):
        self.report = build_report()
        self.records = {}
        self.site_name = "پی اچ دی نیوز"
        self.report_sha = "a" * 64

    def test_current_inventory_emits_valid_empty_sitemaps_and_feed_exceptions(self):
        artifacts = build_artifacts(self.report, self.records, self.site_name, self.report_sha)
        sitemap = ET.fromstring(artifacts["sitemap.xml"])
        news = ET.fromstring(artifacts["news-sitemap.xml"])
        self.assertEqual(sitemap.tag, f"{{{SITEMAP_NS}}}urlset")
        self.assertEqual(news.tag, f"{{{SITEMAP_NS}}}urlset")
        self.assertEqual(list(sitemap), [])
        self.assertEqual(list(news), [])
        feeds = json.loads(artifacts["feed-disposition.json"])
        self.assertEqual(set(feeds["feeds"]), {"rss.xml", "rss-news.xml", "rss-topics.xml", "rss-replies.xml"})
        self.assertTrue(all(item["status"] == "omitted" for item in feeds["feeds"].values()))
        manifest = json.loads(artifacts["manifest.json"])
        self.assertEqual(manifest["route_count"], 421)
        self.assertEqual(manifest["sitemap_url_count"], 0)
        self.assertEqual(manifest["news_sitemap_url_count"], 0)
        self.assertEqual(manifest["rss_files_emitted"], [])

    def test_outputs_are_deterministic(self):
        first = build_artifacts(self.report, self.records, self.site_name, self.report_sha)
        second = build_artifacts(self.report, self.records, self.site_name, self.report_sha)
        self.assertEqual(first, second)

    def test_noindex_route_cannot_be_marked_sitemap_eligible(self):
        route = self.report["routes"][0]
        route["sitemap_eligible"] = True
        self.report["summary"]["sitemap_eligible_count"] = 1
        with self.assertRaises(DiscoveryArtifactError):
            build_artifacts(self.report, self.records, self.site_name, self.report_sha)

    def test_eligible_route_requires_published_record_and_matching_canonical_url(self):
        route = next(item for item in self.report["routes"] if item["family"] == "article_post")
        route.update({
            "sitemap_eligible": True,
            "news_sitemap_eligible": False,
            "robots": "index,follow",
            "canonical_target": "article:example",
            "canonical_url": "https://phdnews.ir/example/",
        })
        self.report["summary"]["sitemap_eligible_count"] = 1
        self.records["article:example"] = {
            "id": "article:example",
            "type": "article",
            "status": "draft",
            "seo": {"canonical_url": "https://phdnews.ir/example/"},
        }
        with self.assertRaisesRegex(DiscoveryArtifactError, "not explicitly published"):
            build_artifacts(self.report, self.records, self.site_name, self.report_sha)

    def test_news_sitemap_requires_article_publication_and_source_metadata(self):
        route = next(item for item in self.report["routes"] if item["family"] == "article_post")
        route.update({
            "sitemap_eligible": True,
            "news_sitemap_eligible": True,
            "robots": "index,follow",
            "canonical_target": "article:example",
            "canonical_url": "https://phdnews.ir/example/",
        })
        self.report["summary"]["sitemap_eligible_count"] = 1
        self.report["summary"]["news_sitemap_eligible_count"] = 1
        self.records["article:example"] = {
            "id": "article:example",
            "type": "article",
            "status": "published",
            "locale": "fa-IR",
            "title": "Source-backed title",
            "published_at": "2026-12-19T10:00:00+00:00",
            "seo": {"canonical_url": "https://phdnews.ir/example/", "title": "Source-backed title"},
        }
        artifacts = build_artifacts(self.report, self.records, self.site_name, self.report_sha)
        sitemap = ET.fromstring(artifacts["sitemap.xml"])
        news = ET.fromstring(artifacts["news-sitemap.xml"])
        self.assertEqual(len(sitemap.findall(f"{{{SITEMAP_NS}}}url")), 1)
        self.assertEqual(len(news.findall(f"{{{SITEMAP_NS}}}url")), 1)
        self.assertEqual(news.find(f".//{{{NEWS_NS}}}name").text, self.site_name)
        self.assertEqual(news.find(f".//{{{NEWS_NS}}}language").text, "fa")


if __name__ == "__main__":
    unittest.main()
