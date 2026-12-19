from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.promote_taxonomy_seo_from_build import (
    BUILD_COMMIT,
    SOURCE_COMMIT,
    SOURCE_REPOSITORY,
    git_blob_sha,
)
from scripts.refresh_seo_legacy_build_route_comparison import build_plan


class LegacySeoComparisonRefreshTests(unittest.TestCase):
    def fixture(self, root: Path):
        route = "/channels/example/"
        source_path = "gatsby-site/public/page-data/channels/example/page-data.json"
        destination = "migration/snapshots/build/taxonomy-route-payloads/" + source_path
        pagination_route = "/channels/example/page/2/"
        pagination_source_path = "gatsby-site/public/page-data/channels/example/page/2/page-data.json"
        pagination_destination = "migration/snapshots/build/taxonomy-route-payloads/" + pagination_source_path
        structured = {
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
            "title": "Example title",
            "md": "Example description",
            "ca": "https://phdnews.ir/channels/example/",
            "ot": "Example OG",
            "od": "Example OG description",
            "oi": None,
            "tt": "",
            "td": "",
            "ti": None,
            "sc": {"raw": json.dumps(structured, ensure_ascii=False)},
        }
        payload = {
            "path": route,
            "result": {"data": {"cat": {"uri": route, "seo": seo}}},
        }
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        payload_path = root / destination
        payload_path.parent.mkdir(parents=True, exist_ok=True)
        payload_path.write_bytes(raw)
        blob = git_blob_sha(raw)
        pagination_payload = {
            "path": pagination_route,
            "result": {"data": {"cat": {"uri": route, "seo": seo}}},
        }
        pagination_raw = json.dumps(
            pagination_payload, ensure_ascii=False, separators=(",", ":")
        ).encode()
        pagination_path = root / pagination_destination
        pagination_path.parent.mkdir(parents=True, exist_ok=True)
        pagination_path.write_bytes(pagination_raw)
        pagination_blob = git_blob_sha(pagination_raw)

        manifest = {
            "source": {"repository": SOURCE_REPOSITORY, "commit": BUILD_COMMIT},
            "files": [{
                "source_path": source_path,
                "destination_path": destination,
                "source_git_blob_sha": blob,
                "destination_git_blob_sha": blob,
            }, {
                "source_path": pagination_source_path,
                "destination_path": pagination_destination,
                "source_git_blob_sha": pagination_blob,
                "destination_git_blob_sha": pagination_blob,
            }],
        }
        (root / "migration/manifests").mkdir(parents=True, exist_ok=True)
        (root / "migration/manifests/taxonomy-route-payload-materialization.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        metadata = {
            "source": {"source_commit": SOURCE_COMMIT, "build_commit": BUILD_COMMIT},
            "route_report_sha256": "route-report-digest",
            "routes": [{
                "route": route,
                "family": "category_index",
                "source_path": source_path,
                "source_record_id": "category:example",
                "metadata_disposition": "complete",
                "title": "Example title",
                "description": "Example description",
                "canonical_url_candidate": "https://phdnews.ir/channels/example/",
                "canonical_url": None,
                "open_graph": {"title": "Example OG", "description": "Example OG description"},
                "twitter": None,
                "structured_data": structured,
                "robots": "noindex,follow",
                "sitemap_eligible": False,
                "news_sitemap_eligible": False,
            }, {
                "route": pagination_route,
                "family": "category_post_pagination",
                "source_path": pagination_source_path,
                "source_record_id": "category:example",
                "metadata_inheritance": {
                    "type": "exact_base_taxonomy_record",
                    "source_route": route,
                    "source_record_id": "category:example",
                },
                "metadata_disposition": "complete",
                "title": "Example title",
                "description": "Example description",
                "canonical_url_candidate": "https://phdnews.ir/channels/example/",
                "canonical_url": None,
                "open_graph": {"title": "Example OG", "description": "Example OG description"},
                "twitter": None,
                "structured_data": structured,
                "robots": "noindex,follow",
                "sitemap_eligible": False,
                "news_sitemap_eligible": False,
            }, {
                "route": "/articles/example/",
                "family": "article_post",
                "source_path": "gatsby-site/public/page-data/articles/example/page-data.json",
                "metadata_disposition": "unavailable",
                "title": None,
                "description": None,
                "canonical_url_candidate": None,
                "open_graph": None,
                "twitter": None,
                "structured_data": None,
                "robots": "noindex,follow",
                "sitemap_eligible": False,
                "news_sitemap_eligible": False,
            }],
        }
        (root / "generated/seo").mkdir(parents=True, exist_ok=True)
        (root / "generated/seo/route-metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False), encoding="utf-8"
        )
        report_route = {
            "route": route,
            "legacy_route": route,
            "family": "category_index",
            "source_path": source_path,
            "source_blob_sha": blob,
            "source_content_sha256": hashlib.sha256(raw).hexdigest(),
            "legacy_seo_present": True,
            "legacy_fields": ["title", "md", "ca", "ot", "od", "structured_data"],
            "legacy_structured_data_valid": True,
            "legacy_structured_data_types": ["BreadcrumbList", "CollectionPage", "WebSite"],
            "current_disposition": "partial",
            "current_robots": "noindex,follow",
            "current_sitemap_eligible": False,
            "current_news_sitemap_eligible": False,
            "difference_fields": ["canonical_url_candidate", "open_graph.title", "open_graph.description", "structured_data"],
            "differences": {"canonical_url_candidate": {"legacy": "https://phdnews.ir/channels/example/", "current": None}},
            "current_structured_data_present": False,
            "current_structured_data_types": [],
            "current_structured_data_valid": False,
        }

        pagination_report = {
            "route": pagination_route,
            "legacy_route": pagination_route,
            "family": "category_post_pagination",
            "source_path": pagination_source_path,
            "source_blob_sha": pagination_blob,
            "source_content_sha256": hashlib.sha256(pagination_raw).hexdigest(),
            "legacy_seo_present": True,
            "legacy_fields": ["title", "md", "ca", "ot", "od", "structured_data"],
            "legacy_structured_data_valid": True,
            "legacy_structured_data_types": ["BreadcrumbList", "CollectionPage", "WebSite"],
            "current_disposition": "complete",
            "current_source_record_id": "category:example",
            "current_metadata_inheritance": {
                "type": "exact_base_taxonomy_record",
                "source_route": route,
                "source_record_id": "category:example",
            },
            "current_robots": "noindex,follow",
            "current_sitemap_eligible": False,
            "current_news_sitemap_eligible": False,
            "difference_fields": [],
            "differences": {},
            "current_structured_data_present": True,
            "current_structured_data_types": ["BreadcrumbList", "CollectionPage", "WebSite"],
            "current_structured_data_valid": True,
        }

        non_taxonomy = {
            "route": "/articles/example/",
            "legacy_route": "/articles/example/",
            "family": "article_post",
            "source_path": "gatsby-site/public/page-data/articles/example/page-data.json",
            "legacy_seo_present": False,
            "legacy_structured_data_valid": None,
            "difference_fields": ["title"],
            "differences": {"title": {"legacy": None, "current": "Not yet migrated"}},
        }
        report = {
            "schema_version": 1,
            "source": {"repository": SOURCE_REPOSITORY, "source_commit": SOURCE_COMMIT, "build_commit": BUILD_COMMIT},
            "summary": {"route_count": 3},
            "routes": [report_route, pagination_report, non_taxonomy],
        }
        (root / "migration/reports").mkdir(parents=True, exist_ok=True)
        (root / "migration/reports/seo-legacy-build-route-comparison.json").write_text(
            json.dumps(report, ensure_ascii=False), encoding="utf-8"
        )
        return route

    def test_refresh_updates_taxonomy_parity_without_changing_publication_gate(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            route = self.fixture(root)
            rendered, report = build_plan(
                root, expected_families={"category_index": 1, "hashtag_index": 0, "category_post_pagination": 1, "category_topic_pagination": 0, "hashtag_post_pagination": 0}
            )
            updated = json.loads(rendered)
            item = next(row for row in updated["routes"] if row["route"] == route)
            self.assertEqual(item["difference_fields"], [])
            self.assertEqual(item["current_robots"], "noindex,follow")
            self.assertFalse(item["current_sitemap_eligible"])
            self.assertTrue(item["current_structured_data_valid"])
            pagination = next(row for row in updated["routes"] if row["route"] == "/channels/example/page/2/")
            self.assertEqual(pagination["difference_fields"], [])
            self.assertEqual(pagination["current_source_record_id"], "category:example")
            self.assertEqual(
                pagination["current_metadata_inheritance"]["source_route"], "/channels/example/"
            )
            self.assertTrue(pagination["current_robots"].startswith("noindex"))
            self.assertFalse(pagination["current_sitemap_eligible"])
            self.assertEqual(updated["taxonomy_refresh"]["exact_metadata_match_count"], 2)
            self.assertEqual(updated["taxonomy_refresh"]["pagination_route_count"], 1)
            self.assertEqual(updated["summary"]["metadata_difference_count"], 1)

    def test_refresh_is_deterministic_after_writing_report(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            first, first_report = build_plan(
                root, expected_families={"category_index": 1, "hashtag_index": 0, "category_post_pagination": 1, "category_topic_pagination": 0, "hashtag_post_pagination": 0}
            )
            report_path = root / "migration/reports/seo-legacy-build-route-comparison.json"
            report_path.write_bytes(first)
            second, second_report = build_plan(
                root, expected_families={"category_index": 1, "hashtag_index": 0, "category_post_pagination": 1, "category_topic_pagination": 0, "hashtag_post_pagination": 0}
            )
            self.assertEqual(first, second)
            self.assertEqual(first_report, second_report)

    def test_refresh_rejects_source_payload_digest_drift(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.fixture(root)
            payload_path = next((root / "migration/snapshots/build/taxonomy-route-payloads").rglob("page-data.json"))
            payload_path.write_text('{"path":"/channels/example/"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "payload Git blob digest mismatch"):
                build_plan(root, expected_families={"category_index": 1, "hashtag_index": 0, "category_post_pagination": 1, "category_topic_pagination": 0, "hashtag_post_pagination": 0})


if __name__ == "__main__":
    unittest.main()
