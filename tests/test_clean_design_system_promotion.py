from __future__ import annotations

import unittest
from pathlib import Path

from scripts import phdnews_content as content
from scripts import promote_clean_design_system as promoter


class CleanDesignSystemPromotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outputs, cls.report, cls.planned = promoter.build_plan()

    def test_source_design_token_allows_only_pinned_provenance_upgrade(self):
        previous = {
            "id": "design_token:font-family.vazir",
            "type": "design_token",
            "value": "Vazir",
            "description": "local font assets",
            "provenance": {
                "origin": "legacy_migration",
                "recorded_at": "2026-12-18T00:00:00Z",
                "extraction_run": "phdnews-canonical-promotion-build-31e75b2f",
                "source_repository": "p1458/phdnews",
                "source_commit": promoter.SOURCE_COMMIT,
                "source_build_commit": promoter.BUILD_COMMIT,
                "source_path": "gatsby-site/src/scss/_global.scss",
                "extractor_version": "canonical-markdown-promoter/1",
                "mapping_rule_version": "build-to-canonical/1",
            },
        }
        current = {
            **previous,
            "provenance": promoter.source_provenance("gatsby-site/src/scss/_global.scss"),
        }
        self.assertTrue(promoter.safe_design_token_provenance_upgrade(previous, current))

        changed_content = {**current, "description": "different content"}
        self.assertFalse(promoter.safe_design_token_provenance_upgrade(previous, changed_content))
        changed_source = {
            **current,
            "provenance": {
                **current["provenance"],
                "source_commit": "0" * 40,
            },
        }
        self.assertFalse(promoter.safe_design_token_provenance_upgrade(previous, changed_source))

    def test_source_inventory_is_complete_and_pinned(self):
        source = self.report["source"]
        self.assertEqual(source["source_commit"], promoter.SOURCE_COMMIT)
        self.assertEqual(source["source_build_commit"], promoter.BUILD_COMMIT)
        self.assertEqual(source["scss_source_files"], 31)
        self.assertEqual(source["application_scss_files"], 9)
        self.assertEqual(source["vendor_scss_files_excluded"], 22)
        self.assertEqual(source["style_module_files"], 1)
        self.assertEqual(source["gatsby_templates"], 13)
        self.assertEqual(len(source["source_scss_paths"]), 31)
        self.assertEqual(len(source["vendor_scss_exclusions"]), 22)
        self.assertEqual(len(source["template_paths"]), 13)

    def test_token_inventory_and_categories_are_explicit(self):
        tokens = self.report["tokens"]
        self.assertEqual(tokens["staged_tokens"], 46)
        self.assertEqual(tokens["canonical_tokens"], 61)
        self.assertEqual(tokens["sizing_reclassifications"], 2)
        self.assertEqual(tokens["active_width_breakpoints"], 17)
        self.assertEqual(len(tokens["active_breakpoint_ids"]), 17)
        self.assertEqual(sum(tokens["category_counts"].values()), 61)
        self.assertEqual(tokens["category_counts"]["breakpoint"], 17)
        self.assertEqual(tokens["category_counts"]["sizing"], 2)
        self.assertEqual(tokens["category_counts"]["border"], 1)
        self.assertEqual(tokens["categories_without_global_source_tokens"], ["spacing", "radius", "shadow"])

    def test_legacy_container_widths_are_sizing_not_breakpoints(self):
        page = self.planned["design_token:sass.page-container-max-width"][0]
        timeline = self.planned["design_token:sass.timeline-container-max-width"][0]
        actual_breakpoint = self.planned["design_token:breakpoint.max-width-1300px"][0]
        self.assertEqual(page["category"], "sizing")
        self.assertEqual(page["source_selector"], "$page-container-max-width")
        self.assertEqual(page["value"], "1300px")
        self.assertEqual(timeline["category"], "sizing")
        self.assertEqual(timeline["source_selector"], "$timeline-container-max-width")
        self.assertEqual(timeline["value"], "600px")
        self.assertEqual(actual_breakpoint["category"], "breakpoint")
        self.assertEqual(actual_breakpoint["value"], "1300px")

    def test_theme_keeps_unknown_mode_and_references_every_token(self):
        theme = self.planned["theme:legacy-default"][0]
        self.assertEqual(theme["mode"], "unknown")
        self.assertEqual(len(theme["token_values"]), 61)
        self.assertEqual({item["token_id"] for item in theme["token_values"]},
                         {record_id for record_id, (record, _, _) in self.planned.items()
                          if record.get("type") == "design_token"})

    def test_style_module_responsive_contract_covers_active_and_commented_rules(self):
        responsive = self.report["responsive"]
        self.assertEqual(responsive["contract_count"], 2)
        self.assertEqual(responsive["style_module_media_blocks"], {
            "total": 30, "active": 25, "commented_out": 5
        })
        self.assertEqual(responsive["style_module_active_breakpoints"], 17)
        self.assertEqual(responsive["commented_only_widths"], [
            "max-width-1160px", "max-width-320px", "max-width-618px"
        ])
        contract = self.planned["responsive_contract:legacy-style-module"][0]
        self.assertEqual(len(contract["rules"]), 30)
        self.assertEqual(sum(rule["state"] == "active" for rule in contract["rules"]), 25)
        self.assertEqual(sum(rule["state"] == "commented_out" for rule in contract["rules"]), 5)
        self.assertEqual(len(contract["breakpoint_ids"]), 17)

    def test_navigation_contract_reuses_source_breakpoints_without_inference(self):
        contract = self.planned["responsive_contract:navigation"][0]
        self.assertEqual(len(contract["breakpoint_ids"]), 5)
        self.assertEqual(contract["legacy"]["top_navigation_breakpoints_px"], {})
        self.assertTrue(contract["legacy"]["no_unobserved_thresholds_inferred"])

    def test_vendor_and_literal_component_styles_are_explicit_exclusions(self):
        exclusions = self.report["exclusions"]
        self.assertEqual(len(exclusions["vendor_scss_files"]), 22)
        self.assertEqual(len(exclusions["vendor_media_queries"]), 1)
        literals = exclusions["literal_component_declarations"]
        self.assertGreater(literals["count"], 0)
        self.assertTrue(literals["property_counts"])
        self.assertIn("no shared source token identity", literals["reason"])

    def test_relationships_are_typed_and_all_references_resolve(self):
        relationships = self.report["relationships"]
        self.assertEqual(relationships["count"], 83)
        self.assertEqual(relationships["theme_token_relationships"], 61)
        self.assertEqual(relationships["responsive_breakpoint_relationships"], 22)
        self.assertEqual(self.report["canonical"]["created_or_unchanged_files"], 147)
        self.assertTrue(all(self.report["validation"].values()))

    def test_nested_responsive_breakpoint_references_are_validated(self):
        contract = dict(self.planned["responsive_contract:navigation"][0])
        contract["rules"] = [dict(rule) for rule in contract["rules"]]
        contract["rules"][0]["breakpoint_ids"] = ["design_token:missing"]
        errors = content.validate_references(contract, self.planned, Path("responsive.md"))
        self.assertTrue(any("responsive_contract.rules.breakpoint_ids" in error for error in errors))

    def test_promotion_plan_is_deterministic(self):
        outputs_again, report_again, _ = promoter.build_plan()
        self.assertEqual(outputs_again, self.outputs)
        self.assertEqual(report_again, self.report)


if __name__ == "__main__":
    unittest.main()
