import json
import unittest

from scripts.convert_article_html_to_markdown import (
    build_article_record,
    build_author_id_map,
    build_tag_id_map,
    clean_author_record,
    extract_dates,
    map_relationship_ids,
)
from scripts.convert_taxonomy_html_descriptions import canonical_taxonomy_id


class ArticleHtmlConverterTests(unittest.TestCase):
    def test_tag_ids_are_remapped_by_aligned_legacy_tag_nodes(self):
        front = {
            "id": "article:1982",
            "tag_ids": ["tag:old-one"],
            "legacy": {
                "raw_non_body_projection": {
                    "tags": {
                        "nodes": [{"uri": "/hashtags/example/"}]
                    }
                }
            },
        }
        mapping = build_tag_id_map([front], {"/hashtags/example/"})
        expected = canonical_taxonomy_id({
            "term_type": "hashtag",
            "term_uri": "/hashtags/example/",
        })
        self.assertEqual(mapping["tag:old-one"], expected)

    def test_tag_id_and_node_count_mismatch_is_rejected(self):
        front = {
            "id": "article:1982",
            "tag_ids": ["tag:old-one"],
            "legacy": {"raw_non_body_projection": {"tags": {"nodes": []}}},
        }
        with self.assertRaises(ValueError):
            build_tag_id_map([front], set())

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
            "@graph": [{
                "@type": "WebPage",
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
                "md": "توضیح",
                "ca": "https://phdnews.ir/shared/1982/example/",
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


if __name__ == "__main__":
    unittest.main()
