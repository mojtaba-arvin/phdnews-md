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
        "media": {"canonical_records": 72, "external_fonts_unresolved": 0},
        "design": {"design_token_records": 50, "theme_records": 1},
        "site_settings": {"canonical_records": 28},
        "exceptions": {"open": 2, "accepted": 5, "resolved": 8},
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
        "fallbacks": [
            {"missing_source_path": "docs/i/a/100x100/one.jpg", "occurrences": 3,
             "disposition": "same_identity_jpeg_fallback"},
            {"missing_source_path": "docs/i/b/100x100/two.jpg", "occurrences": 14,
             "disposition": "same_identity_webp_only_fallback"},
            {"missing_source_path": "docs/i/c/100x100/three.webp", "occurrences": 13,
             "disposition": "same_identity_jpeg_fallback"},
        ],
        "summary": {
            "missing_exact_paths": 3,
            "verified_same_identity_alternate_renditions": 3,
            "affected_url_occurrences": 30,
            "webp_only_fallbacks": 1,
        },
    }
    return promotion, taxonomy, membership, media


def fixture_canonical():
    return {
        "type_counts": {
            "article": 33, "author": 3, "category": 13, "creative": 14, "discussion_entry": 45, "placement": 38,
            "icon": 154, "icon_map": 1, "media_asset": 80, "menu": 4,
            "page_definition": 2, "tag": 255, "design_token": 61,
            "theme": 1, "responsive_contract": 2, "site_setting": 11, "relationship": 326,
        },
        "record_family_count": 717,
        "relationship_count": 326,
        "total_count": 1043,
        "schema_errors": 0,
        "reference_errors": 0,
    }


def fixture_design():
    return {
        "tokens": {
            "canonical_tokens": 61, "active_width_breakpoints": 17,
            "category_counts": {"border": 1, "breakpoint": 17, "color": 2, "other": 1,
                                "sizing": 2, "typography": 19, "z_index": 19},
        },
        "theme": {"count": 1, "mode": "unknown", "token_values": 61},
        "responsive": {
            "contract_count": 2, "style_module_active_breakpoints": 17,
            "style_module_media_blocks": {"total": 30, "active": 25, "commented_out": 5},
            "navigation_breakpoints": 5, "commented_only_widths": ["max-width-1160px", "max-width-320px", "max-width-618px"],
            "vendor_media_exclusions": [{"source_path": "vendor.scss", "line": 1, "query": "@media reduce"}],
        },
        "relationships": {"count": 83},
        "source": {
            "scss_source_files": 31, "application_scss_files": 9,
            "vendor_scss_files_excluded": 22, "style_module_files": 1, "gatsby_templates": 13,
        },
        "validation": {
            "all_13_templates_inventoried": True,
            "all_31_scss_source_files_classified": True,
            "all_active_width_breakpoints_mapped": True,
            "all_responsive_breakpoint_references_resolve": True,
            "all_theme_token_references_resolve": True,
            "no_unobserved_theme_variants_invented": True,
            "theme_mode_remains_unknown": True,
        },
    }


class DatabaseAcceptanceReportTests(unittest.TestCase):
    def test_builds_passing_consolidated_report_from_all_evidence(self):
        report = build_report(
            *fixture_reports(),
            fixture_additional(),
            fixture_canonical(),
            fixture_design(),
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
        self.assertEqual(report["canonical_records"]["media_assets"], 80)
        self.assertEqual(report["canonical_records"]["creatives"], 14)
        self.assertEqual(report["canonical_records"]["placements"], 38)
        self.assertEqual(report["additional_staging_inventory"]["creative_records"], 14)
        self.assertEqual(report["canonical_records"]["design_tokens"], 61)
        self.assertEqual(report["canonical_records"]["responsive_contracts"], 2)
        self.assertEqual(report["canonical_records"]["page_definitions"], 2)
        self.assertEqual(report["canonical_records"]["site_settings"], 11)
        self.assertEqual(report["canonical_records"]["total_canonical_records_excluding_relationships"], 717)
        self.assertEqual(report["canonical_records"]["total_canonical_relationships"], 326)
        self.assertEqual(report["canonical_records"]["total_canonical_records_including_relationships"], 1043)
        self.assertEqual(report["source_graph_relationship_indexes"]["canonical_unique_edges"], 923)
        self.assertEqual(report["checks"]["canonical_markdown_database"]["status"], "passed")
        self.assertEqual(report["checks"]["design_system_promotion"]["status"], "passed")
        self.assertEqual(report["explicit_identity_and_source_boundaries"]["unresolved_graphql_author_projections"], 204)

    def test_generated_derivative_is_an_additional_entry_not_a_new_missing_path(self):
        promotion, taxonomy, membership, media = fixture_reports()
        media["fallbacks"].append({
            "missing_source_path": "docs/i/b/100x100/two.jpg",
            "occurrences": 14,
            "disposition": "generated_jpeg_derivative",
        })
        report = build_report(
            promotion, taxonomy, membership, media,
            fixture_additional(), fixture_canonical(), fixture_design(),
            "Ran 553 tests in 4.2s\\n\\nOK\\n", [], True, True,
        )
        self.assertEqual(report["checks"]["media_fallbacks"]["status"], "passed_with_documented_exception")
        self.assertEqual(report["checks"]["media_fallbacks"]["fallback_count"], 4)
        self.assertEqual(report["checks"]["media_fallbacks"]["unique_missing_source_paths"], 3)
        self.assertEqual(report["explicit_identity_and_source_boundaries"]["same_identity_media_fallbacks_verified"], 3)

    def test_media_summary_mismatch_fails_acceptance(self):
        promotion, taxonomy, membership, media = fixture_reports()
        media["fallbacks"].append({
            "missing_source_path": "docs/i/d/100x100/four.jpg",
            "occurrences": 1,
            "disposition": "same_identity_jpeg_fallback",
        })
        report = build_report(
            promotion, taxonomy, membership, media,
            fixture_additional(), fixture_canonical(), fixture_design(),
            "Ran 553 tests in 4.2s\\n\\nOK\\n", [], True, True,
        )
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["checks"]["media_fallbacks"]["status"], "failed")

    def test_media_integrity_error_fails_acceptance(self):
        report = build_report(
            *fixture_reports(),
            fixture_additional(),
            fixture_canonical(),
            fixture_design(),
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
            fixture_canonical(),
            fixture_design(),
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
            fixture_canonical(),
            fixture_design(),
            "Ran 553 tests in 4.2s\n\nOK\n",
            [],
            True,
            True,
        )
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["checks"]["staged_additional_projection"]["status"], "failed")

    def test_canonical_inventory_mismatch_fails_acceptance(self):
        canonical = fixture_canonical()
        canonical["type_counts"]["design_token"] = 46
        report = build_report(
            *fixture_reports(), fixture_additional(), canonical, fixture_design(),
            "Ran 553 tests in 4.2s\n\nOK\n", [], True, True,
        )
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["checks"]["canonical_markdown_database"]["status"], "failed")

    def test_design_system_mismatch_fails_acceptance(self):
        design = fixture_design()
        design["responsive"]["style_module_active_breakpoints"] = 16
        report = build_report(
            *fixture_reports(), fixture_additional(), fixture_canonical(), design,
            "Ran 553 tests in 4.2s\n\nOK\n", [], True, True,
        )
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["checks"]["design_system_promotion"]["status"], "failed")


if __name__ == "__main__":
    unittest.main()
