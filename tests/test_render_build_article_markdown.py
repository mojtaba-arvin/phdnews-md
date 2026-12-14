import json
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/migration"))

from render_build_article_markdown import render_record, render_records, run


class RenderArticleMarkdownTests(unittest.TestCase):
    def record(self, key="ab12"):
        return {
            "source_repository": "p1458/phdnews",
            "source_commit": "source-sha",
            "build_commit": "build-sha",
            "source_payload_path": "gatsby-site/public/page-data/shared/ab12/example/page-data.json",
            "page_context": {"id": "gatsby-id"},
            "permalink_key": key,
            "slug": "example",
            "uri": "/shared/ab12/example/",
            "post": {
                "title": "Example: title",
                "dt": "2022-01-01T10:00:00Z",
                "ud": "2022-01-01",
                "hm": "10:00",
                "jd": "11 Dey 1400",
                "cc": None,
                "content": "<p>Exact HTML body</p>\n",
                "seo": {"schema": {"raw": "{\\\"@type\\\":\\\"NewsArticle\\\"}"}},
            },
        }

    def test_preserves_html_and_nested_raw_fields(self):
        filename, content = render_record(self.record())
        self.assertEqual(filename, "ab12.md")
        self.assertTrue(content.endswith("<p>Exact HTML body</p>\n"))
        self.assertIn('"schema"', content)
        self.assertIn('  permalink_key: "ab12"', content)
        self.assertIn("pending_database_reconciliation", content)
        self.assertIn("content_state: string", content)
        self.assertIn("content_characters: 23", content)

    def test_is_deterministic(self):
        record = self.record()
        self.assertEqual(render_record(record), render_record(record))

    def test_rejects_duplicate_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate article permalink key"):
            render_records([self.record(), self.record()])

    def test_rejects_unsafe_keys(self):
        with self.assertRaisesRegex(ValueError, "unsafe or missing"):
            render_record(self.record("../escape"))

    def test_check_mode_detects_and_then_accepts_exact_output(self):
        source = {"records": [self.record()]}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            input_path = root / "input.json"
            output_dir = root / "articles"
            input_path.write_text(json.dumps(source), encoding="utf-8")
            self.assertEqual(run(input_path, output_dir, check=True), 1)
            self.assertEqual(run(input_path, output_dir, check=False), 0)
            self.assertEqual(run(input_path, output_dir, check=True), 0)


if __name__ == "__main__":
    unittest.main()
