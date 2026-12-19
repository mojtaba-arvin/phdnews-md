from __future__ import annotations

import unittest

from scripts.content_security import (
    POLICY_VERSION,
    load_policy,
    validate_markdown_body,
    validate_url_destination,
)
from scripts.convert_taxonomy_html_descriptions import LinkResolver
from scripts.promote_clean_discussions import html_to_markdown


class ContentSecurityTests(unittest.TestCase):
    def test_policy_is_explicit_and_versioned(self):
        policy = load_policy()
        self.assertEqual(policy["policy_id"], "phdnews-content-security")
        self.assertEqual(policy["policy_version"], POLICY_VERSION)
        self.assertFalse(policy["canonical_markdown"]["raw_html_allowed"])
        self.assertFalse(policy["canonical_markdown"]["external_images_allowed"])
        self.assertFalse(policy["user_generated_content"]["images_allowed"])

    def test_safe_standard_destinations_are_preserved(self):
        for value in (
            "https://example.com/path", "http://example.com/path",
            "mailto:editor@example.com", "tel:+4912345678",
            "phdnews://article/1982",
            "phdnews://media/0b8358a2-b5a0-4d07-a1d1-19017862887e",
            "#section-1",
        ):
            with self.subTest(value=value):
                self.assertIsNone(validate_url_destination(value))

    def test_unsafe_and_obfuscated_url_schemes_are_rejected(self):
        for value in (
            "javascript:alert(1)", "JaVaScRiPt:alert(1)",
            "java&#x73;cript:alert(1)", "javascript%3aalert(1)",
            "vbscript:msgbox(1)", "data:text/html;base64,PHNjcmlwdD4=",
            "file:///etc/passwd", "blob:https://example.com/id",
            "//evil.example/path", "https://user:password@example.com/",
            "https://example.com\n", "phdnews://javascript/alert",
        ):
            with self.subTest(value=value):
                self.assertIsNotNone(validate_url_destination(value))

    def test_safe_markdown_links_and_typed_media_are_accepted(self):
        body = (
            "## عنوان\n\n"
            "متن **مهم** و [پیوند خارجی](https://example.com/path).\n\n"
            "[مقاله](phdnews://article/1982)\n\n"
            "![تصویر](phdnews://media/0b8358a2-b5a0-4d07-a1d1-19017862887e)"
        )
        self.assertEqual(validate_markdown_body(body, "article", "article:1982"), [])

    def test_safe_contact_autolinks_are_not_misclassified_as_raw_html(self):
        self.assertEqual(
            validate_markdown_body("<mailto:user@example.com>", "article", "article:1"),
            [],
        )
        self.assertEqual(
            validate_markdown_body("<tel:+4912345678>", "article", "article:1"),
            [],
        )

    def test_raw_html_scripts_events_and_embeds_are_rejected(self):
        bodies = (
            "<script>alert(1)</script>",
            '<img src="x" onerror="alert(1)">',
            '<iframe src="https://evil.example"></iframe>',
            '<svg onload="alert(1)"><circle /></svg>',
            '<div style="background:url(javascript:alert(1))">x</div>',
            "<!-- hidden markup -->",
        )
        for body in bodies:
            with self.subTest(body=body):
                self.assertTrue(validate_markdown_body(body, "article", "article:1"))

    def test_unsafe_markdown_links_and_external_images_are_rejected(self):
        cases = (
            ("[bad](javascript:alert(1))", "article"),
            ("[bad](data:text/html,boom)", "article"),
            ("![remote](https://tracker.example/pixel.png)", "article"),
            ("[bad](//evil.example/path)", "article"),
            ("[bad][x]\n\n[x]: vbscript:alert(1)", "article"),
            ("<javascript:alert(1)>", "article"),
        )
        for body, record_type in cases:
            with self.subTest(body=body):
                self.assertTrue(validate_markdown_body(body, record_type, "record:1"))

    def test_safe_legacy_discussion_formatting_and_https_links_survive(self):
        body, exceptions = html_to_markdown(
            '<p><strong>Important</strong> <em>legacy</em> '
            '<a href="https://example.com/path">safe link</a></p>'
        )
        self.assertIn("**Important**", body)
        self.assertIn("*legacy*", body)
        self.assertIn("[safe link](https://example.com/path)", body)
        self.assertEqual(exceptions, [])

    def test_malformed_markdown_destinations_are_rejected(self):
        for body in ("[broken](https://", "[broken](https://example.com:bad/)", "[x](https://user@/x)"):
            with self.subTest(body=body):
                self.assertTrue(validate_markdown_body(body, "article", "article:1"))

    def test_discussions_reject_contact_schemes_and_images(self):
        self.assertEqual(
            validate_markdown_body("[safe](https://example.com)", "discussion_entry", "discussion:1"),
            [],
        )
        self.assertTrue(
            validate_markdown_body("[unsafe](mailto:user@example.com)", "discussion_entry", "discussion:1")
        )
        self.assertTrue(
            validate_markdown_body("![image](phdnews://media/asset-1)", "discussion_entry", "discussion:1")
        )
        self.assertTrue(
            validate_markdown_body('<span onclick="run()">text</span>', "discussion_entry", "discussion:1")
        )

    def test_code_examples_are_not_treated_as_rendered_html_or_links(self):
        fence = chr(96) * 3
        fenced = fence + "html\n<script>alert(1)</script>\n" + fence
        inline = "Example: " + chr(96) + "javascript:alert(1)" + chr(96)
        self.assertEqual(validate_markdown_body(fenced, "article", "article:1"), [])
        self.assertEqual(validate_markdown_body(inline, "article", "article:1"), [])

    def test_taxonomy_ingestion_drops_unsafe_and_protocol_relative_links(self):
        resolver = LinkResolver({}, "https://phdnews.ir/")
        self.assertIsNone(resolver.resolve_href("javascript:alert(1)", "tag:1"))
        self.assertIsNone(resolver.resolve_href("//evil.example/x", "tag:1"))
        self.assertEqual(resolver.resolve_href("https://example.com", "tag:1"), "https://example.com")
        self.assertEqual(resolver.counts["unsafe_links_dropped"], 2)

    def test_taxonomy_ingestion_drops_unsafe_images_without_fetching(self):
        resolver = LinkResolver({}, "https://phdnews.ir/")
        self.assertIsNone(resolver.resolve_image("data:image/svg+xml,<svg/>", "x", "article:1"))
        self.assertIsNone(resolver.resolve_image("//evil.example/pixel.png", "x", "article:1"))
        self.assertEqual(resolver.counts["unsafe_images_dropped"], 2)

    def test_discussion_ingestion_drops_mailto_and_javascript_but_keeps_https(self):
        body, exceptions = html_to_markdown(
            '<p><a href="mailto:user@example.com">mail</a> '
            '<a href="javascript:alert(1)">bad</a> '
            '<a href="https://example.com">safe</a></p>'
        )
        self.assertNotIn("](mailto:", body)
        self.assertNotIn("javascript:", body)
        self.assertIn("[safe](https://example.com)", body)
        self.assertEqual(len(exceptions), 2)


if __name__ == "__main__":
    unittest.main()
