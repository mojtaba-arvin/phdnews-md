import unittest

from tools.migration.render_build_discussion_markdown import build_documents


def fixture():
    record = {
        "pk": "a1b2c3",
        "ct": "topic",
        "content": "<p>متن فارسی</p>\n",
        "prk": None,
        "hasParent": False,
        "dt": "2022-01-01T10:00:00+00:00",
        "hm": "10:00",
        "jd": "۱۱ دی ۱۴۰۰",
        "tags": {"nodes": []},
        "pf": {"pn": "Author"},
    }
    return {
        "summary": {
            "source_commit": "source-sha",
            "source_build_commit": "build-sha",
        },
        "relationship_observations": {
            "status_page_root": [
                {"status_key": "a1b2c3", "root_key": "a1b2c3"}
            ]
        },
        "entities": [
            {
                "permalink_key": "a1b2c3",
                "observations": [
                    {
                        "projection": "status",
                        "source": "gatsby-site/public/page-data/status/a1b2c3/page-data.json",
                        "record": record,
                    }
                ],
            }
        ],
    }


class DiscussionMarkdownRendererTests(unittest.TestCase):
    def test_preserves_html_body_and_unicode(self):
        rendered = build_documents(fixture())["a1b2c3"]
        self.assertTrue(rendered.endswith("<p>متن فارسی</p>\n"))

    def test_keeps_non_body_projection_in_json_metadata(self):
        rendered = build_documents(fixture())["a1b2c3"]
        self.assertIn('"hasParent": false', rendered)
        self.assertIn('"pn": "Author"', rendered)

    def test_body_is_not_duplicated_in_raw_projection(self):
        rendered = build_documents(fixture())["a1b2c3"]
        self.assertIn('"content_characters": 17', rendered)
        self.assertNotIn('"content": "<p>متن فارسی</p>', rendered)

    def test_rendering_is_deterministic(self):
        source = fixture()
        self.assertEqual(build_documents(source), build_documents(source))

    def test_rejects_unsafe_permalink_key(self):
        source = fixture()
        source["entities"][0]["permalink_key"] = "../escape"
        with self.assertRaises(ValueError):
            build_documents(source)

    def test_rejects_duplicate_permalink_key(self):
        source = fixture()
        source["entities"].append(source["entities"][0])
        with self.assertRaises(ValueError):
            build_documents(source)


if __name__ == "__main__":
    unittest.main()
