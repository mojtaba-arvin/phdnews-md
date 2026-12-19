from __future__ import annotations

import unittest

from scripts import promote_clean_advertising as promoter


class CleanAdvertisingPromotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cls.report = promoter.build()

    def records(self, record_type):
        result = []
        for path, raw in self.files.items():
            record, _ = promoter.parse_document_from_text(raw, path)
            if record["type"] == record_type:
                result.append(record)
        return result

    def test_pinned_inventory_and_active_inactive_states_are_preserved(self):
        self.assertEqual(self.report["source_pins"]["source_commit"], promoter.SOURCE_COMMIT)
        self.assertEqual(self.report["source_pins"]["build_commit"], promoter.BUILD_COMMIT)
        creatives = self.records("creative")
        placements = self.records("placement")
        self.assertEqual(len(creatives), 14)
        self.assertEqual(len(placements), 38)
        self.assertEqual(sum(item["status"] == "active" for item in placements), 33)
        self.assertEqual(sum(item["status"] != "active" for item in placements), 5)
        self.assertEqual(self.report["canonical"]["active_placements"], 33)
        self.assertEqual(self.report["canonical"]["inactive_placements"], 5)
        self.assertEqual(self.report["canonical"]["active_component_call_sites"], 29)
        self.assertEqual(self.report["canonical"]["unique_placement_source_call_site_locators"], 38)
        self.assertTrue(self.report["canonical"]["implementation_source_blobs_match"])
        self.assertTrue(self.report["canonical"]["placement_ids_unique"])
        self.assertTrue(self.report["canonical"]["placement_ids_contiguous"])

    def test_every_placement_keeps_its_source_visibility_and_slot_contract(self):
        placements = self.records("placement")
        for placement in placements:
            self.assertTrue(placement.get("slot_key"), placement["id"])
            self.assertIn(placement.get("status"), {"active", "disabled", "commented_out", "unknown"})
            self.assertIn("page_scope", placement, placement["id"])
            self.assertIn("visibility_conditions", placement, placement["id"])
            self.assertTrue(placement.get("provenance", {}).get("source_path"), placement["id"])
        self.assertTrue(any(
            (item.get("legacy") or {}).get("active_placement_unconfirmed")
            for item in placements
        ))

    def test_creative_media_and_placement_creative_edges_are_typed(self):
        creatives = self.records("creative")
        placements = self.records("placement")
        relationships = self.records("relationship")
        creative_ids = {item["id"] for item in creatives}
        self.assertTrue(all(
            creative_id in creative_ids
            for placement in placements
            for creative_id in placement.get("creative_ids", [])
        ))
        self.assertEqual(
            len(relationships),
            self.report["canonical"]["typed_relationship_records"],
        )
        self.assertTrue(all(
            relation["relationship_type"] == "uses_creative"
            and relation["from"]["type"] == "placement"
            and relation["to"]["type"] == "creative"
            for relation in relationships
        ))
        self.assertTrue(all(
            media_id.startswith("media_asset:")
            for creative in creatives
            for media_id in creative.get("media_ids", [])
        ))

    def test_no_campaign_advertiser_or_tracking_metrics_are_invented(self):
        canonical = self.report["canonical"]
        self.assertEqual(canonical["advertiser_records"], 0)
        self.assertEqual(canonical["campaign_records"], 0)
        self.assertFalse(canonical["tracking_metrics_observed"])
        self.assertTrue(any("Ad13" in boundary for boundary in self.report["boundaries"]))


if __name__ == "__main__":
    unittest.main()
