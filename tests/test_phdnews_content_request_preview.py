from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import phdnews_content_request_preview as preview
from scripts import phdnews_content_write_request as writer


def sample_records():
    return {
        "article:existing": ({"type": "article", "title": "Existing article"}, Path("database/records/articles/existing.md"), ""),
        "article:related": ({"type": "article", "title": "Related article"}, Path("database/records/articles/related.md"), ""),
        "author:ada": ({"type": "author", "display_name": "Ada Lovelace"}, Path("database/records/authors/ada.md"), ""),
        "category:research": ({"type": "category", "name": "Research"}, Path("database/records/categories/research.md"), ""),
        "tag:news": ({"type": "tag", "name": "News"}, Path("database/records/tags/news.md"), ""),
        "media_asset:chart": (
            {
                "type": "media_asset",
                "original_filename": "chart.png",
                "source_url": "https://example.com/chart.png",
                "rights": {"permission_status": "not_applicable"},
            },
            Path("database/records/media-assets/chart.md"),
            "",
        ),
    }


def create_request():
    return {
        "request_id": "create-article-new-entry-01",
        "operation": "create",
        "expected_base_sha": "a" * 40,
        "type": "article",
        "record": {
            "id": "article:new-entry",
            "type": "article",
            "title": "New article",
            "summary": "A readable summary",
            "author_ids": ["author:ada"],
            "category_ids": ["category:research"],
            "tag_ids": ["tag:news"],
            "featured_media_id": "media_asset:chart",
            "seo": {"open_graph": {"image_id": "media_asset:chart"}},
        },
        "body": "# Full article body",
    }


class ContentRequestPreviewTests(unittest.TestCase):
    def test_preview_resolves_references_without_leaking_internal_ids(self):
        request = create_request()
        rendered = preview.render_preview(request, sample_records())

        for label in ("New article", "Ada Lovelace", "Research", "News", "chart.png"):
            self.assertIn(label, rendered)
        body_digest = hashlib.sha256(request["body"].encode("utf-8")).hexdigest()
        self.assertIn(body_digest, rendered)
        for internal in ("article:new-entry", "author:ada", "category:research", "tag:news", "media_asset:chart", "expected_base_sha"):
            self.assertNotIn(internal, rendered)

        self.assertIn(preview.canonical_payload_sha256(request), rendered)
        self.assertEqual(writer.canonical_payload_sha256(request), preview.canonical_payload_sha256(request))

    def test_update_preview_resolves_target_and_patch_references(self):
        request = {
            "request_id": "update-article-existing-entry-01",
            "operation": "update",
            "expected_base_sha": "a" * 40,
            "type": "article",
            "id": "article:existing",
            "patch": {"title": "Revised title", "tag_ids": ["tag:news"]},
        }
        rendered = preview.render_preview(request, sample_records())
        self.assertIn("Existing article", rendered)
        self.assertIn("Revised title", rendered)
        self.assertIn("News", rendered)
        self.assertNotIn("article:existing", rendered)
        self.assertNotIn("tag:news", rendered)

    def test_relationship_preview_resolves_both_endpoints(self):
        request = {
            "request_id": "create-relationship-related-content-01",
            "operation": "create",
            "expected_base_sha": "a" * 40,
            "type": "relationship",
            "record": {
                "id": "relationship:new-link",
                "type": "relationship",
                "relationship_type": "related_to",
                "from": {"id": "article:existing", "type": "article"},
                "to": {"id": "article:related", "type": "article"},
            },
        }
        rendered = preview.render_preview(request, sample_records())
        self.assertIn("Existing article", rendered)
        self.assertIn("Related article", rendered)
        self.assertNotIn("article:existing", rendered)
        self.assertNotIn("article:related", rendered)

    def test_missing_reference_returns_plain_language_guidance(self):
        request = create_request()
        request["record"]["author_ids"] = ["author:missing"]
        with self.assertRaisesRegex(preview.PreviewError, "Choose an existing author by display name"):
            preview.render_preview(request, sample_records())

    def test_reference_type_mismatch_is_rejected_with_guidance(self):
        request = create_request()
        request["record"]["author_ids"] = ["category:research"]
        with self.assertRaisesRegex(preview.PreviewError, "but author is required"):
            preview.render_preview(request, sample_records())

    def test_preview_replacement_is_idempotent_and_tampering_is_detected(self):
        request = create_request()
        records = sample_records()
        rendered = preview.render_preview(request, records)
        body = "### Submitted content request\n\nTitle: New article\n"
        once = preview.replace_preview_block(body, rendered)
        twice = preview.replace_preview_block(once, rendered)

        self.assertEqual(once, twice)
        preview.verify_preview_block(twice, request, records)
        tampered = twice.replace("Target: New article", "Target: Tampered title", 1)
        with self.assertRaisesRegex(preview.PreviewError, "does not match"):
            preview.verify_preview_block(tampered, request, records)

    def test_writer_publishes_preview_and_reads_back_issue_body(self):
        request = create_request()
        records = sample_records()
        written = []

        def fake_run_command(args, **_kwargs):
            input_path = args[args.index("--input") + 1]
            written.append(json.loads(Path(input_path).read_text(encoding="utf-8")))
            return None

        readbacks = 0

        def fake_gh_json(_args):
            nonlocal readbacks
            readbacks += 1
            if readbacks == 1:
                return {"body": "### Submitted content request\n\nConcurrent human edit\n"}
            return {"body": written[0]["body"]}

        with patch.object(writer, "run_command", side_effect=fake_run_command), patch.object(
            writer, "gh_json", side_effect=fake_gh_json
        ):
            body = writer.publish_request_preview(
                "mojtaba-arvin/phdnews-md",
                327,
                "### Submitted content request\n\nTitle: New article\n",
                request,
                records,
            )

        self.assertEqual(len(written), 1)
        self.assertEqual(readbacks, 2)
        self.assertIn("Concurrent human edit", body)
        self.assertIn("phdnews-content-preview:v1", body)
        self.assertEqual(written[0]["body"], body)
        preview.verify_preview_block(body, request, records)


if __name__ == "__main__":
    unittest.main()
