import json
import unittest
import tempfile
from pathlib import Path

from scripts.convert_article_html_to_markdown import (
    build_article_record,
    build_seo,
    build_author_id_map,
    build_tag_id_map,
    clean_author_record,
    extract_dates,
    map_relationship_ids,
    neutralize_unmapped_remote_images,
)
from scripts.convert_taxonomy_html_descriptions import (
    HtmlToMarkdown,
    LinkResolver,
    canonical_taxonomy_id,
)


class ArticleHtmlConverterTests(unittest.TestCase):
    def test_empty_strong_element_preserves_text_separation_without_empty_emphasis(self):
        resolver = LinkResolver({}, "https://phdnews.ir/")
        parser = HtmlToMarkdown(resolver, "article:1982")
        parser.feed("<p>outside <strong> </strong> after</p>")
        parser.close()
        markdown = parser.finish()
        self.assertIn("outside   after", markdown)
        self.assertNotIn("****", markdown)

    def test_strong_inside_link_trims_link_label_without_losing_link_separator(self):
        resolver = LinkResolver(
            {"/channels/azad-university-phdtest/": ("category", "d4f307e7a3b0c673c578e8b955")},
            "https://phdnews.ir/",
        )
        parser = HtmlToMarkdown(resolver, "article:bef4")
        parser.feed(
            '<p>قبل <a href="/channels/azad-university-phdtest/"> '
            '<strong>اخبار دکتری آزاد </strong> </a> بعد</p>'
        )
        parser.close()
        markdown = parser.finish().strip()
        self.assertIn(
            "قبل [**اخبار دکتری آزاد**](phdnews://category/d4f307e7a3b0c673c578e8b955) بعد",
            markdown,
        )

    def test_strong_link_conversion_moves_boundary_space_and_trims_label(self):
        resolver = LinkResolver(
            {"/channels/azad-university-phdtest/": ("category", "d4f307e7a3b0c673c578e8b955")},
            "https://phdnews.ir/",
        )
        parser = HtmlToMarkdown(resolver, "article:bef4")
        parser.feed(
            '<p>صفحه مرتبط :<strong> <a href="/channels/azad-university-phdtest/">'
            ' اخبار دکتری آزاد </a> </strong></p>'
        )
        parser.close()
        markdown = parser.finish().strip()
        self.assertIn(
            "صفحه مرتبط : **[اخبار دکتری آزاد](phdnews://category/d4f307e7a3b0c673c578e8b955)**",
            markdown,
        )
        self.assertNotIn("** [اخبار", markdown)
        self.assertNotIn("آزاد ]", markdown)

    def test_tag_ids_are_remapped_through_extracted_taxonomy_records(self):
        record = {
            "id": "tag:old-one",
            "type": "tag",
            "schema_version": 1,
            "uri_locator": "/hashtags/example/",
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tag.md"
            path.write_text(
                "---\n" + json.dumps(record, ensure_ascii=False) + "\n---\n",
                encoding="utf-8",
            )
            mapping = build_tag_id_map([path])
        expected = canonical_taxonomy_id({
            "term_type": "hashtag",
            "term_uri": "/hashtags/example/",
        })
        self.assertEqual(mapping["tag:old-one"], expected)

    def test_duplicate_extracted_tag_ids_with_conflicting_uris_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "a.md"
            second = Path(directory) / "b.md"
            for path, uri in ((first, "/hashtags/one/"), (second, "/hashtags/two/")):
                record = {
                    "id": "tag:old-one",
                    "type": "tag",
                    "schema_version": 1,
                    "uri_locator": uri,
                }
                path.write_text(
                    "---\n" + json.dumps(record, ensure_ascii=False) + "\n---\n",
                    encoding="utf-8",
                )
            with self.assertRaises(ValueError):
                build_tag_id_map([first, second])

    def test_author_source_uri_alias_maps_to_canonical_author_record(self):
        authors = [{
            "id": "author:jsonld-58594465e409706e",
            "source_ids": [{
                "source": "p1458/phdnews",
                "namespace": "schema_org_person_uri",
                "value": "https://phdnews.ir/#/schema/person/f0b32410b095226c884700ebe0e738ac",
            }],
        }]
        mapping = build_author_id_map(authors)
        self.assertEqual(
            mapping["author:jsonld-f0b32410b095226c884700ebe0e738ac"],
            "author:jsonld-58594465e409706e",
        )

    def test_relationship_mapping_rejects_unknown_ids(self):
        self.assertEqual(
            map_relationship_ids(
                ["category:old"], {"category:old": "category:new"},
                "article:1982", "category",
            ),
            ["category:new"],
        )
        with self.assertRaises(ValueError):
            map_relationship_ids(
                ["category:missing"], {}, "article:1982", "category"
            )

    def test_jsonld_publication_dates_are_extracted(self):
        raw = json.dumps({
            "@graph": [{
                "@type": "WebPage",
                "datePublished": "2022-01-15T13:55:14+00:00",
                "dateModified": "2022-04-11T12:43:18+00:00",
            }]
        })
        front = {
            "legacy": {
                "raw_non_body_projection": {
                    "seo": {"sc": {"raw": raw}}
                }
            }
        }
        self.assertEqual(
            extract_dates(front),
            {
                "published_at": "2022-01-15T13:55:14+00:00",
                "modified_at": "2022-04-11T12:43:18+00:00",
            },
        )

    def test_article_record_is_clean_and_staged_as_markdown(self):
        raw = json.dumps({
            "@context": "https://schema.org",
            "@graph": [{
                "@type": "WebPage",
                "@id": "https://phdnews.ir/shared/1982/example/#webpage",
                "url": "https://phdnews.ir/shared/1982/example/",
                "datePublished": "2022-01-15T13:55:14+00:00",
                "dateModified": "2022-04-11T12:43:18+00:00",
            }]
        })
        front = {
            "id": "article:1982",
            "title": "عنوان",
            "slug": "example",
            "route": "/shared/1982/example/",
            "body_format": "legacy_html",
            "author_ids": ["author:one"],
            "category_ids": ["category:old"],
            "tag_ids": ["tag:old"],
            "seo": {
                "title": "عنوان سئو",
                "meta_description": "توضیح متا",
                "canonical_url": "https://phdnews.ir/shared/1982/عنوان/",
                "structured_data_raw": raw,
                "open_graph": {"title": "عنوان اجتماعی", "description": "شرح اجتماعی"},
                "twitter": {"title": "عنوان توییتر", "description": "شرح توییتر"},
                "breadcrumbs": [{"label": "خانه", "url": "/"}],
            },
            "legacy": {
                "raw_non_body_projection": {
                    "tags": {"nodes": [{"uri": "/hashtags/example/"}]},
                    "seo": {"sc": {"raw": raw}},
                    "sb": {"st": "خلاصه مقاله"},
                }
            },
            "provenance": {"origin": "legacy_migration"},
        }
        record, exceptions = build_article_record(
            front,
            "## متن مقاله\n",
            "content/articles/1982.md",
            {"category:old": "category:new"},
            {"tag:old": "tag:new"},
            {"author:one": "author:canonical"},
            {},
        )
        self.assertEqual(record["id"], "article:1982")
        self.assertEqual(record["body_format"], "markdown")
        self.assertEqual(record["body_grammar_version"], 1)
        self.assertEqual(record["status"], "draft")
        self.assertEqual(record["author_ids"], ["author:canonical"])
        self.assertEqual(record["category_ids"], ["category:new"])
        self.assertEqual(record["tag_ids"], ["tag:new"])
        self.assertEqual(record["published_at"], "2022-01-15T13:55:14+00:00")
        self.assertEqual(record["excerpt"], "خلاصه مقاله")
        self.assertEqual(record["seo"]["meta_description"], "توضیح متا")
        self.assertIn("%D8%B9%D9%86%D9%88%D8%A7%D9%86", record["seo"]["canonical_url"])
        self.assertEqual(record["seo"]["structured_data_raw"], raw)
        self.assertEqual(record["seo"]["breadcrumbs"], [{"label": "خانه", "url": "/"}])
        self.assertEqual(record["seo"]["open_graph"]["title"], "عنوان اجتماعی")
        self.assertEqual(record["seo"]["twitter"]["title"], "عنوان توییتر")
        self.assertFalse(record["extensions"]["migration"]["raw_schema_org_graph_excluded"])
        self.assertTrue(record["extensions"]["migration"]["raw_schema_org_graph_promoted_to_seo"])
        self.assertNotIn("legacy", record)
        self.assertEqual(exceptions, [])

    def test_clean_author_record_excludes_legacy_projection(self):
        record = clean_author_record({
            "id": "author:one",
            "type": "author",
            "schema_version": 1,
            "display_name": "نویسنده",
            "legacy": {"raw": {"private_projection": True}},
            "provenance": {"origin": "legacy_migration"},
        }, "content/authors/one.md")
        self.assertEqual(record["display_name"], "نویسنده")
        self.assertNotIn("legacy", record)

    def test_unmapped_remote_images_are_neutralized_as_links(self):
        source = (
            "![plain](https://cdn.example/plain.png)\n\n"
            "[![linked](https://cdn.example/linked.png)](https://social.example/post)\n\n"
            "![typed](phdnews://media/asset-1)"
        )
        expected = (
            "[plain](https://cdn.example/plain.png)\n\n"
            "[linked](https://social.example/post) ([image source](https://cdn.example/linked.png))\n\n"
            "![typed](phdnews://media/asset-1)"
        )
        self.assertEqual(neutralize_unmapped_remote_images(source), expected)


    def test_build_seo_rejects_invalid_structured_data_without_fabrication(self):
        front = {
            "seo": {
                "title": "عنوان",
                "structured_data_raw": json.dumps({
                    "@context": "https://schema.org",
                    "@graph": [{"@type": "WebPage"}],
                }),
            }
        }
        seo, exceptions = build_seo(front, {}, "article:1982")
        self.assertNotIn("structured_data_raw", seo)
        self.assertEqual(exceptions[0]["kind"], "invalid_schema_org_graph")
        self.assertIn("@id", exceptions[0]["reasons"][0])


if __name__ == "__main__":
    unittest.main()
