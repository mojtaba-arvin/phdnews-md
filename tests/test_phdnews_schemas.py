from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from scripts import phdnews_content


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas" / "phdnews"


def load_schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))


def envelope_registry() -> Registry:
    registry = Registry()
    for filename in ("record-envelope-v1.schema.json", "record-envelope-v2.schema.json"):
        envelope = load_schema(filename)
        registry = registry.with_resource(envelope["$id"], Resource.from_contents(envelope))
    return registry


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
            "media_v2": load_schema("media-asset-v2.schema.json"),
            "page": load_schema("page-definition-v1.schema.json"),
            "component": load_schema("component-definition-v1.schema.json"),
            "menu": load_schema("menu-v1.schema.json"),
            "advertiser": load_schema("advertiser-v1.schema.json"),
            "campaign": load_schema("campaign-v1.schema.json"),
            "creative": load_schema("creative-v1.schema.json"),
            "placement": load_schema("placement-v1.schema.json"),
            "design_token": load_schema("design-token-v1.schema.json"),
            "theme": load_schema("theme-v1.schema.json"),
            "responsive_contract": load_schema("responsive-contract-v1.schema.json"),
            "icon": load_schema("icon-v1.schema.json"),
            "icon_map": load_schema("icon-map-v1.schema.json"),
            "site_setting": load_schema("site-setting-v1.schema.json"),
            "migration_exception": load_schema("migration-exception-v1.schema.json"),
        }
        Draft202012Validator.check_schema(load_schema("record-envelope-v1.schema.json"))
        Draft202012Validator.check_schema(load_schema("record-envelope-v2.schema.json"))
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


    def test_taxonomy_seo_accepts_source_backed_social_and_structured_data_candidates(self):
        record = {
            "id": "category:legacy-seo-42",
            "type": "category",
            "schema_version": 1,
            "name": "Research",
            "slug": "research",
            "uri_locator": "/channels/research/",
            "seo": {
                "title": "Research news",
                "meta_description": "Source-backed category description",
                "canonical_url": "https://phdnews.ir/channels/research/",
                "open_graph": {
                    "title": "Research OG title",
                    "description": "Research OG description",
                    "image_url_candidate": "https://phdnews.ir/media/research.jpg",
                },
                "twitter": {
                    "title": "Research Twitter title",
                    "description": "Research Twitter description",
                },
                "schema_raw": '{"@context":"https://schema.org","@type":"CollectionPage"}',
            },
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(list(self.validator("taxonomy").iter_errors(record)), [])

    def test_taxonomy_seo_rejects_untyped_image_identity_and_unknown_social_fields(self):
        record = {
            "id": "tag:legacy-seo-43",
            "type": "tag",
            "schema_version": 1,
            "name": "Research",
            "seo": {
                "open_graph": {"image_id": "article:not-media"},
                "twitter": {"unreviewed_field": "not allowed"},
            },
            "provenance": self.editorial_provenance(),
        }
        self.assertTrue(list(self.validator("taxonomy").iter_errors(record)))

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

    def test_media_schema_v2_excludes_local_paths_and_legacy_provenance(self):
        record = {
            "id": "media_asset:01JIMAGE",
            "type": "media_asset",
            "schema_version": 2,
            "media_type": "image",
            "original_filename": "cover.webp",
            "mime_type": "image/webp",
            "byte_size": 1024,
            "sha256": "a" * 64,
            "git_blob_sha1": "b" * 40,
            "variants": [{"rendition": "640x360", "mime_type": "image/webp"}],
            "provenance": self.editorial_provenance(),
        }
        validator = self.validator("media_v2")
        self.assertEqual(list(validator.iter_errors(record)), [])
        for field in ("asset_path", "legacy"):
            invalid = dict(record, **{field: "migration/assets/local.webp"})
            self.assertTrue(list(validator.iter_errors(invalid)), field)
        invalid_provenance = dict(record, provenance={**record["provenance"], "source_path": "docs/image.webp"})
        self.assertTrue(list(validator.iter_errors(invalid_provenance)))
        invalid_variant = dict(record, variants=[{"rendition": "640x360", "asset_path": "assets/local.webp"}])
        self.assertTrue(list(validator.iter_errors(invalid_variant)))

    def test_canonical_media_validation_dispatches_by_schema_version(self):
        schemas, registry = phdnews_content.load_schema_registry()
        record = {
            "id": "media_asset:01JIMAGE",
            "type": "media_asset",
            "schema_version": 2,
            "media_type": "image",
            "original_filename": "cover.webp",
            "mime_type": "image/webp",
            "provenance": self.editorial_provenance(),
        }
        self.assertEqual(phdnews_content.validate_record(record, "media.md", schemas, registry), [])
        self.assertIn(("media_asset", 2), schemas)

    def test_page_definition_is_registered_for_canonical_database_validation(self):
        schemas, _registry = phdnews_content.load_schema_registry()
        self.assertIn("page_definition", schemas)
        self.assertEqual(schemas["page_definition"]["$id"], "urn:phdnews:schema:page-definition:v1")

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


    def test_advertising_design_and_site_schema_contracts(self):
        base = {"schema_version": 1, "provenance": self.editorial_provenance()}
        fixtures = {
            "advertiser": {**base, "id": "advertiser:provisional-1", "type": "advertiser", "display_name": "Legacy advertiser", "identity_status": "provisional"},
            "campaign": {**base, "id": "campaign:legacy-1", "type": "campaign", "status": "unknown"},
            "creative": {**base, "id": "creative:legacy-1", "type": "creative", "creative_kind": "html", "html": "<div>legacy</div>", "html_trust": "untrusted"},
            "placement": {**base, "id": "placement:legacy-1", "type": "placement", "slot_key": "article.sidebar", "status": "active"},
            "design_token": {**base, "id": "design_token:color-primary", "type": "design_token", "token_name": "color.primary", "category": "color", "value": "#123456"},
            "theme": {**base, "id": "theme:default", "type": "theme", "name": "Default", "mode": "light", "token_values": [{"token_id": "design_token:color-primary", "value": "#123456"}]},
            "responsive_contract": {**base, "id": "responsive_contract:mobile", "type": "responsive_contract", "name": "Mobile layout", "scope": "navigation", "breakpoint_ids": ["design_token:breakpoint.max-width-600px"], "rules": [{"id": "menu-mobile", "state": "active", "query": "@media (max-width: 600px)", "source_path": "styles/menu.scss", "line_start": 10, "line_end": 15, "breakpoint_ids": ["design_token:breakpoint.max-width-600px"]}]},
            "icon": {**base, "id": "icon:search", "type": "icon", "name": "Search", "source_kind": "svg_asset", "asset_path": "assets/icons/search.svg"},
            "icon_map": {**base, "id": "icon_map:navigation", "type": "icon_map", "mappings": [{"semantic_key": "navigation.search", "icon_id": "icon:search"}]},
            "site_setting": {**base, "id": "site_setting:site-title", "type": "site_setting", "key": "site.title", "value_type": "string", "value": "PhDNews"},
            "migration_exception": {**base, "id": "migration_exception:taxonomy-unknown-1", "type": "migration_exception", "disposition": "unavailable", "reason": "Source identity is not present in the pinned snapshot", "resolution_status": "open"},
        }
        for name, record in fixtures.items():
            with self.subTest(schema=name):
                self.assertEqual(list(self.validator(name).iter_errors(record)), [])

    def test_html_creative_must_remain_explicitly_untrusted(self):
        record = {"id": "creative:legacy-2", "type": "creative", "schema_version": 1,
                  "creative_kind": "html", "html": "<script>unsafe</script>",
                  "provenance": self.editorial_provenance()}
        self.assertTrue(list(self.validator("creative").iter_errors(record)))

    def test_icon_map_rejects_non_icon_target(self):
        record = {"id": "icon_map:bad", "type": "icon_map", "schema_version": 1,
                  "mappings": [{"semantic_key": "search", "icon_id": "article:wrong"}],
                  "provenance": self.editorial_provenance()}
        self.assertTrue(list(self.validator("icon_map").iter_errors(record)))


if __name__ == "__main__":
    unittest.main()
