from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import phdnews_content as content_module
from scripts import phdnews_content_request_preview as preview
from scripts import phdnews_content_request_validation as validation
from scripts import media_asset_manifest


def form_body(fields):
    sections = []
    for key, heading in validation.FORM_FIELDS.items():
        value = fields.get(key, "") or "_No response_"
        sections.append(f"### {heading}\n\n{value}")
    return "\n\n".join(sections)


class ContentRequestValidationTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        media_path = self.root / "assets" / "media" / "hero.jpg"
        media_path.parent.mkdir(parents=True, exist_ok=True)
        media_bytes = b"hero-image"
        media_path.write_bytes(media_bytes)
        self.root_patch = patch.object(content_module, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.addCleanup(self.tempdir.cleanup)
        self.set_build_path("assets/media/hero.jpg")
        self.body = (
            "## Main content\n\n"
            "A [source](https://example.com/source) and "
            "![hero](phdnews://media/hero)."
        )
        self.records = {
            "author:ada": (
                {"type": "author", "name": "Ada Lovelace", "slug": "ada"},
                "database/records/authors/ada.json",
                "",
            ),
            "category:science": (
                {"type": "category", "name": "Science"},
                "database/records/taxonomy/science.json",
                "",
            ),
            "media_asset:hero": (
                {
                    "id": "media_asset:hero",
                    "type": "media_asset",
                    "schema_version": 2,
                    "title": "Hero image",
                    "original_filename": "hero.jpg",
                    "byte_size": len(media_bytes),
                    "sha256": hashlib.sha256(media_bytes).hexdigest(),
                    "git_blob_sha1": hashlib.sha1(
                        b"blob " + str(len(media_bytes)).encode("ascii") + b"\0" + media_bytes
                    ).hexdigest(),
                    "source_url": "https://example.com/hero.jpg",
                    "alt_text": "Hero alt",
                    "caption": "Hero caption",
                    "rights": {"permission_status": "verified"},
                },
                "database/records/media/hero.json",
                "",
            ),
            "article:related": (
                {"type": "article", "title": "Related article", "slug": "related"},
                "database/records/articles/related.json",
                "",
            ),
        }
        self.request = {
            "operation": "create",
            "type": "article",
            "publication_intent": "draft",
            "request_summary": "A concise summary",
            "record": {
                "type": "article",
                "title": "Test article",
                "locale": "en",
                "summary": "A concise summary",
                "author_ids": ["author:ada"],
                "category_ids": ["category:science"],
                "media_ids": ["media_asset:hero"],
                "source_ids": [
                    {
                        "source": "Source Example",
                        "namespace": "url",
                        "value": "https://example.com/source",
                        "locator": "https://example.com/source",
                    }
                ],
                "references": [
                    {"target_type": "article", "target_id": "article:related"},
                ],
                "seo": {
                    "title": "SEO title",
                    "meta_description": "SEO description",
                    "canonical_url": "https://phdnews.ir/test",
                    "open_graph": {
                        "title": "OG title",
                        "description": "OG description",
                        "image_id": "media_asset:hero",
                    },
                    "twitter": {
                        "title": "TW title",
                        "description": "TW description",
                        "image_id": "media_asset:hero",
                    },
                },
            },
            "body": self.body,
        }
        self.fields = {
            "operation": "Create",
            "entity": "Article",
            "content_title": "Test article",
            "locale": "en",
            "summary": "A concise summary",
            "markdown_body": self.body,
            "author": "Ada Lovelace",
            "taxonomy": "Science",
            "related_content": "Related article",
            "media": "hero.jpg\nHero alt\nHero caption\nverified",
            "sources": "Source Example\nhttps://example.com/source",
            "seo": (
                "title: SEO title\n"
                "description: SEO description\n"
                "canonical_url: https://phdnews.ir/test\n"
                "open_graph.title: OG title\n"
                "open_graph.description: OG description\n"
                "open_graph.image: Hero image\n"
                "twitter.title: TW title\n"
                "twitter.description: TW description\n"
                "twitter.image: Hero image"
            ),
            "publication_intent": "Draft",
            "existing_reference": "",
            "validation_expectation": "",
        }

    def test_exact_issue_form_projection_passes(self):
        errors = validation.validate_issue_form_payload(
            form_body(self.fields), self.request, self.records
        )
        self.assertEqual(errors, [])

    def test_mismatched_fields_return_actionable_field_errors(self):
        fields = dict(self.fields)
        fields["content_title"] = "Different title"
        fields["publication_intent"] = "Ready for publication"
        errors = validation.validate_issue_form_payload(
            form_body(fields), self.request, self.records
        )
        self.assertTrue(any("Human-readable title or name" in error for error in errors))
        self.assertTrue(any("Publication intent" in error for error in errors))

    def test_markdown_body_parity_is_case_and_content_sensitive(self):
        fields = dict(self.fields)
        fields["markdown_body"] = self.body.replace("Main content", "main content")
        errors = validation.validate_issue_form_payload(
            form_body(fields), self.request, self.records
        )
        self.assertTrue(any("Complete Markdown content" in error for error in errors))

    def test_content_issue_requires_current_form_when_requested(self):
        errors = validation.validate_issue_form_payload(
            "A manually rewritten body with no form fields.",
            self.request,
            self.records,
            require_form=True,
        )
        self.assertTrue(any("missing the current Issue Form fields" in error for error in errors))

    def test_partial_reference_labels_do_not_match_canonical_records(self):
        fields = dict(self.fields)
        fields["author"] = "Lovelace"
        errors = validation.validate_issue_form_payload(
            form_body(fields), self.request, self.records
        )
        self.assertTrue(any("Author" in error for error in errors))

    def test_internal_record_ids_are_rejected_in_human_fields(self):
        fields = dict(self.fields)
        fields["author"] = "Ada Lovelace (author:ada)"
        errors = validation.validate_issue_form_payload(
            form_body(fields), self.request, self.records
        )
        self.assertTrue(any("internal record ID" in error for error in errors))

    def test_markdown_body_cannot_reuse_a_form_heading(self):
        body = form_body(self.fields) + "\n\n### Author\n\nA heading inside the article."
        _, errors = validation.parse_issue_form_fields(body)
        self.assertTrue(any("appears more than once" in error for error in errors))

    def test_legacy_issue_without_form_headings_is_not_reinterpreted(self):
        fields, errors = validation.parse_issue_form_fields("A legacy issue body.")
        self.assertIsNone(fields)
        self.assertEqual(errors, [])

    def test_preview_includes_per_link_and_media_validation(self):
        rendered = preview.render_preview(self.request, self.records)
        self.assertIn("Link and media validation", rendered)
        self.assertIn("syntax-valid; not fetched", rendered)
        self.assertIn("Hero image", rendered)
        self.assertIn("resolved", rendered)

    def test_unsafe_link_fails_before_preview(self):
        request = dict(self.request)
        request["body"] = "A [bad link](javascript:alert(1))."
        rows, errors = validation.build_link_media_validation_rows(request, self.records)
        self.assertTrue(errors)
        self.assertTrue(any(row["status"] == "error" for row in rows))
        with self.assertRaises(preview.PreviewError) as raised:
            preview.render_preview(request, self.records)
        self.assertIn("Link and media validation", str(raised.exception))
        self.assertIn("javascript:alert(1", str(raised.exception))

    def test_unresolved_typed_media_reference_fails(self):
        request = dict(self.request)
        request["body"] = "![missing](phdnews://media/missing)."
        _, errors = validation.build_link_media_validation_rows(request, self.records)
        self.assertTrue(any("does not resolve" in error for error in errors))

    def set_build_path(self, path):
        manifest_path = self.root / "migration/manifests/media-asset-build-inputs.json"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps({
            "schema_version": 1,
            "kind": "phdnews-media-asset-build-inputs",
            "assets": {
                "media_asset:hero": {
                    "build_inputs": {"primary_path": path, "variants": []},
                    "source_provenance": {},
                }
            },
        }), encoding="utf-8")
        media_asset_manifest.clear_media_manifest_cache()

    def test_external_image_url_is_rejected(self):
        request = dict(self.request)
        request["body"] = "![remote](https://example.com/remote.jpg)."
        rows, errors = validation.build_link_media_validation_rows(request, self.records)
        self.assertTrue(errors)
        self.assertTrue(any(row["kind"] == "media" and row["status"] == "error" for row in rows))

    def test_restricted_media_rights_block_publication(self):
        records = dict(self.records)
        asset, path, body = records["media_asset:hero"]
        restricted = dict(asset)
        restricted["rights"] = {"permission_status": "restricted"}
        records["media_asset:hero"] = (restricted, path, body)
        _, errors = validation.build_link_media_validation_rows(self.request, records)
        self.assertTrue(any("restricted rights" in error for error in errors))

    def test_missing_media_file_blocks_publication(self):
        records = dict(self.records)
        asset, path, body = records["media_asset:hero"]
        missing = dict(asset)
        self.set_build_path("assets/media/missing.jpg")
        records["media_asset:hero"] = (missing, path, body)
        _, errors = validation.build_link_media_validation_rows(self.request, records)
        self.assertTrue(any("does not exist" in error for error in errors))

    def test_media_digest_mismatch_blocks_publication(self):
        records = dict(self.records)
        asset, path, body = records["media_asset:hero"]
        mismatched = dict(asset)
        mismatched["sha256"] = "0" * 64
        records["media_asset:hero"] = (mismatched, path, body)
        _, errors = validation.build_link_media_validation_rows(self.request, records)
        self.assertTrue(any("sha256 mismatch" in error for error in errors))

    def test_media_path_traversal_is_rejected(self):
        records = dict(self.records)
        asset, path, body = records["media_asset:hero"]
        escaped = dict(asset)
        self.set_build_path("../outside.jpg")
        records["media_asset:hero"] = (escaped, path, body)
        _, errors = validation.build_link_media_validation_rows(self.request, records)
        self.assertTrue(any("escapes the repository root" in error for error in errors))

    def test_unknown_media_rights_are_visible_as_warning(self):
        records = dict(self.records)
        asset, path, body = records["media_asset:hero"]
        unverified = dict(asset)
        unverified["rights"] = {"permission_status": "unknown"}
        records["media_asset:hero"] = (unverified, path, body)
        rows, errors = validation.build_link_media_validation_rows(self.request, records)
        self.assertEqual(errors, [])
        self.assertTrue(any(row["kind"] == "media" and row["status"] == "warning" for row in rows))

    def test_update_without_body_preserves_existing_markdown(self):
        request = {
            "operation": "update",
            "type": "article",
            "id": "article:related",
            "publication_intent": "update_existing_publication",
            "request_summary": "Update metadata while preserving the existing article body.",
            "existing_reference": "Related article",
            "patch": {"summary": "Updated summary"},
        }
        fields = {
            "operation": "Update",
            "entity": "Article",
            "content_title": "Related article",
            "locale": "",
            "summary": "Update metadata while preserving the existing article body.",
            "markdown_body": "",
            "author": "",
            "taxonomy": "",
            "related_content": "",
            "media": "",
            "sources": "",
            "seo": "",
            "publication_intent": "Update existing publication",
            "existing_reference": "Related article",
            "validation_expectation": "",
        }
        self.assertEqual(
            validation.validate_issue_form_payload(form_body(fields), request, self.records),
            [],
        )

    def test_archive_form_requires_archive_intent_and_current_reference(self):
        request = {
            "operation": "archive",
            "type": "article",
            "id": "article:related",
            "publication_intent": "archive",
            "request_summary": "Archive the outdated related article.",
            "existing_reference": "Related article",
            "reason": "The article is superseded and should no longer be published.",
        }
        fields = {
            "operation": "Archive (logical deletion)",
            "entity": "Article",
            "content_title": "Related article",
            "locale": "",
            "summary": request["request_summary"],
            "markdown_body": "",
            "author": "",
            "taxonomy": "",
            "related_content": "",
            "media": "",
            "sources": "",
            "seo": "",
            "publication_intent": "Archive",
            "existing_reference": "Related article",
            "validation_expectation": request["reason"],
        }
        self.assertEqual(
            validation.validate_issue_form_payload(form_body(fields), request, self.records),
            [],
        )
        invalid = dict(request)
        invalid["publication_intent"] = "draft"
        errors = validation.validate_issue_form_payload(form_body(fields), invalid, self.records)
        self.assertTrue(any("Archive requests must use" in error for error in errors))

    def test_repair_form_reconciles_current_record_reference(self):
        request = {
            "operation": "repair",
            "type": "article",
            "id": "article:related",
            "publication_intent": "draft",
            "request_summary": "Repair broken metadata on the existing article.",
            "existing_reference": "Related article",
            "patch": {"summary": "Repaired summary"},
            "reason": "Correct the malformed taxonomy references.",
        }
        fields = {
            "operation": "Repair",
            "entity": "Article",
            "content_title": "Related article",
            "locale": "",
            "summary": request["request_summary"],
            "markdown_body": "",
            "author": "",
            "taxonomy": "",
            "related_content": "",
            "media": "",
            "sources": "",
            "seo": "",
            "publication_intent": "Draft",
            "existing_reference": "Related article",
            "validation_expectation": request["reason"],
        }
        self.assertEqual(
            validation.validate_issue_form_payload(form_body(fields), request, self.records),
            [],
        )

    def test_update_requires_existing_reference_matching_canonical_record(self):
        request = {
            "operation": "update",
            "type": "article",
            "id": "article:related",
            "publication_intent": "update_existing_publication",
            "request_summary": "Update summary for the existing article.",
            "existing_reference": "Wrong title",
            "patch": {"summary": "Updated summary"},
        }
        fields = {
            "operation": "Update",
            "entity": "Article",
            "content_title": "Related article",
            "locale": "",
            "summary": "Update summary for the existing article.",
            "markdown_body": "",
            "author": "",
            "taxonomy": "",
            "related_content": "",
            "media": "",
            "sources": "",
            "seo": "",
            "publication_intent": "Update existing publication",
            "existing_reference": "Wrong title",
            "validation_expectation": "",
        }
        errors = validation.validate_issue_form_payload(
            form_body(fields), request, self.records
        )
        self.assertTrue(any("does not identify the canonical target record" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
