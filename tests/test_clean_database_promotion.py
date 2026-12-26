from __future__ import annotations

import tempfile
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import phdnews_content as content
from scripts.promote_clean_database_records import (
    PromotionError,
    apply_plan,
    build_plan,
    check_plan,
    safe_article_converter_version_update,
    safe_media_derivative_enrichment,
    safe_markdown_emphasis_normalization,
)
from scripts.convert_taxonomy_html_descriptions import canonical_taxonomy_id


class CleanDatabasePromotionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for directory in (
            "content/taxonomies/tags",
            "content/taxonomies/categories",
            "content/media-assets",
            "migration/intermediate/markdown-converted/taxonomies/tags",
            "migration/intermediate/markdown-converted/taxonomies/categories",
            "migration/intermediate/markdown-converted/articles",
            "migration/intermediate/markdown-converted/authors",
            "database/records/articles",
            "database/records/authors",
            "database/records/media",
            "database/records/taxonomy/tags",
            "database/records/taxonomy/categories",
            "database/relationships",
            "schemas/phdnews",
        ):
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        for name in (
            "record-envelope-v1.schema.json",
            "article-v1.schema.json",
            "author-v1.schema.json",
            "media-asset-v1.schema.json",
            "discussion-entry-v1.schema.json",
            "taxonomy-term-v1.schema.json",
            "relationship-v1.schema.json",
            "page-definition-v1.schema.json", "menu-v1.schema.json", "icon-v1.schema.json",
            "icon-map-v1.schema.json", "migration-exception-v1.schema.json",
            "design-token-v1.schema.json", "theme-v1.schema.json", "responsive-contract-v1.schema.json", "creative-v1.schema.json", "placement-v1.schema.json", "site-setting-v1.schema.json",
        ):
            (self.root / "schemas/phdnews" / name).write_bytes((content.SCHEMAS / name).read_bytes())
        self.patchers = [
            patch.object(content, "ROOT", self.root),
            patch.object(content, "CONTENT", self.root / "database/records"),
            patch.object(content, "RELATIONSHIPS", self.root / "database/relationships"),
            patch.object(content, "SCHEMAS", self.root / "schemas/phdnews"),
        ]
        for item in self.patchers:
            item.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(lambda: [item.stop() for item in reversed(self.patchers)])
        self.provenance = {"origin": "editorial", "recorded_at": "2026-12-18T00:00:00Z"}
        self.tag_id = canonical_taxonomy_id({"term_type": "hashtag", "term_uri": "/hashtags/example/"})
        self.tag_suffix = self.tag_id.split(":", 1)[1]
        self.write_source_taxonomy()
        self.write_staged_core_records()


    def test_curated_taxonomy_allows_only_strong_boundary_restoration_and_link_trimming(self):
        ticks = chr(96) * 3
        previous = f"text ** linked phrase ** and **bold**\n\n{ticks}md\n** literal code **\n{ticks}\n"
        current = f"text  **linked phrase**  and **bold**\n\n{ticks}md\n** literal code **\n{ticks}\n"
        self.assertTrue(safe_markdown_emphasis_normalization(previous, current))
        self.assertTrue(safe_markdown_emphasis_normalization(
            "text ** ** after", "text   after"
        ))
        self.assertTrue(safe_markdown_emphasis_normalization(
            "word****after", "word after"
        ))
        self.assertTrue(safe_markdown_emphasis_normalization(
            "**نمره **TOFEL IBT****", "**نمره TOFEL IBT**"
        ))
        self.assertTrue(safe_markdown_emphasis_normalization(
            "****[link](https://example.test)****",
            "**[link](https://example.test)**",
        ))
        self.assertTrue(safe_markdown_emphasis_normalization(
            "word**bold**next", "word **bold** next"
        ))
        self.assertTrue(safe_markdown_emphasis_normalization(
            "text **[ link ](https://example.test)**",
            "text **[link](https://example.test)**",
        ))
        self.assertTrue(safe_markdown_emphasis_normalization(
            "text [**bold label **](https://example.test)",
            "text [**bold label**](https://example.test)",
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            "Label: **[link](https://example.test)**",
            "Label:**[link](https://example.test)**",
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            "text **two words** after", "text **twowords** after"
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            "text **[link](https://a.example)**",
            "text **[link](https://b.example)**",
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            "label [link](https://example.test)",
            "label[link](https://example.test)",
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            f"inline {ticks} [ label ](https://example.test) {ticks}",
            f"inline {ticks}[label](https://example.test){ticks}",
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            f"{ticks}md\n** literal code **\n{ticks}",
            f"{ticks}md\n**literal code **\n{ticks}",
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            "    ** literal code **\n", "    **literal code **\n"
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            "outside **bold** after ", "outside **bold** after"
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            "outside **bold** after text", "outside **bold** after  text"
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            previous, current.replace("linked phrase", "different phrase")
        ))


    def write_document(self, relative_path: str, record: dict, body: str = ""):
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content.serialize_document(record, body), encoding="utf-8")
        return path

    def write_source_taxonomy(self):
        source = {
            "id": "tag:source-example",
            "type": "tag",
            "schema_version": 1,
            "name": "Example tag",
            "slug": "example",
            "uri_locator": "/hashtags/example/",
            "seo": {"title": "Example SEO title", "schema_raw": "{\"raw\":true}"},
            "source_ids": [{"source": "p1458/phdnews", "namespace": "build_uri_locator",
                            "value": "/hashtags/example/"}],
            "identifiers": [{"scheme": "legacy_build_uri", "value": "/hashtags/example/",
                             "preferred": True}],
            "provenance": self.provenance,
            "legacy": {"raw_projection": {"must": "not be promoted"}},
        }
        self.write_document("content/taxonomies/tags/source.md", source)
        (self.root / "migration/intermediate/markdown-converted/taxonomies/tags" /
         f"{self.tag_suffix}.md").write_text("[article](phdnews://article/story)\n", encoding="utf-8")

    def write_staged_core_records(self):
        author = {
            "id": "author:one", "type": "author", "schema_version": 1,
            "display_name": "Example Author", "identity_status": "source_id_verified",
            "provenance": self.provenance,
        }
        media = {
            "id": "media_asset:image-one", "type": "media_asset", "schema_version": 1,
            "media_type": "image", "provenance": self.provenance,
        }
        article = {
            "id": "article:story", "type": "article", "schema_version": 1,
            "title": "Example story", "body_format": "markdown",
            "author_ids": ["author:one"], "tag_ids": [self.tag_id],
            "media_ids": ["media_asset:image-one"], "provenance": self.provenance,
        }
        self.write_document("migration/intermediate/markdown-converted/authors/one.md", author)
        self.write_document("content/media-assets/image-one.md", media)
        self.write_document("migration/intermediate/markdown-converted/articles/story.md",
                            article, f"[tag](phdnews://tag/{self.tag_suffix})")

    def test_dry_run_plans_all_core_records_without_writing(self):
        report, outputs, actions = build_plan(self.root)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["canonical_record_count_after"], 4)
        self.assertEqual(actions, {"create": 4})
        self.assertEqual(len(outputs), 4)
        self.assertEqual(list((self.root / "database/records").rglob("*.md")), [])

    def test_write_then_check_is_deterministic_and_idempotent(self):
        report, outputs, actions = build_plan(self.root)
        report_path = self.root / "migration/reconciliation/clean-database-promotion.json"
        apply_plan(report, outputs, report_path)
        second_report, second_outputs, second_actions = build_plan(self.root)
        self.assertEqual(second_report, report)
        self.assertEqual(second_actions, {"unchanged": 4})
        self.assertEqual(check_plan(second_report, second_outputs, report_path), [])

    def test_existing_curated_taxonomy_fields_are_preserved(self):
        existing = {
            "id": self.tag_id, "type": "tag", "schema_version": 1,
            "name": "Curated name", "slug": "curated",
            "uri_locator": "/hashtags/example/",
            "provenance": self.provenance,
        }
        self.write_document(f"database/records/taxonomy/tags/{self.tag_suffix}.md", existing)
        report, outputs, actions = build_plan(self.root)
        self.assertEqual(actions["update"], 1)
        rendered = outputs[self.root / f"database/records/taxonomy/tags/{self.tag_suffix}.md"]
        self.assertIn("Curated name", rendered)
        self.assertNotIn("Example tag", rendered)

    def test_unresolved_typed_body_link_aborts_before_any_write(self):
        article_path = self.root / "migration/intermediate/markdown-converted/articles/story.md"
        article, _body = content.parse_document(article_path)
        self.write_document(article_path.relative_to(self.root).as_posix(),
                            article, "[missing](phdnews://article/not-present)")
        with self.assertRaises(PromotionError):
            build_plan(self.root)
        self.assertEqual(list((self.root / "database/records").rglob("*.md")), [])

    def test_existing_article_allows_only_patch_converter_version_update(self):
        previous = {
            "id": "article:one",
            "type": "article",
            "provenance": {
                "mapping_rule_version": "article-canonicalization/2",
                "extractor_version": "article-html-to-markdown/0.2.1",
                "source_commit": "source-sha",
            },
        }
        current = {
            "id": "article:one",
            "type": "article",
            "provenance": {
                "mapping_rule_version": "article-canonicalization/2",
                "extractor_version": "article-html-to-markdown/0.2.2",
                "source_commit": "source-sha",
            },
        }
        self.assertTrue(safe_article_converter_version_update(previous, current))
        changed = dict(current)
        changed["title"] = "changed"
        self.assertFalse(safe_article_converter_version_update(previous, changed))

    def test_existing_article_allows_only_strong_boundary_whitespace_normalization(self):
        article = {
            "id": "article:story", "type": "article", "schema_version": 1,
            "title": "Example story", "body_format": "markdown",
            "author_ids": ["author:one"], "tag_ids": [self.tag_id],
            "media_ids": ["media_asset:image-one"], "provenance": self.provenance,
        }
        previous = "A ** linked phrase ** and **bold**"
        current = "A  **linked phrase**  and **bold**"
        self.write_document("database/records/articles/story.md", article, previous)
        self.write_document(
            "migration/intermediate/markdown-converted/articles/story.md",
            article, current
        )
        report, outputs, actions = build_plan(self.root)
        self.assertEqual(actions["update"], 1)
        rendered = outputs[self.root / "database/records/articles/story.md"]
        self.assertIn(current, rendered)
        self.assertNotIn(previous, rendered)

    def test_existing_article_rejects_whitespace_changes_outside_strong_boundaries(self):
        self.assertFalse(safe_markdown_emphasis_normalization(
            "word **bold** after ", "word **bold** after"
        ))
        self.assertFalse(safe_markdown_emphasis_normalization(
            "word **bold** after text", "word **bold** after  text"
        ))

    def test_existing_article_remote_images_are_neutralized_during_promotion(self):
        article = {
            "id": "article:story", "type": "article", "schema_version": 1,
            "title": "Example story", "body_format": "markdown",
            "author_ids": ["author:one"], "tag_ids": [self.tag_id],
            "media_ids": ["media_asset:image-one"], "provenance": self.provenance,
        }
        remote_body = "![remote](https://cdn.example/image.png)"
        self.write_document(
            "database/records/articles/story.md", article, remote_body
        )
        self.write_document(
            "migration/intermediate/markdown-converted/articles/story.md",
            article, remote_body
        )
        report, outputs, actions = build_plan(self.root)
        self.assertEqual(actions["update"], 1)
        rendered = outputs[self.root / "database/records/articles/story.md"]
        self.assertIn("[remote](https://cdn.example/image.png)", rendered)
        self.assertNotIn("![remote]", rendered)


    def test_existing_article_records_allow_only_verified_seo_enrichment(self):
        staged_path = self.root / "migration/intermediate/markdown-converted/articles/story.md"
        article, body = content.parse_document(staged_path)
        previous = dict(article)
        previous["provenance"] = {
            **self.provenance,
            "mapping_rule_version": "article-canonicalization/1",
            "extractor_version": "article-html-to-markdown/0.1.0",
        }
        previous["extensions"] = {
            "migration": {"raw_schema_org_graph_excluded": True}
        }
        previous["seo"] = {"title": "Example SEO title"}
        article["provenance"] = {
            **self.provenance,
            "mapping_rule_version": "article-canonicalization/2",
            "extractor_version": "article-html-to-markdown/0.2.0",
        }
        article["extensions"] = {
            "migration": {
                "raw_schema_org_graph_excluded": False,
                "raw_schema_org_graph_promoted_to_seo": True,
            }
        }
        article["seo"] = {
            "title": "Example SEO title",
            "meta_description": "Source-backed description",
            "canonical_url": "https://phdnews.ir/shared/story/",
            "structured_data_raw": json.dumps({
                "@context": "https://schema.org",
                "@graph": [{
                    "@type": "WebPage",
                    "@id": "https://phdnews.ir/shared/story/#webpage",
                }],
            }),
            "breadcrumbs": [{"label": "Home", "url": "/"}],
        }
        self.write_document("database/records/articles/story.md", previous, body)
        self.write_document(
            "migration/intermediate/markdown-converted/articles/story.md",
            article, body
        )
        report, outputs, actions = build_plan(self.root)
        self.assertEqual(actions["update"], 1)
        rendered = outputs[self.root / "database/records/articles/story.md"]
        self.assertIn("Source-backed description", rendered)
        self.assertIn("structured_data_raw", rendered)


    def test_only_seo_and_rss_site_settings_promote_to_canonical(self):
        settings = [
            ("siteurl", "siteUrl", "url", "https://phdnews.ir"),
            ("sitename", "siteName", "string", "پی اچ دی نیوز"),
            ("siteimage", "siteImage", "url", "https://phdnews.github.io/m/l/1024x576/phd-news-logo.png"),
            ("twittersite", "twitterSite", "string", "phdnews_ir"),
            ("instagram", "instagram", "url", "https://www.instagram.com/phdnews.ir/"),
            ("domain", "domain", "string", "phdnews.ir"),
            ("rssoutput", "rssOutput", "string", "rss.xml"),
            ("newsrssoutput", "newsRssOutput", "string", "rss-news.xml"),
            ("topicsrssoutput", "topicsRssOutput", "string", "rss-topics.xml"),
            ("repliesrssoutput", "repliesRssOutput", "string", "rss-replies.xml"),
            ("maxrssitems", "maxRssItems", "number", 5),
        ]
        for slug, key, value_type, value in settings:
            record = {
                "id": f"site_setting:{slug}",
                "type": "site_setting",
                "schema_version": 1,
                "key": key,
                "value_type": value_type,
                "value": value,
                "scope": "global",
                "status": "active",
                "provenance": self.provenance,
            }
            self.write_document(f"content/site-settings/{slug}.md", record, "")
        excluded = {
            "id": "site_setting:service-worker-contract",
            "type": "site_setting",
            "schema_version": 1,
            "key": "service_worker_contract",
            "value_type": "object",
            "value": {"legacy_runtime": "gatsby"},
            "scope": "global",
            "status": "active",
            "provenance": self.provenance,
        }
        self.write_document(
            "content/site-settings/service-worker-contract.md", excluded, ""
        )
        report, outputs, actions = build_plan(self.root)
        self.assertEqual(report["source_counts"]["site_settings"], 11)
        self.assertEqual(report["canonical_counts_after"]["site_setting"], 11)
        self.assertEqual(actions["create"], 15)
        self.assertIn(
            self.root / "database/records/site-settings/siteurl.md", outputs
        )
        self.assertNotIn(
            self.root / "database/records/site-settings/service-worker-contract.md",
            outputs,
        )


    def test_existing_media_record_allows_only_verified_generated_jpeg_enrichment(self):
        media_id = "12345678-1234-1234-1234-123456789012"
        missing = f"docs/i/{media_id}/500x889/sample.jpg"
        webp = f"docs/i/{media_id}/500x889/sample.webp"
        generated_path = (
            f"migration/assets/generated/content-media-fallbacks/{media_id}/500x889/sample.jpg"
        )
        source_asset = f"migration/assets/legacy/phdnews-m/{webp}"
        original_variant = {
            "rendition": "640x360",
            "asset_path": "migration/assets/legacy/phdnews-m/docs/i/12345678-1234-1234-1234-123456789012/640x360/sample.jpg",
            "mime_type": "image/jpeg",
            "byte_size": 100,
            "git_blob_sha1": "a" * 40,
            "width": 640,
            "height": 360,
        }
        missing_variant = {
            "source_path": missing,
            "occurrences": 14,
            "fallback_source_path": webp,
            "fallback_asset_path": source_asset,
            "fallback_blob_sha1": "b" * 40,
            "browser_coverage": "webp_capable_browsers_only",
            "disposition": "same_identity_webp_only_fallback",
        }
        previous = {
            "id": "media_asset:12345678-1234-1234-1234-123456789012",
            "type": "media_asset",
            "schema_version": 1,
            "media_type": "image",
            "provenance": self.provenance,
            "variants": [original_variant],
            "legacy": {
                "source_repository": "phdnews/m",
                "missing_exact_variants": [missing_variant],
            },
        }
        generated = {
            "asset_path": generated_path,
            "mime_type": "image/jpeg",
            "byte_size": 1234,
            "sha256": "c" * 64,
            "git_blob_sha1": "d" * 40,
            "width": 500,
            "height": 889,
            "source_asset_path": source_asset,
            "source_sha256": "e" * 64,
            "source_git_blob_sha1": "f" * 40,
            "source_size_bytes": 14774,
            "encoder": {"name": "Pillow", "version": "13.0.0"},
            "browser_coverage": "all_browsers",
            "disposition": "generated_jpeg_derivative",
        }
        current = json.loads(json.dumps(previous))
        current["variants"].append({
            "rendition": "500x889-generated-jpeg-fallback",
            "asset_path": generated_path,
            "mime_type": "image/jpeg",
            "byte_size": generated["byte_size"],
            "sha256": generated["sha256"],
            "git_blob_sha1": generated["git_blob_sha1"],
            "width": 500,
            "height": 889,
        })
        current["legacy"]["missing_exact_variants"][0]["generated_fallback"] = generated
        current["legacy"]["missing_exact_variants"][0]["resolution_status"] = (
            "resolved_with_generated_jpeg_and_webp_fallbacks"
        )
        self.assertTrue(safe_media_derivative_enrichment(previous, current))

        self.write_document("database/records/media/12345678-1234-1234-1234-123456789012.md", previous)
        self.write_document("content/media-assets/12345678-1234-1234-1234-123456789012.md", current)
        report, outputs, actions = build_plan(self.root)
        self.assertEqual(actions["update"], 1)
        rendered = outputs[self.root / "database/records/media/12345678-1234-1234-1234-123456789012.md"]
        self.assertIn("500x889-generated-jpeg-fallback", rendered)
        self.assertIn(generated_path, rendered)

    def test_media_derivative_enrichment_rejects_changed_source_or_original_variants(self):
        previous = {
            "id": "media_asset:12345678-1234-1234-1234-123456789012",
            "type": "media_asset",
            "variants": [],
            "legacy": {"missing_exact_variants": [{
                "source_path": "docs/i/12345678-1234-1234-1234-123456789012/500x889/sample.jpg",
                "fallback_source_path": "docs/i/12345678-1234-1234-1234-123456789012/500x889/sample.webp",
            }]},
        }
        current = json.loads(json.dumps(previous))
        current["variants"] = [{
            "rendition": "500x889-generated-jpeg-fallback",
            "asset_path": "migration/assets/generated/content-media-fallbacks/12345678-1234-1234-1234-123456789012/500x889/sample.jpg",
            "mime_type": "image/jpeg",
            "byte_size": 10,
            "sha256": "a" * 64,
            "git_blob_sha1": "b" * 40,
            "width": 500,
            "height": 889,
        }]
        current["legacy"]["missing_exact_variants"][0]["generated_fallback"] = {
            "asset_path": current["variants"][0]["asset_path"],
            "mime_type": "image/jpeg",
            "byte_size": 10,
            "sha256": "a" * 64,
            "git_blob_sha1": "b" * 40,
            "width": 500,
            "height": 889,
            "source_asset_path": "migration/assets/legacy/phdnews-m/docs/i/12345678-1234-1234-1234-123456789012/500x889/sample.webp",
            "source_sha256": "c" * 64,
            "source_git_blob_sha1": "d" * 40,
            "source_size_bytes": 100,
            "encoder": {"version": "13.0.0"},
            "browser_coverage": "all_browsers",
            "disposition": "generated_jpeg_derivative",
        }
        current["legacy"]["missing_exact_variants"][0]["resolution_status"] = (
            "resolved_with_generated_jpeg_and_webp_fallbacks"
        )
        self.assertTrue(safe_media_derivative_enrichment(previous, current))
        tampered = json.loads(json.dumps(current))
        tampered["legacy"]["missing_exact_variants"][0]["generated_fallback"]["source_git_blob_sha1"] = "not-a-sha"
        self.assertFalse(safe_media_derivative_enrichment(previous, tampered))
        tampered = json.loads(json.dumps(current))
        tampered["variants"][0]["asset_path"] = "migration/assets/generated/content-media-fallbacks/12345678-1234-1234-1234-123456789012/640x360/sample.jpg"
        self.assertFalse(safe_media_derivative_enrichment(previous, tampered))

if __name__ == "__main__":
    unittest.main()
