import unittest

from scripts.convert_taxonomy_html_descriptions import (
    LinkResolver,
    build_route_map,
    build_media_map,
    canonical_taxonomy_id,
    convert_html_description,
    normalize_media_url,
)


class TaxonomyHtmlConverterTests(unittest.TestCase):
    def setUp(self):
        self.routes = {
            "/hashtags/example/": ("tag", "abc123"),
            "/channels/example/": ("category", "def456"),
            "/shared/1982/example/": ("article", "1982"),
        }
        self.resolver = LinkResolver(self.routes, "https://phdnews.ir/")

    def test_semantic_elements_and_typed_links_convert(self):
        html = (
            "<h2>عنوان</h2><p>متن <strong>مهم</strong> و "
            '<a href="/hashtags/example/">تگ</a>.</p>'
        )
        markdown, exceptions = convert_html_description(html, self.resolver, "tag:owner")
        self.assertIn("## عنوان", markdown)
        self.assertIn("**مهم**", markdown)
        self.assertIn("[تگ](phdnews://tag/abc123)", markdown)
        self.assertEqual(exceptions, [])

    def test_strong_boundary_whitespace_moves_outside_delimiters(self):
        markdown, exceptions = convert_html_description(
            "<p>before <strong> bold </strong> after</p>",
            self.resolver,
            "tag:owner",
        )
        self.assertEqual(markdown.strip(), "before  **bold**  after")
        self.assertEqual(exceptions, [])

    def test_whitespace_only_strong_preserves_separation_without_empty_emphasis(self):
        markdown, _ = convert_html_description(
            "<p>outside <strong> </strong> after</p>",
            self.resolver,
            "tag:owner",
        )
        self.assertEqual(markdown.strip(), "outside   after")
        self.assertNotIn("****", markdown)
        adjacent, _ = convert_html_description(
            "<p>outside<strong> </strong>after</p>",
            self.resolver,
            "tag:owner",
        )
        self.assertEqual(adjacent.strip(), "outside after")

    def test_nested_and_adjacent_strong_elements_render_without_nested_emphasis(self):
        markdown, _ = convert_html_description(
            "<p><strong>outer <strong>inner</strong> end</strong>"
            "<strong>next</strong></p>",
            self.resolver,
            "tag:owner",
        )
        self.assertEqual(markdown.strip(), "**outer inner end****next**")

    def test_article_route_maps_to_permalink_key_identity(self):
        html = '<p><a href="/shared/1982/example/">مقاله</a></p>'
        markdown, _ = convert_html_description(html, self.resolver, "tag:owner")
        self.assertIn("[مقاله](phdnews://article/1982)", markdown)

    def test_article_route_resolves_by_key_when_slug_is_stale(self):
        resolver = LinkResolver(
            {"/shared/1982/current-slug/": ("article", "1982")},
            "https://phdnews.ir/",
        )
        markdown, _ = convert_html_description(
            '<a href="/shared/1982/old-slug/">مقاله</a>',
            resolver,
            "tag:owner",
        )
        self.assertIn("[مقاله](phdnews://article/1982)", markdown)
        self.assertEqual(resolver.counts["typed_internal_resolved_by_permalink_key"], 1)

    def test_unresolved_article_route_is_preserved_and_reported(self):
        html = '<p><a href="/shared/missing/story/">پیوند</a></p>'
        markdown, _ = convert_html_description(html, self.resolver, "tag:owner")
        self.assertIn("https://phdnews.ir/shared/missing/story/", markdown)
        self.assertTrue(any(
            item["kind"] == "unresolved_internal_article_route"
            for item in self.resolver.exceptions
        ))

    def test_unsafe_scheme_is_dropped_but_text_is_kept(self):
        html = '<p><a href="javascript:alert(1)">متن پیوند</a></p>'
        markdown, _ = convert_html_description(html, self.resolver, "tag:owner")
        self.assertIn("متن پیوند", markdown)
        self.assertNotIn("javascript:", markdown)
        self.assertTrue(any(
            item["kind"] == "unsafe_link_scheme"
            for item in self.resolver.exceptions
        ))

    def test_lists_tables_and_links_inside_cells_convert(self):
        html = (
            "<ul><li>اول</li><li>دوم</li></ul>"
            "<table><caption>جدول</caption><thead><tr>"
            "<td><strong>نام</strong></td><td>شرح</td></tr></thead>"
            "<tbody><tr><td><a href='/hashtags/example/'>تگ</a></td>"
            "<td>مقدار</td></tr></tbody></table>"
        )
        markdown, _ = convert_html_description(html, self.resolver, "category:owner")
        self.assertIn("- اول\n- دوم", markdown)
        self.assertIn("*جدول*", markdown)
        self.assertIn("| **نام** | شرح |", markdown)
        self.assertIn("[تگ](phdnews://tag/abc123)", markdown)

    def test_media_index_builds_stable_uuid_mapping(self):
        media_id = "0b8358a2-b5a0-4d07-a1d1-19017862887e"
        url = "https://phdnews.github.io/m/i/" + media_id + "/1280x1280/image.jpg"
        mapping = build_media_map([{
            "url": url,
            "decoded_url": url,
            "source_repo_path": "docs/i/" + media_id + "/1280x1280/image.jpg",
        }])
        self.assertEqual(mapping[normalize_media_url(url)], media_id)

    def test_ambiguous_media_record_urls_are_not_guessed(self):
        url = "https://cdn.example/shared-image.jpg"
        ambiguities = []
        mapping = build_media_map([], [
            {"id": "media_asset:asset-a", "source_url": url},
            {"id": "media_asset:asset-b", "source_url": url},
        ], ambiguities)
        self.assertNotIn(normalize_media_url(url), mapping)
        self.assertEqual(len(ambiguities), 1)
        self.assertEqual(ambiguities[0]["kind"], "ambiguous_media_record_source_url")

    def test_media_records_crosswalk_source_urls(self):
        media_id = "remote-asset-42"
        url = "https://phdnews.github.io/m/i/asset-42/original.jpg"
        mapping = build_media_map([], [{
            "id": "media_asset:" + media_id,
            "source_url": url,
        }])
        self.assertEqual(mapping[normalize_media_url(url)], media_id)

    def test_media_url_map_resolves_image_to_typed_asset(self):
        image_url = "https://cdn.example/image.png"
        resolver = LinkResolver(
            {},
            "https://phdnews.ir/",
            {normalize_media_url(image_url): "0b8358a2-b5a0-4d07-a1d1-19017862887e"},
        )
        markdown, _ = convert_html_description(
            f'<img src="{image_url}" alt="تصویر">',
            resolver,
            "article:1982",
        )
        self.assertIn(
            "![تصویر](phdnews://media/0b8358a2-b5a0-4d07-a1d1-19017862887e)",
            markdown,
        )
        self.assertEqual(resolver.exceptions, [])

    def test_extended_article_elements_are_preserved_with_exceptions(self):
        video_url = "https://cdn.example/video.mp4"
        html = (
            "<h4>بخش</h4><hr><address>نشانی</address>"
            "<sup>1</sup><video src=\"" + video_url + "\"></video>"
        )
        markdown, exceptions = convert_html_description(
            html, self.resolver, "article:1982"
        )
        self.assertIn("#### بخش", markdown)
        self.assertIn("---", markdown)
        self.assertIn("> نشانی", markdown)
        self.assertIn("1", markdown)
        self.assertIn(f"[Video]({video_url})", markdown)
        self.assertTrue(any(
            item["kind"] == "superscript_semantics_flattened"
            for item in exceptions
        ))
        self.assertTrue(any(
            item["kind"] == "external_video_pending_mapping"
            for item in self.resolver.exceptions
        ))

    def test_external_image_is_preserved_with_media_exception(self):
        html = '<figure><img src="https://cdn.example/image.png" alt="تصویر"></figure>'
        markdown, _ = convert_html_description(html, self.resolver, "category:owner")
        self.assertIn("![تصویر](https://cdn.example/image.png)", markdown)
        self.assertTrue(any(
            item["kind"] == "external_media_pending_mapping"
            for item in self.resolver.exceptions
        ))

    def test_script_and_style_contents_are_removed(self):
        html = "<p>قبل</p><script>alert(1)</script><style>.x{color:red}</style><p>بعد</p>"
        markdown, _ = convert_html_description(html, self.resolver, "tag:owner")
        self.assertIn("قبل", markdown)
        self.assertIn("بعد", markdown)
        self.assertNotIn("alert(1)", markdown)
        self.assertNotIn("color:red", markdown)

    def test_fragment_and_external_links_are_preserved(self):
        html = '<a href="#news">خبر</a> <a href="https://example.com/a">خارجی</a>'
        markdown, _ = convert_html_description(html, self.resolver, "tag:owner")
        self.assertIn("[خبر](#news)", markdown)
        self.assertIn("[خارجی](https://example.com/a)", markdown)

    def test_unknown_taxonomy_source_type_is_rejected(self):
        with self.assertRaises(ValueError):
            canonical_taxonomy_id({
                "term_type": "unknown",
                "term_uri": "/unknown/example/",
            })

    def test_taxonomy_id_and_route_map_are_deterministic(self):
        row = {
            "term_type": "hashtag",
            "term_uri": "/hashtags/example/",
        }
        identity = canonical_taxonomy_id(row)
        self.assertTrue(identity.startswith("tag:"))
        routes = build_route_map(
            [row],
            [{"permalink_key": "1982", "uri": "/shared/1982/example/"}],
        )
        self.assertEqual(routes["/hashtags/example/"], ("tag", identity.split(":", 1)[1]))
        self.assertEqual(routes["/shared/1982/example/"], ("article", "1982"))


if __name__ == "__main__":
    unittest.main()
