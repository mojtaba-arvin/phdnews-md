from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_database_acceptance_report import build_report


def fixture_additional():
    return {
        "integrity": {"success": True, "schema_validated_records": 400, "reference_errors": 0},
        "menus": {"canonical_records": 4},
        "icons": {"canonical_records": 154, "icon_map_records": 1},
        "advertising": {
            "creative_records": 14, "placement_records": 38,
            "advertiser_records": 0, "campaign_records": 0,
            "ad13_active_placement_unconfirmed": True,
        },
        "media": {"canonical_records": 70, "external_fonts_unresolved": 8},
        "design": {"design_token_records": 50, "theme_records": 1},
        "site_settings": {"canonical_records": 20},
        "exceptions": {"open": 10, "accepted": 4},
        "relationships": {"canonical_records": 300},
        "scope_boundary": "No component runtime registry or page call graph is inferred.",
    }


def fixture_reports():
    promotion = {
        "source": {"repository": "p1458/phdnews", "source_commit": "source", "build_commit": "build"},
        "taxonomy": {"categories": 13, "tags": 255, "canonical_records": 268},
        "articles": {"canonical_records": 33},
        "authors": {
            "canonical_records": 3,
            "wordpress_database_ids_verified": 0,
            "unresolved_graphql_author_projections": 204,
            "identity_basis": "explicit JSON-LD Person @id",
        },
        "discussions": {
            "canonical_records": 45, "roots": 31, "replies": 14,
            "container_record": 1, "author_ids_linked_by_name": 0,
        },
        "relationships": {
            "canonical_unique_edges": 923, "forward_sources": 346,
            "reverse_targets": 324, "adjacency_nodes": 347, "exceptions": 0,
        },
        "integrity": {
            "success": True, "reference_errors": 0,
            "relationship_endpoint_exceptions": 0,
            "canonical_record_count": 1273, "schema_validated_records": 1273,
        },
        "outputs": {"file_count": 1281},
        "identity_boundary": "No WordPress database IDs or foreign keys are inferred.",
    }
    taxonomy = {
        "success": True, "documents_seen": 268,
        "documents_parsed_and_schema_valid": 268, "count_matches_expected": True,
    }
    membership = {
        "success": True,
        "summary": {
            "edge_count": 691,
            "dispositions": {
                "resolved": 691, "ambiguous": 0, "duplicate_edges": 0,
                "unavailable": 0, "unresolved": 0, "wrong_type": 0,
            },
        },
    }
    media = {
        "fallbacks": [{}, {}, {}],
        "summary": {
            "missing_exact_paths": 3,
            "verified_same_identity_alternate_renditions": 3,
            "affected_url_occurrences": 30,
            "webp_only_fallbacks": 1,
        },
    }
    return promotion, taxonomy, membership, media


class DatabaseAcceptanceReportTests(unittest.TestCase):
    def test_builds_passing_consolidated_report_from_all_evidence(self):
        report = build_report(
            *fixture_reports(),
            fixture_additional(),
            "Ran 553 tests in 4.2s\n\nOK\n",
            [],
            True,
            True,
        )
        self.assertEqual(report["status"], "passed_with_documented_exceptions")
        self.assertEqual(report["checks"]["repository_test_suite"]["test_count"], 553)
        self.assertEqual(report["checks"]["taxonomy_membership"]["edge_count"], 691)
        self.assertEqual(report["canonical_records"]["discussions"], 45)
        self.assertEqual(report["canonical_records"]["menus"], 4)
        self.assertEqual(report["canonical_records"]["creatives"], 14)
        self.assertEqual(report["canonical_records"]["media_assets"], 70)
        self.assertEqual(report["canonical_records"]["total_canonical_records_excluding_relationships"], 1373)
        self.assertEqual(report["relationship_indexes"]["canonical_unique_edges"], 923)
        self.assertEqual(report["explicit_identity_and_source_boundaries"]["unresolved_graphql_author_projections"], 204)

    def test_media_integrity_error_fails_acceptance(self):
        report = build_report(
            *fixture_reports(),
            fixture_additional(),
            "Ran 553 tests in 4.2s\n\nOK\n",
            ["fallback blob mismatch"],
            True,
            True,
        )
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["checks"]["media_fallbacks"]["status"], "failed")

    def test_missing_test_attestation_fails_acceptance(self):
        report = build_report(
            *fixture_reports(),
            fixture_additional(),
            "test run was not captured",
            [],
            True,
            True,
        )
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["checks"]["repository_test_suite"]["status"], "failed")

    def test_additional_canonical_failure_fails_acceptance(self):
        additional = fixture_additional()
        additional["integrity"]["success"] = False
        report = build_report(
            *fixture_reports(),
            additional,
            "Ran 553 tests in 4.2s\n\nOK\n",
            [],
            True,
            True,
        )
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["checks"]["additional_canonical_promotion"]["status"], "failed")


if __name__ == "__main__":
    unittest.main()
