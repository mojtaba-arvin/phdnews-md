from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas" / "phdnews"


def load_schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))


def envelope_registry() -> Registry:
    envelope = load_schema("record-envelope-v1.schema.json")
    resource = Resource.from_contents(envelope)
    return Registry().with_resource(envelope["$id"], resource)


class PhdNewsSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.registry = envelope_registry()
        cls.schemas = {
            "article": load_schema("article-v1.schema.json"),
            "discussion": load_schema("discussion-entry-v1.schema.json"),
            "relationship": load_schema("relationship-v1.schema.json"),
            "block": load_schema("block-v1.schema.json"),
        }
        Draft202012Validator.check_schema(load_schema("record-envelope-v1.schema.json"))
        for schema in cls.schemas.values():
            Draft202012Validator.check_schema(schema)

    def validator(self, name: str) -> Draft202012Validator:
        return Draft202012Validator(
            self.schemas[name],
            registry=self.registry,
            format_checker=FormatChecker(),
        )

    def editorial_provenance(self) -> dict:
        return {
            "origin": "editorial",
            "recorded_at": "2026-12-14T00:00:00Z",
        }

    def test_article_frontmatter_accepts_stable_identity_and_body_contract(self):
        record = {
            "id": "article:01JEXAMPLE",
            "type": "article",
            "schema_version": 1,
            "body_grammar_version": 1,
            "title": "Example story",
            "body_format": "markdown",
            "provenance": self.editorial_provenance(),
            "author_ids": ["author:01JAUTHOR"],
            "tag_ids": ["tag:legacy-123"],
        }
        self.assertEqual(list(self.validator("article").iter_errors(record)), [])

    def test_article_rejects_unknown_top_level_fields(self):
        record = {
            "id": "article:01JEXAMPLE",
            "type": "article",
            "schema_version": 1,
            "title": "Example story",
            "body_format": "markdown",
            "provenance": self.editorial_provenance(),
            "unmapped_guess": "must not silently become canonical",
        }
        self.assertTrue(list(self.validator("article").iter_errors(record)))

    def test_discussion_allows_unexposed_author_identity_without_name_join(self):
        record = {
            "id": "discussion_entry:017110",
            "type": "discussion_entry",
            "schema_version": 1,
            "permalink_key": "017110",
            "body_format": "legacy_html",
            "author": {
                "identity_status": "not_exposed",
                "display_name": "مجتبی",
                "profile_projection": {"profile_name": "مجتبی"},
            },
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(list(self.validator("discussion").iter_errors(record)), [])

    def test_relationship_requires_typed_endpoints(self):
        record = {
            "id": "relationship:01JEDGE",
            "type": "relationship",
            "schema_version": 1,
            "relationship_type": "article_author",
            "from": {"id": "article:01JARTICLE", "type": "article"},
            "to": {"id": "author:01JAUTHOR", "type": "author"},
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(list(self.validator("relationship").iter_errors(record)), [])

    def test_image_block_requires_media_asset_identity(self):
        block = {
            "block_type": "image",
            "version": 1,
            "props": {
                "media_id": "media_asset:01JIMAGE",
                "alt": "Example image",
            },
        }
        self.assertEqual(list(self.validator("block").iter_errors(block)), [])

    def test_image_block_rejects_wrong_media_type_and_unknown_props(self):
        block = {
            "block_type": "image",
            "version": 1,
            "props": {
                "media_id": "article:01JARTICLE",
                "unexpected": True,
            },
        }
        self.assertTrue(list(self.validator("block").iter_errors(block)))

    def test_legacy_html_block_is_explicitly_untrusted(self):
        accepted = {
            "block_type": "legacy_html",
            "version": 1,
            "props": {"html": "<p>legacy</p>", "trust": "untrusted"},
        }
        rejected = {
            "block_type": "legacy_html",
            "version": 1,
            "props": {"html": "<script>alert(1)</script>", "trust": "trusted"},
        }
        self.assertEqual(list(self.validator("block").iter_errors(accepted)), [])
        self.assertTrue(list(self.validator("block").iter_errors(rejected)))


if __name__ == "__main__":
    unittest.main()
