from pathlib import Path
import tempfile
import unittest

import scripts.phdnews_content as content


class SafeYamlFrontmatterTests(unittest.TestCase):
    def parse(self, frontmatter):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.md"
            path.write_text("---\n" + frontmatter.rstrip() + "\n---\n\nBody\n", encoding="utf-8")
            return content.parse_document(path)

    def test_yaml_12_frontmatter_preserves_timestamp_and_yaml_12_boolean_rules(self):
        record, body = self.parse(
            "id: article:yaml\n"
            "type: article\n"
            "schema_version: 1\n"
            "title: YAML story\n"
            "body_format: markdown\n"
            "published_at: 2026-12-18T12:00:00Z\n"
            "legacy_yes: yes\n"
            "enabled: true\n"
        )
        self.assertEqual(record["published_at"], "2026-12-18T12:00:00Z")
        self.assertEqual(record["legacy_yes"], "yes")
        self.assertIs(record["enabled"], True)
        self.assertEqual(body, "Body\n")

    def test_json_frontmatter_remains_supported(self):
        record, body = self.parse(
            '{"id":"article:json","type":"article","schema_version":1,'
            '"title":"JSON story","body_format":"markdown"}'
        )
        self.assertEqual(record["id"], "article:json")
        self.assertEqual(body, "Body\n")

    def test_duplicate_mapping_keys_are_rejected(self):
        with self.assertRaises(content.ContentError):
            self.parse("id: article:one\nid: article:two")

    def test_aliases_and_anchors_are_rejected(self):
        with self.assertRaises(content.ContentError):
            self.parse("base: &shared {title: story}\ncopy: *shared")

    def test_explicit_tags_are_rejected(self):
        with self.assertRaises(content.ContentError):
            self.parse("title: !custom story")

    def test_non_string_mapping_keys_are_rejected(self):
        with self.assertRaises(content.ContentError):
            self.parse("1: not-a-string-key")

    def test_merge_keys_are_rejected(self):
        with self.assertRaises(content.ContentError):
            self.parse("<<: {title: inherited}")

    def test_non_finite_numbers_are_rejected(self):
        with self.assertRaises(content.ContentError):
            self.parse("reading_time_minutes: .nan")


if __name__ == "__main__":
    unittest.main()
