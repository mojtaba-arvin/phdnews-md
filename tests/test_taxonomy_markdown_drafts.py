from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_taxonomy_markdown_drafts import DraftError, parse_document, resolve_references, _load_schemas
from jsonschema import Draft202012Validator


class TaxonomyMarkdownParserTests(unittest.TestCase):
    def test_json_frontmatter_is_valid_yaml_subset(self):
        record, blocks = parse_document('---\n{"id":"tag:x","type":"tag","schema_version":1}\n---\nPlain text\n')
        self.assertEqual(record["id"], "tag:x")
        self.assertEqual(blocks, [])

    def test_duplicate_frontmatter_keys_are_rejected(self):
        with self.assertRaises(DraftError):
            parse_document('---\nid: tag:x\nid: tag:y\n---\n')

    def test_bom_and_crlf_are_rejected(self):
        with self.assertRaises(DraftError):
            parse_document('\ufeff---\nid: tag:x\n---\n')
        with self.assertRaises(DraftError):
            parse_document('---\r\nid: tag:x\r\n---\r\n')

    def test_yaml_aliases_anchors_and_tags_are_rejected(self):
        for source in (
            '---\nbase: &base {x: 1}\ncopy: *base\n---\n',
            '---\nvalue: !custom data\n---\n',
        ):
            with self.subTest(source=source), self.assertRaises(DraftError):
                parse_document(source)

    def test_non_finite_numbers_are_rejected(self):
        with self.assertRaises(DraftError):
            parse_document('---\nvalue: .nan\n---\n')

    def test_directive_order_and_props_are_preserved(self):
        source = '---\nid: article:x\ntype: article\nschema_version: 1\nbody_grammar_version: 1\n---\n::: quote\ntext: "first"\n:::\n\n::: image\nmedia_id: media_asset:x\nalt: cover\n:::\n'
        _, blocks = parse_document(source)
        self.assertEqual([item["block_type"] for item in blocks], ["quote", "image"])
        self.assertEqual(blocks[0]["props"]["text"], "first")

    def test_missing_and_nested_directives_are_rejected(self):
        for body in ("::: quote\ntext: hi\n", "::: quote\n::: image\n:::\n:::\n"):
            source = '---\nid: article:x\ntype: article\nschema_version: 1\nbody_grammar_version: 1\n---\n' + body
            with self.subTest(body=body), self.assertRaises(DraftError):
                parse_document(source)

    def test_escaped_delimiter_is_literal_text(self):
        source = '---\nid: article:x\ntype: article\nschema_version: 1\n---\n\\:::\n'
        _, blocks = parse_document(source)
        self.assertEqual(blocks, [])

    def test_directives_inside_fenced_code_are_not_parsed(self):
        source = '---\nid: article:x\ntype: article\nschema_version: 1\n---\n```markdown\n::: quote\ntext: code sample\n:::\n```\n'
        _, blocks = parse_document(source)
        self.assertEqual(blocks, [])

    def test_reference_resolver_uses_stable_ids_and_checks_target_types(self):
        records = [
            {"id": "category:one", "type": "category", "uri_locator": "/channels/one/"},
            {"id": "tag:two", "type": "tag", "uri_locator": "/hashtags/two/"},
            {"id": "tag:three", "type": "tag", "parent_ids": ["category:one"],
             "references": [{"target_id": "category:one", "target_type": "category"}]},
        ]
        result = resolve_references(records)
        self.assertEqual(result["unique_stable_ids"], 3)
        self.assertEqual(result["unresolved_internal_references"], [])
        self.assertEqual(result["wrong_type_internal_references"], [])

    def test_reference_resolver_reports_missing_and_wrong_type_targets(self):
        records = [
            {"id": "tag:one", "type": "tag",
             "parent_ids": ["category:missing"],
             "references": [{"target_id": "tag:one", "target_type": "category"}]},
        ]
        result = resolve_references(records)
        self.assertEqual(len(result["unresolved_internal_references"]), 1)
        self.assertEqual(len(result["wrong_type_internal_references"]), 1)

    def test_reference_resolver_never_uses_uri_locator_as_identity(self):
        records = [
            {"id": "category:one", "type": "category", "uri_locator": "/channels/one/"},
            {"id": "tag:two", "type": "tag", "references": [
                {"target_id": "/channels/one/", "target_type": "category"}
            ]},
        ]
        result = resolve_references(records)
        self.assertEqual(len(result["unresolved_internal_references"]), 1)



    def test_yaml_12_boolean_and_timestamp_resolution(self):
        record, _ = parse_document('---\nlegacy_word: on\nrecorded_at: 2026-12-14T00:00:00Z\nflag: true\n---\n')
        self.assertEqual(record["legacy_word"], "on")
        self.assertEqual(record["recorded_at"], "2026-12-14T00:00:00Z")
        self.assertIs(record["flag"], True)

    def test_duplicate_stable_ids_and_uri_locators_are_reported(self):
        records = [
            {"id": "tag:one", "type": "tag", "uri_locator": "/hashtags/one/"},
            {"id": "tag:one", "type": "tag", "uri_locator": "/hashtags/one/"},
        ]
        result = resolve_references(records)
        self.assertEqual(result["duplicate_stable_ids"], ["tag:one"])
        self.assertEqual(result["duplicate_uri_locators"], ["/hashtags/one/"])

    def test_existing_taxonomy_and_block_schemas_are_valid_draft_2020_12(self):
        schemas, registry = _load_schemas()
        self.assertIsInstance(schemas["taxonomy"], dict)
        self.assertIsInstance(schemas["block"], dict)
        Draft202012Validator.check_schema(schemas["taxonomy"])
        Draft202012Validator.check_schema(schemas["block"])

if __name__ == "__main__":
    unittest.main()
