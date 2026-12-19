import unittest

from scripts.promote_clean_discussions import build_records, html_to_markdown


class DiscussionPromotionTests(unittest.TestCase):
    def test_pinned_inventory_and_graph(self):
        rows, report = build_records()
        self.assertEqual(len(rows), 45)
        self.assertEqual(report["inventory"], {"total": 45, "topics": 31, "replies": 14})
        for key, (record, _body, _path) in rows.items():
            root = record["thread_root_id"].split(":", 1)[1]
            self.assertIn(root, rows)
            parent = record["parent_permalink_key"]
            if parent:
                self.assertIn(parent, rows)
                self.assertEqual(rows[parent][0]["type"], "discussion_entry")

    def test_html_conversion_preserves_text_and_reports_semantic_loss(self):
        body, exceptions = html_to_markdown("<p>Hello <strong>world</strong></p><sup>1</sup>")
        self.assertIn("Hello **world**", body)
        self.assertTrue(any(item["kind"] == "superscript_semantics_flattened" for item in exceptions))

    def test_unsafe_link_is_not_emitted_as_clickable_markdown(self):
        body, exceptions = html_to_markdown('<p><a href="javascript:alert(1)">bad</a></p>')
        self.assertNotIn("javascript:", body)
        self.assertTrue(any(item["kind"] == "unresolved_or_unsafe_link" for item in exceptions))


if __name__ == "__main__":
    unittest.main()
