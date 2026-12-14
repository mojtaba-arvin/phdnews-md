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
            "author": load_schema("author-v1.schema.json"),
            "taxonomy": load_schema("taxonomy-term-v1.schema.json"),
            "media": load_schema("media-asset-v1.schema.json"),
            "page": load_schema("page-definition-v1.schema.json"),
            "component": load_schema("component-definition-v1.schema.json"),
            "menu": load_schema("menu-v1.schema.json"),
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


    def test_author_schema_keeps_identity_status_explicit(self):
        record = {
            "id": "author:legacy-123",
            "type": "author",
            "schema_version": 1,
            "display_name": "Example Author",
            "identity_status": "unresolved",
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(list(self.validator("author").iter_errors(record)), [])

    def test_taxonomy_schema_accepts_distinct_category_identity(self):
        record = {
            "id": "category:legacy-42",
            "type": "category",
            "schema_version": 1,
            "name": "Research",
            "slug": "research",
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(list(self.validator("taxonomy").iter_errors(record)), [])

    def test_media_schema_preserves_integrity_and_rendition_metadata(self):
        record = {
            "id": "media_asset:01JIMAGE",
            "type": "media_asset",
            "schema_version": 1,
            "media_type": "image",
            "original_filename": "cover.webp",
            "mime_type": "image/webp",
            "byte_size": 1024,
            "sha256": "a" * 64,
            "git_blob_sha1": "b" * 40,
            "asset_path": "assets/media/cover.webp",
            "variants": [{"rendition": "640x360", "asset_path": "assets/media/cover-640.webp"}],
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(list(self.validator("media").iter_errors(record)), [])

    def test_page_definition_requires_route_and_typed_layout(self):
        record = {
            "id": "page_definition:home",
            "type": "page_definition",
            "schema_version": 1,
            "route": "/",
            "layout_id": "layout:default",
            "template_id": "template:home",
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(list(self.validator("page").iter_errors(record)), [])

    def test_component_definition_requires_versioned_renderer_key(self):
        record = {
            "id": "component_definition:article-card",
            "type": "component_definition",
            "schema_version": 1,
            "component_version": 1,
            "renderer_key": "article.card",
            "props_schema": {"type": "object"},
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(list(self.validator("component").iter_errors(record)), [])

    def test_menu_requires_typed_destination_and_position(self):
        record = {
            "id": "menu:primary",
            "type": "menu",
            "schema_version": 1,
            "items": [{
                "id": "menu_item:home",
                "label": "Home",
                "position": 0,
                "destination": {"kind": "internal", "target_id": "page:home", "target_type": "page"}
            }],
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(list(self.validator("menu").iter_errors(record)), [])

if __name__ == "__main__":
    unittest.main()
