from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from scripts import resolve_advertising_placements as resolver
from scripts.phdnews_content import ROOT


class AdvertisingRuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = resolver.load_canonical_records()
        cls.rules = resolver.load_rules()
        cls.placements = {
            identity: record for identity, record in cls.records.items()
            if record.get("type") == "placement"
        }

    def ids(self, context, **kwargs):
        return [
            item["id"]
            for item in resolver.resolve_placements(
                self.records, context, rules=self.rules, **kwargs
            )
        ]

    def test_topics_archive_page_one_and_later_pages_use_source_conditions(self):
        first = self.ids("topics-archive", page_number=1)
        later = self.ids("topics-archive", page_number=2)
        self.assertIn("placement:ap-011", first)
        self.assertNotIn("placement:ap-019", first)
        self.assertIn("placement:ap-019", later)
        self.assertNotIn("placement:ap-011", later)
        self.assertEqual(
            first,
            [
                "placement:ap-025",
                "placement:ap-027",
                "placement:ap-023",
                "placement:ap-011",
            ],
        )
        self.assertEqual(
            later,
            [
                "placement:ap-025",
                "placement:ap-027",
                "placement:ap-019",
                "placement:ap-023",
            ],
        )

    def test_no_topics_ad_suppresses_only_the_content_footer_ad6(self):
        visible = self.ids("content-footer", no_topics_ad=False)
        suppressed = self.ids("content-footer", no_topics_ad=True)
        self.assertEqual(
            visible,
            ["placement:ap-003", "placement:ap-012", "placement:ap-009"],
        )
        self.assertEqual(
            suppressed,
            ["placement:ap-003", "placement:ap-009"],
        )

    def test_inactive_placements_never_resolve_and_source_order_is_stable(self):
        all_positions = sorted(record["position"] for record in self.placements.values())
        self.assertEqual(all_positions, list(range(38)))
        for context in {
            (record.get("page_scope") or {}).get("context")
            for record in self.placements.values()
        }:
            resolved = resolver.resolve_placements(self.records, context, rules=self.rules)
            self.assertTrue(all(item["status"] == "active" for item in resolved))
            self.assertEqual(
                resolved,
                sorted(resolved, key=resolver._source_order),
            )
        self.assertNotIn("placement:ap-038", self.ids("home"))

    def test_same_route_creative_links_use_the_source_anchor_handler(self):
        for creative_id in ("creative:ad-1", "creative:ad-2", "creative:ad-3"):
            creative = self.records[creative_id]
            same_route = resolver.resolve_creative_link(
                creative, creative["destination_url"], self.rules
            )
            other_route = resolver.resolve_creative_link(creative, "/unrelated/", self.rules)
            self.assertEqual(same_route["href"], "#article")
            self.assertEqual(same_route["handler"], "SharpNavigate")
            self.assertEqual(same_route["navigation"], "same_route_anchor")
            self.assertEqual(
                other_route["href"], creative["destination_url"] + "#article"
            )
            self.assertEqual(other_route["navigation"], "internal_route")

    def test_related_navigation_excludes_only_the_current_route(self):
        targets = [
            {"to": "/channels/phd-interview/", "title": "current"},
            {"to": "/channels/phd-test/", "title": "other"},
        ]
        self.assertEqual(
            resolver.filter_current_route_links(targets, "/channels/phd-interview/"),
            [targets[1]],
        )

    def test_ad14_route_overrides_match_the_pinned_component(self):
        self.assertEqual(
            resolver.resolve_ad14_link_overrides("/channels/دکتری-بدون-آزمون/", self.rules),
            {"no_exam_channel": "/#دکتری-بدون-آزمون"},
        )
        self.assertEqual(
            resolver.resolve_ad14_link_overrides("/channels/phd-interview/", self.rules),
            {"phd_interview": "#description", "phd_test": "#description"},
        )

    def test_tracking_contract_does_not_invent_performance_metrics(self):
        contract = self.rules["tracking_contract"]
        self.assertFalse(contract["metrics_observed"])
        self.assertFalse(contract["synthetic_metrics_permitted"])
        self.assertTrue(all(
            item["is_tracking"] is False
            for item in contract["observed_click_handlers"]
        ))
        snapshot = json.loads(
            (ROOT / "migration/snapshots/source/ad-implementations.json").read_text(
                encoding="utf-8"
            )
        )
        forbidden = re.compile(
            r"\b(?:gtag|fbq|trackEvent|onImpression|onView)\s*\("
            r"|\bdataLayer\s*\.\s*push\s*\(|analytics\.track\s*\("
        )
        self.assertEqual(len(snapshot["files"]), 14)
        for source in snapshot["files"]:
            self.assertIsNone(forbidden.search(source["content"]), source["path"])
        for creative_id in ("creative:ad-1", "creative:ad-2", "creative:ad-3"):
            source_path = self.records[creative_id]["provenance"]["source_path"]
            source = next(item for item in snapshot["files"] if item["path"] == source_path)
            self.assertIn("SharpNavigate", source["content"])
            self.assertIn("onClick", source["content"])


if __name__ == "__main__":
    unittest.main()
