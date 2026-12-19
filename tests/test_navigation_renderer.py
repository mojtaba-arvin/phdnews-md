import unittest

from scripts.navigation_renderer import render_menu


class NavigationRendererTests(unittest.TestCase):
    def test_nested_menu_preserves_parent_child_order(self):
        menu = {
            "id": "menu:sample", "type": "menu",
            "items": [
                {"id": "menu_item:parent", "label": "Parent", "position": 0},
                {"id": "menu_item:child-2", "label": "Second", "position": 1, "parent_id": "menu_item:parent"},
                {"id": "menu_item:child-1", "label": "First", "position": 0, "parent_id": "menu_item:parent"},
            ],
        }
        rendered = render_menu(menu, {})
        self.assertEqual(
            [item["id"] for item in rendered["items"][0]["children"]],
            ["menu_item:child-1", "menu_item:child-2"],
        )

    def test_missing_internal_destination_is_not_rendered_as_a_link(self):
        menu = {
            "id": "menu:sample", "type": "menu",
            "items": [{
                "id": "menu_item:missing", "label": "Missing", "position": 0,
                "destination": {"kind": "internal", "target_id": "page:missing", "target_type": "page_definition"},
            }],
        }
        item = render_menu(menu, {})["items"][0]
        self.assertEqual(item["destination_status"], "unresolved")
        self.assertFalse(item["destination"]["resolved"])
        self.assertNotIn("href", item["destination"])

    def test_source_active_path_rule_matches_exact_and_containing_paths(self):
        menu = {
            "id": "menu:sample", "type": "menu",
            "items": [{
                "id": "menu_item:active", "label": "Active", "position": 0,
                "legacy": {"source_item_path": "/channels/phd-test/", "active_match_rule": "exact_or_contains"},
            }],
        }
        exact = render_menu(menu, {}, {"current_path": "/channels/phd-test/"})
        nested = render_menu(menu, {}, {"current_path": "/channels/phd-test/page/one/"})
        other = render_menu(menu, {}, {"current_path": "/channels/interview/"})
        self.assertTrue(exact["items"][0]["active"])
        self.assertTrue(nested["items"][0]["active"])
        self.assertFalse(other["items"][0]["active"])

    def test_conditional_visibility_and_commented_out_items(self):
        menu = {
            "id": "menu:sample", "type": "menu",
            "items": [
                {"id": "menu_item:conditional", "label": "Conditional", "position": 0,
                 "visibility": {"state": "active", "active": True, "conditions": {"authenticated": True}}},
                {"id": "menu_item:commented", "label": "Commented", "position": 1,
                 "visibility": {"state": "commented_out", "active": False}},
            ],
        }
        hidden = render_menu(menu, {}, {"authenticated": False})
        shown = render_menu(menu, {}, {"authenticated": True})
        self.assertEqual(hidden["items"], [])
        self.assertEqual([item["id"] for item in shown["items"]], ["menu_item:conditional"])


if __name__ == "__main__":
    unittest.main()
