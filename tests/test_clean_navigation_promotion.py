import unittest

from scripts.promote_clean_navigation import ROOT, build_plan


class CleanNavigationPromotionTests(unittest.TestCase):
    def test_pinned_inventory_and_explicit_exceptions(self):
        report, outputs = build_plan()
        inventory = report["source_inventory"]
        self.assertEqual(inventory["menu_records"], 4)
        self.assertEqual(inventory["icon_records"], 154)
        self.assertEqual(inventory["icon_glyph_mappings"], 154)
        self.assertEqual(inventory["used_icon_classes"], 68)
        self.assertEqual(inventory["active_nav_item_call_sites"], 24)
        self.assertEqual(inventory["represented_nav_item_call_sites"], 24)
        self.assertEqual(inventory["nav_items_with_active_path_rule"], 24)
        self.assertEqual(inventory["visibility_state_counts"], {"active": 40, "commented_out": 7})
        self.assertEqual(inventory["active_path_rule"], "fw-600 default; non-exact path also active when currentPath includes itemPath")
        self.assertEqual(sum(inventory["expected_menu_items"].values()), 47)
        self.assertEqual(report["canonical"]["unresolved_icon_exceptions"], 0)
        self.assertEqual(report["canonical"]["internal_destinations_checked"], 34)
        self.assertEqual(report["canonical"]["unresolved_route_exceptions"], 0)
        self.assertTrue(report["validation"]["all_internal_destinations_checked_against_421_route_manifest"])
        self.assertEqual(len(report["route_checks"]), 34)
        self.assertTrue(all(item["exists_in_pinned_build"] for item in report["route_checks"]))
        self.assertTrue(report["validation"]["all_used_icon_classes_resolved_or_excepted"])
        self.assertTrue(report["validation"]["all_154_glyphs_have_codepoints"])
        self.assertTrue(report["validation"]["icon_map_is_one_to_one"])
        self.assertEqual(report["canonical"]["normalized_sibling_groups"], 1)
        self.assertEqual(report["canonical"]["unresolved_destination_exceptions"], 10)
        self.assertEqual(report["canonical"]["typed_relationship_records"], 193)
        self.assertEqual(report["canonical"]["resolved_destination_relationships"], 24)
        self.assertEqual(
            report["position_normalizations"][0]["rule"],
            "stable_extraction_order_with_original_positions_retained",
        )
        self.assertTrue(report["validation"]["all_menu_icon_references_resolve"])
        self.assertTrue(report["validation"]["all_icon_map_references_resolve"])
        self.assertEqual(
            report["canonical"]["unresolved_destination_exceptions"],
            len(report["unresolved_destinations"]),
        )
        self.assertTrue(any(path.relative_to(ROOT).as_posix().startswith("database/records/navigation/menus/") for path in outputs))

    def test_typed_relationships_are_generated_for_menu_icons_and_icon_map(self):
        report, outputs = build_plan()
        relationship_paths = [
            path for path in outputs if path.relative_to(ROOT).as_posix().startswith("database/relationships/navigation/")
        ]
        self.assertEqual(len(relationship_paths), report["canonical"]["typed_relationship_records"])
        self.assertGreater(len(relationship_paths), 154)


if __name__ == "__main__":
    unittest.main()
