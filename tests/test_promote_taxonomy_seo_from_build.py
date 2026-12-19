from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

from scripts import phdnews_content as content
from scripts.promote_taxonomy_seo_from_build import (
    BUILD_COMMIT,
    SOURCE_COMMIT,
    SOURCE_REPOSITORY,
    build_plan,
    git_blob_sha,
)


class TaxonomySeoPromotionTests(unittest.TestCase):
    def parse_rendered(self, root: Path, raw: bytes):
        path = root / "rendered-record.md"
        path.write_bytes(raw)
        return content.parse_document(path)

    def fixture(self, root: Path, *, structured=None, canonical="https://phdnews.ir/channels/example/"):
        source_path = "gatsby-site/public/page-data/channels/example/page-data.json"
        destination = (
            "migration/snapshots/build/taxonomy-route-payloads/" + source_path
        )
        route = "/channels/example/"
        structured = structured if structured is not None else {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "WebSite", "@id": "https://phdnews.ir/#website"},
                {
                    "@type": "CollectionPage",
                    "@id": "https://phdnews.ir/channels/example/#webpage",
                    "url": "https://phdnews.ir/channels/example/",
                    "isPartOf": {"@id": "https://phdnews.ir/#website"},
                    "breadcrumb": {"@id": "https://phdnews.ir/channels/example/#breadcrumb"},
                },
                {
                    "@type": "BreadcrumbList",
                    "@id": "https://phdnews.ir/channels/example/#breadcrumb",
                    "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Example"}],
                },
            ],
        }
        seo = {
            "title": "Existing title",
            "md": "Existing description",
            "ca": canonical,
            "ot": "OG title",
            "od": "OG description",
            "oi": None,
            "tt": "Twitter title",
            "td": "",
            "ti": None,
        }
        if structured is not None:
            seo["sc"] = {"raw": json.dumps(structured, ensure_ascii=False)}
        payload = {
            "path": route,
            "result": {"data": {"cat": {"uri": route, "seo": seo}}},
        }
        raw_payload = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        payload_path = root / destination
        payload_path.parent.mkdir(parents=True, exist_ok=True)
        payload_path.write_bytes(raw_payload)
        blob = git_blob_sha(raw_payload)

        manifest = {
            "source": {"repository": SOURCE_REPOSITORY, "commit": BUILD_COMMIT},
            "summary": {
                "expected_payloads": 298,
                "source_paths_found": 298,
                "materialized_payloads": 298,
                "source_destination_blob_sha_matches": 298,
                "missing_payloads": 0,
                "digest_mismatches": 0,
            },
            "files": [{
                "source_path": source_path,
                "source_git_blob_sha": blob,
                "destination_path": destination,
                "destination_git_blob_sha": blob,
                "retrieval_status": "materialized",
                "source_repository": SOURCE_REPOSITORY,
                "source_commit": BUILD_COMMIT,
            }],
        }
        (root / "migration/manifests").mkdir(parents=True, exist_ok=True)
        (root / "migration/manifests/taxonomy-route-payload-materialization.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        comparison = {
            "source": {"source_commit": SOURCE_COMMIT, "build_commit": BUILD_COMMIT},
            "routes": [{
                "route": route,
                "source_path": source_path,
                "source_blob_sha": blob,
                "source_content_sha256": hashlib.sha256(raw_payload).hexdigest(),
            }],
        }
        (root / "migration/reports").mkdir(parents=True, exist_ok=True)
        (root / "migration/reports/seo-legacy-build-route-comparison.json").write_text(
            json.dumps(comparison), encoding="utf-8"
        )
        metadata = {
            "source": {"source_commit": SOURCE_COMMIT, "build_commit": BUILD_COMMIT},
            "routes": [{
                "route": route,
                "family": "category_index",
                "source_path": source_path,
                "source_record_id": "category:example",
                "robots": "noindex,follow",
                "sitemap_eligible": False,
            }],
        }
        (root / "generated/seo").mkdir(parents=True, exist_ok=True)
        (root / "generated/seo/route-metadata.json").write_text(
            json.dumps(metadata), encoding="utf-8"
        )
        record = {
            "id": "category:example",
            "type": "category",
            "schema_version": 1,
            "name": "Example",
            "slug": "example",
            "uri_locator": route,
            "seo": {"title": "Existing title", "meta_description": "Existing description"},
            "provenance": {
                "origin": "legacy_migration",
                "recorded_at": "2026-12-14T00:00:00Z",
                "extraction_run": "taxonomy-fixture",
                "source_repository": SOURCE_REPOSITORY,
                "source_commit": SOURCE_COMMIT,
                "source_build_commit": BUILD_COMMIT,
                "source_path": source_path,
                "extractor_version": "taxonomy-markdown-draft/0.1.0",
                "mapping_rule_version": "taxonomy-build-field-map/1",
            },
        }
        record_path = root / "database/records/taxonomy/categories/example.md"
        record_path.parent.mkdir(parents=True, exist_ok=True)
        record_path.write_text(content.serialize_document(record, ""), encoding="utf-8")
        return record_path, payload

    def test_promotes_exact_source_fields_and_keeps_indexing_gate(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            record_path, _payload = self.fixture(root)
            outputs, report = build_plan(root, expected_families={"category_index": 1, "hashtag_index": 0})
            updated, _body = self.parse_rendered(root, outputs[record_path])
            self.assertEqual(updated["seo"]["canonical_url"], "https://phdnews.ir/channels/example/")
            self.assertEqual(updated["seo"]["open_graph"]["title"], "OG title")
            self.assertEqual(updated["seo"]["twitter"]["title"], "Twitter title")
            self.assertIn('"@type": "CollectionPage"', updated["seo"]["schema_raw"])
            self.assertEqual(updated["seo"]["title"], "Existing title")
            self.assertEqual(updated["seo"]["meta_description"], "Existing description")
            self.assertEqual(updated["provenance"]["source_snapshot_digest"].split(":")[0], "git-blob-sha1")
            self.assertEqual(report["summary"]["route_count"], 1)
            self.assertEqual(report["summary"]["noindex_route_count"], 1)
            self.assertEqual(report["summary"]["sitemap_eligible_route_count"], 0)

    def test_preserves_conflicting_existing_canonical_candidate(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            record_path, _payload = self.fixture(root, canonical="https://phdnews.ir/channels/example/")
            record, body = content.parse_document(record_path)
            record["seo"]["canonical_url"] = "https://phdnews.ir/owner-selected/"
            record_path.write_text(content.serialize_document(record, body), encoding="utf-8")
            outputs, report = build_plan(root, expected_families={"category_index": 1, "hashtag_index": 0})
            updated, _body = self.parse_rendered(root, outputs[record_path])
            self.assertEqual(updated["seo"]["canonical_url"], "https://phdnews.ir/owner-selected/")
            self.assertEqual(report["summary"]["preserved_conflict_count"], 1)

    def test_invalid_jsonld_is_not_promoted_and_is_reported(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            record_path, payload = self.fixture(root, structured={"@context": "https://schema.org"})
            payload["result"]["data"]["cat"]["seo"]["sc"]["raw"] = "{not-json"
            raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
            destination = (
                root / "migration/snapshots/build/taxonomy-route-payloads/"
                "gatsby-site/public/page-data/channels/example/page-data.json"
            )
            destination.write_bytes(raw)
            manifest_path = root / "migration/manifests/taxonomy-route-payload-materialization.json"
            manifest = json.loads(manifest_path.read_text())
            blob = git_blob_sha(raw)
            manifest["files"][0]["source_git_blob_sha"] = blob
            manifest["files"][0]["destination_git_blob_sha"] = blob
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            comparison_path = root / "migration/reports/seo-legacy-build-route-comparison.json"
            comparison = json.loads(comparison_path.read_text())
            comparison["routes"][0]["source_blob_sha"] = blob
            comparison["routes"][0]["source_content_sha256"] = hashlib.sha256(raw).hexdigest()
            comparison_path.write_text(json.dumps(comparison), encoding="utf-8")
            outputs, report = build_plan(root, expected_families={"category_index": 1, "hashtag_index": 0})
            updated, _body = self.parse_rendered(root, outputs[record_path])
            self.assertNotIn("schema_raw", updated["seo"])
            self.assertEqual(report["summary"]["structured_data"]["invalid"], 1)
            self.assertTrue(any(item["reason"] == "legacy_jsonld_invalid" for item in report["exceptions"]))


    def test_promotion_report_is_idempotent_after_writing_records(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            first_outputs, first_report = build_plan(
                root, expected_families={"category_index": 1, "hashtag_index": 0}
            )
            for path, raw in first_outputs.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            second_outputs, second_report = build_plan(
                root, expected_families={"category_index": 1, "hashtag_index": 0}
            )
            self.assertEqual(first_report, second_report)
            report_path = root / "migration/reconciliation/taxonomy-seo-promotion-report.json"
            self.assertEqual(first_outputs[report_path], second_outputs[report_path])

    def test_rejects_payload_route_mismatch(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            payload_path = next((root / "migration/snapshots/build/taxonomy-route-payloads").rglob("page-data.json"))
            payload = json.loads(payload_path.read_text())
            payload["path"] = "/channels/not-example/"
            raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
            payload_path.write_bytes(raw)
            manifest_path = root / "migration/manifests/taxonomy-route-payload-materialization.json"
            manifest = json.loads(manifest_path.read_text())
            blob = git_blob_sha(raw)
            manifest["files"][0]["source_git_blob_sha"] = blob
            manifest["files"][0]["destination_git_blob_sha"] = blob
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            comparison_path = root / "migration/reports/seo-legacy-build-route-comparison.json"
            comparison = json.loads(comparison_path.read_text())
            comparison["routes"][0]["source_blob_sha"] = blob
            comparison["routes"][0]["source_content_sha256"] = hashlib.sha256(raw).hexdigest()
            comparison_path.write_text(json.dumps(comparison), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "does not exactly match"):
                build_plan(root, expected_families={"category_index": 1, "hashtag_index": 0})


if __name__ == "__main__":
    unittest.main()
