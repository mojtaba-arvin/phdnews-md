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
        self.assertEqual(report["canonical"]["unresolved_destination_exceptions"], 0)
        self.assertEqual(report["canonical"]["retired_navigation_exceptions"], 10)
        self.assertEqual(len(report["retired_exceptions"]), 10)
        self.assertEqual(report["canonical"]["typed_relationship_records"], 203)
        self.assertEqual(report["canonical"]["resolved_destination_relationships"], 34)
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

    def test_home_and_topics_targets_resolve_and_retire_only_navigation_exceptions(self):
        report, outputs = build_plan()
        self.assertEqual(report["canonical"]["unresolved_destination_exceptions"], 0)
        self.assertEqual(report["canonical"]["resolved_destination_relationships"], 34)
        self.assertEqual(len(report["retired_exceptions"]), 10)
        self.assertEqual({item["id"] for item in report["retired_exceptions"]}, {
            "migration_exception:0bfec06b3707158c8bbc6eef",
            "migration_exception:1a005394364273dc4a11c383",
            "migration_exception:29608b47ff21f5475eb14045",
            "migration_exception:8af9b8a2f6fb7b5d8a95d9fb",
            "migration_exception:a33d358aa1939bfb573a44c9",
            "migration_exception:b6f6df3a6c5df54431e49f1d",
            "migration_exception:bd8703f79ffe2518f05072b7",
            "migration_exception:e5659e6152c615cfdae0e962",
            "migration_exception:f138dde1bfc549c1b0b8e386",
            "migration_exception:f2e9a4dbc717d18feb5fb8b9",
        })
        self.assertEqual(report["canonical"]["resolved_page_definition_targets"], 10)
        relationship_contents = [value for path, value in outputs.items() if "/database/relationships/navigation/" in path.as_posix()]
        self.assertTrue(any("page:home" in value for value in relationship_contents))
        self.assertTrue(any("page:topics" in value for value in relationship_contents))

    def test_typed_relationships_are_generated_for_menu_icons_and_icon_map(self):
        report, outputs = build_plan()
        relationship_paths = [
            path for path in outputs if path.relative_to(ROOT).as_posix().startswith("database/relationships/navigation/")
        ]
        self.assertEqual(len(relationship_paths), report["canonical"]["typed_relationship_records"])
        self.assertGreater(len(relationship_paths), 154)


if __name__ == "__main__":
    unittest.main()
