import unittest

from tools.migration.render_build_discussion_markdown import build_documents, build_thread_index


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
            "container_permalink_key": "964e",
            "container_uri": "/shared/964e/topics/",
            "container_title": "Discussion container",
            "container_content_present": False,
            "container_comment_count": 1,
        },
        "relationship_observations": {
            "status_page_root": [
                {"status_key": "a1b2c3", "root_key": "a1b2c3", "source_payload_path": "status/a1b2c3/page-data.json"}
            ],
            "parent": [],
            "commented_on": [{"from": "a1b2c3", "to": "964e", "target_uri": "/shared/964e/topics/"}],
            "all_comments_children": [],
            "all_comments_nested_replies": []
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



    def test_empty_thread_is_preserved(self):
        index = build_thread_index(fixture())
        self.assertEqual(index["summary"]["empty_threads"], 1)
        self.assertEqual(index["roots"][0]["children"], [])

    def test_nested_reply_order_and_depth_are_preserved(self):
        source = fixture()
        root = source["entities"][0]
        child_record = dict(root["observations"][0]["record"], pk="d4e5f6", prk="a1b2c3", hasParent=True, ct="comment")
        nested_record = dict(root["observations"][0]["record"], pk="b7c8d9", prk="d4e5f6", hasParent=True, ct="comment")
        source["entities"].extend([
            {"permalink_key": "d4e5f6", "observations": [{"projection": "status", "source": "status/d4e5f6/page-data.json", "record": child_record}]},
            {"permalink_key": "b7c8d9", "observations": [{"projection": "status", "source": "status/b7c8d9/page-data.json", "record": nested_record}]},
        ])
        source["relationship_observations"]["status_page_root"].extend([
            {"status_key": "d4e5f6", "root_key": "a1b2c3", "source_payload_path": "status/d4e5f6/page-data.json"},
            {"status_key": "b7c8d9", "root_key": "a1b2c3", "source_payload_path": "status/b7c8d9/page-data.json"},
        ])
        source["relationship_observations"]["parent"].extend([
            {"from": "d4e5f6", "to": "a1b2c3", "projection": "status", "source_payload_path": "status/d4e5f6/page-data.json"},
            {"from": "b7c8d9", "to": "d4e5f6", "projection": "status", "source_payload_path": "status/b7c8d9/page-data.json"},
        ])
        source["relationship_observations"]["commented_on"].extend([
            {"from": "d4e5f6", "to": "964e", "target_uri": "/shared/964e/topics/"},
            {"from": "b7c8d9", "to": "964e", "target_uri": "/shared/964e/topics/"},
        ])
        source["relationship_observations"]["all_comments_children"].extend([
            {"pk": "d4e5f6", "parent": "a1b2c3", "path": "status/a1b2c3/page-data.json"},
            {"pk": "b7c8d9", "parent": "d4e5f6", "path": "status/d4e5f6/page-data.json"},
        ])
        source["relationship_observations"]["all_comments_nested_replies"].append(
            {"pk": "b7c8d9", "parent": "d4e5f6", "path": "status/a1b2c3/page-data.json"}
        )
        index = build_thread_index(source)
        by_key = {entry["permalink_key"]: entry for entry in index["entries"]}
        self.assertEqual(by_key["d4e5f6"]["thread_depth"], 1)
        self.assertEqual(by_key["b7c8d9"]["thread_depth"], 2)
        self.assertEqual(index["summary"]["nested_replies"], 1)

    def test_missing_body_and_author_are_explicit(self):
        source = fixture()
        record = source["entities"][0]["observations"][0]["record"]
        record.pop("content")
        record["usr"] = {"node": {"fn": None}}
        entry = build_thread_index(source)["entries"][0]
        self.assertEqual(entry["body_content_state"], "unavailable")
        self.assertEqual(entry["author_projection_status"], "unavailable")

    def test_malformed_parent_relationship_is_rejected(self):
        source = fixture()
        source["relationship_observations"]["parent"].append(
            {"from": "a1b2c3", "to": "missing", "projection": "status", "source_payload_path": "status/a1b2c3/page-data.json"}
        )
        with self.assertRaisesRegex(ValueError, "missing discussion entity"):
            build_thread_index(source)

    def test_missing_comment_target_is_rejected(self):
        source = fixture()
        source["relationship_observations"]["commented_on"] = []
        with self.assertRaisesRegex(ValueError, "commented_on coverage"):
            build_thread_index(source)


if __name__ == "__main__":
    unittest.main()
