#!/usr/bin/env python3
"""Build a deterministic, consolidated acceptance report for the Markdown database."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_content_media_fallbacks import validate as validate_media_fallbacks

EXPECTED_CANONICAL_COUNTS = {
    "article": 33,
    "creative": 14,
    "author": 3,
    "category": 13,
    "discussion_entry": 45,
    "placement": 38,
    "icon": 154,
    "icon_map": 1,
    "media_asset": 80,
    "menu": 4,
    "page_definition": 2,
    "tag": 255,
    "design_token": 61,
    "theme": 1,
    "responsive_contract": 2,
    "site_setting": 11,
    "relationship": 326,
}


def load_canonical_inventory() -> dict[str, Any]:
    import phdnews_content as content

    records, schema_errors = content.load_dataset()
    reference_errors = []
    for record, path, _body in records.values():
        reference_errors.extend(content.validate_references(record, records, path))
    type_counts = Counter(record.get("type", "unknown") for record, _path, _body in records.values())
    record_family_count = sum(count for kind, count in type_counts.items() if kind != "relationship")
    relationship_count = type_counts.get("relationship", 0)
    return {
        "type_counts": dict(sorted(type_counts.items())),
        "record_family_count": record_family_count,
        "relationship_count": relationship_count,
        "total_count": sum(type_counts.values()),
        "schema_errors": len(schema_errors),
        "reference_errors": len(reference_errors),
    }


def build_report(
    promotion: dict[str, Any],
    taxonomy: dict[str, Any],
    membership: dict[str, Any],
    media: dict[str, Any],
    additional: dict[str, Any],
    canonical_inventory: dict[str, Any],
    design_report: dict[str, Any],
    test_log: str,
    media_errors: list[str],
    deterministic_check_passed: bool,
    whitespace_check_passed: bool,
) -> dict[str, Any]:
    test_match = re.search(r"^Ran (\d+) tests? ", test_log, re.MULTILINE)
    tests_passed = bool(test_match and re.search(r"^OK\s*$", test_log, re.MULTILINE) and "FAILED" not in test_log)
    test_count = int(test_match.group(1)) if test_match else 0

    taxonomy_count = taxonomy.get("documents_parsed_and_schema_valid", 0)
    taxonomy_passed = bool(
        taxonomy.get("success")
        and taxonomy_count == 268
        and taxonomy.get("documents_seen") == 268
        and taxonomy.get("count_matches_expected")
    )

    membership_summary = membership.get("summary", {})
    dispositions = membership_summary.get("dispositions", {})
    membership_count = membership_summary.get("edge_count", 0)
    membership_passed = bool(
        membership.get("success")
        and membership_count == 691
        and dispositions.get("resolved") == 691
        and all(dispositions.get(key, 0) == 0 for key in ("ambiguous", "duplicate_edges", "unavailable", "unresolved", "wrong_type"))
    )

    integrity = promotion.get("integrity", {})
    relationships = promotion.get("relationships", {})
    promotion_passed = bool(
        integrity.get("success")
        and integrity.get("reference_errors") == 0
        and integrity.get("relationship_endpoint_exceptions") == 0
        and integrity.get("canonical_record_count") == 1273
        and relationships.get("canonical_unique_edges") == 923
        and relationships.get("exceptions") == 0
    )

    media_summary = media.get("summary", {})
    fallback_entries = media.get("fallbacks", [])
    fallback_count = len(fallback_entries)
    # Multiple renditions may represent one missing source path. Prefer the
    # generated derivative when reporting the browser-complete disposition.
    selected_fallbacks: dict[str, dict[str, Any]] = {}
    for item in fallback_entries:
        missing_path = item.get("missing_source_path")
        if not missing_path:
            continue
        if missing_path not in selected_fallbacks or item.get("disposition") == "generated_jpeg_derivative":
            selected_fallbacks[missing_path] = item
    unique_fallback_count = len(selected_fallbacks)
    unique_occurrences = sum(item.get("occurrences", 0) for item in selected_fallbacks.values())
    expected_missing_paths = media_summary.get("missing_exact_paths")
    expected_verified_fallbacks = media_summary.get("verified_same_identity_alternate_renditions")
    expected_occurrences = media_summary.get("affected_url_occurrences")
    media_passed = bool(
        not media_errors
        and unique_fallback_count > 0
        and unique_fallback_count == expected_missing_paths
        and unique_fallback_count == expected_verified_fallbacks
        and unique_occurrences == expected_occurrences
    )

    additional_integrity = additional.get("integrity", {})
    additional_passed = bool(additional_integrity.get("success"))
    canonical_counts = canonical_inventory.get("type_counts", {})
    canonical_passed = bool(
        canonical_inventory.get("schema_errors") == 0
        and canonical_inventory.get("reference_errors") == 0
        and canonical_counts == EXPECTED_CANONICAL_COUNTS
        and canonical_inventory.get("record_family_count") == 717
        and canonical_inventory.get("relationship_count") == 326
        and canonical_inventory.get("total_count") == 1043
    )
    design_tokens = design_report.get("tokens", {})
    design_theme = design_report.get("theme", {})
    design_responsive = design_report.get("responsive", {})
    design_relationships = design_report.get("relationships", {})
    design_passed = bool(
        design_tokens.get("canonical_tokens") == 61
        and design_tokens.get("active_width_breakpoints") == 17
        and design_theme.get("count") == 1
        and design_theme.get("mode") == "unknown"
        and design_theme.get("token_values") == 61
        and design_responsive.get("contract_count") == 2
        and design_responsive.get("style_module_active_breakpoints") == 17
        and design_responsive.get("style_module_media_blocks") == {"total": 30, "active": 25, "commented_out": 5}
        and design_responsive.get("navigation_breakpoints") == 5
        and design_relationships.get("count") == 83
        and all(design_report.get("validation", {}).values())
    )
    webp_only_fallbacks = media_summary.get("webp_only_fallbacks", 0)
    media_status = "passed_with_documented_exception" if media_passed and webp_only_fallbacks else (
        "passed" if media_passed else "failed"
    )

    checks = {
        "repository_test_suite": {"status": "passed" if tests_passed else "failed", "test_count": test_count},
        "taxonomy_drafts": {"status": "passed" if taxonomy_passed else "failed", "documents": taxonomy_count},
        "taxonomy_membership": {
            "status": "passed" if membership_passed else "failed",
            "edge_count": membership_count,
            "dispositions": dispositions,
        },
        "media_fallbacks": {
            "status": media_status,
            "fallback_count": fallback_count,
            "unique_missing_source_paths": unique_fallback_count,
            "affected_url_occurrences": media_summary.get("affected_url_occurrences", 0),
            "validation_errors": media_errors,
        },
        "staged_additional_projection": {
            "status": "passed" if additional_passed else "failed",
            "schema_validated_records": additional_integrity.get("schema_validated_records", 0),
            "reference_errors": additional_integrity.get("reference_errors", 0),
            "menus": additional.get("menus", {}).get("canonical_records", 0),
            "icons": additional.get("icons", {}).get("canonical_records", 0),
            "creatives": additional.get("advertising", {}).get("creative_records", 0),
            "placements": additional.get("advertising", {}).get("placement_records", 0),
            "media_assets": additional.get("media", {}).get("canonical_records", 0),
            "design_tokens": additional.get("design", {}).get("design_token_records", 0),
        },
        "legacy_graph_projection": {
            "status": "passed" if promotion_passed else "failed",
            "record_count": integrity.get("canonical_record_count", 0),
            "schema_validated_records": integrity.get("schema_validated_records", 0),
            "relationship_count": relationships.get("canonical_unique_edges", 0),
            "relationship_exceptions": relationships.get("exceptions", 0),
            "reference_errors": integrity.get("reference_errors", 0),
            "output_file_count": promotion.get("outputs", {}).get("file_count", 0),
        },
        "canonical_markdown_database": {
            "status": "passed" if canonical_passed else "failed",
            "record_family_count": canonical_inventory.get("record_family_count", 0),
            "relationship_count": canonical_inventory.get("relationship_count", 0),
            "total_count": canonical_inventory.get("total_count", 0),
            "schema_errors": canonical_inventory.get("schema_errors", 0),
            "reference_errors": canonical_inventory.get("reference_errors", 0),
            "type_counts": canonical_counts,
        },
        "design_system_promotion": {
            "status": "passed" if design_passed else "failed",
            "design_tokens": design_tokens.get("canonical_tokens", 0),
            "themes": design_theme.get("count", 0),
            "responsive_contracts": design_responsive.get("contract_count", 0),
            "active_width_breakpoints": design_tokens.get("active_width_breakpoints", 0),
            "typed_relationships": design_relationships.get("count", 0),
        },
        "deterministic_rebuild": {
            "status": "passed" if deterministic_check_passed else "not_verified",
            "command": "make database-check",
        },
        "whitespace_validation": {
            "status": "passed" if whitespace_check_passed else "not_verified",
            "command": "git diff --check",
        },
    }
    allowed_statuses = {"passed", "passed_with_documented_exception"}
    success = all(item["status"] in allowed_statuses for item in checks.values())
    authors = promotion.get("authors", {})
    discussions = promotion.get("discussions", {})
    additional_open_exceptions = additional.get("exceptions", {}).get("open", 0)
    report_status = "passed_with_documented_exceptions" if success and (additional_open_exceptions or media_status != "passed") else (
        "passed" if success else "failed"
    )
    additional_relationships = additional.get("relationships", {}).get("canonical_records", 0)
    additional_record_count = max(0, additional_integrity.get("schema_validated_records", 0) - additional_relationships)
    return {
        "schema_version": 1,
        "status": report_status,
        "source": promotion.get("source", {}),
        "checks": checks,
        "canonical_records": {
            "type_counts": canonical_counts,
            "categories": canonical_counts.get("category", 0),
            "tags": canonical_counts.get("tag", 0),
            "taxonomy_total": canonical_counts.get("category", 0) + canonical_counts.get("tag", 0),
            "articles": canonical_counts.get("article", 0),
            "creatives": canonical_counts.get("creative", 0),
            "placements": canonical_counts.get("placement", 0),
            "authors": canonical_counts.get("author", 0),
            "discussions": canonical_counts.get("discussion_entry", 0),
            "discussion_roots": discussions.get("roots", 0),
            "discussion_replies": discussions.get("replies", 0),
            "menus": canonical_counts.get("menu", 0),
            "icons": canonical_counts.get("icon", 0),
            "icon_maps": canonical_counts.get("icon_map", 0),
            "media_assets": canonical_counts.get("media_asset", 0),
            "migration_exceptions": canonical_counts.get("migration_exception", 0),
            "design_tokens": canonical_counts.get("design_token", 0),
            "themes": canonical_counts.get("theme", 0),
            "responsive_contracts": canonical_counts.get("responsive_contract", 0),
            "site_settings": canonical_counts.get("site_setting", 0),
            "page_definitions": canonical_counts.get("page_definition", 0),
            "record_family_count": canonical_inventory.get("record_family_count", 0),
            "relationship_count": canonical_inventory.get("relationship_count", 0),
            "total_canonical_records_excluding_relationships": canonical_inventory.get("record_family_count", 0),
            "total_canonical_relationships": canonical_inventory.get("relationship_count", 0),
            "total_canonical_records_including_relationships": canonical_inventory.get("total_count", 0),
        },
        "additional_staging_inventory": {
            "creative_records": additional.get("advertising", {}).get("creative_records", 0),
            "placement_records": additional.get("advertising", {}).get("placement_records", 0),
            "site_setting_records": additional.get("site_settings", {}).get("canonical_records", 0),
            "legacy_staged_design_token_records": additional.get("design", {}).get("design_token_records", 0),
            "legacy_staged_theme_records": additional.get("design", {}).get("theme_records", 0),
            "staged_additional_records_excluding_relationships": additional_record_count,
            "staged_relationship_records": additional_relationships,
        },
        "source_graph_relationship_indexes": {
            "canonical_unique_edges": relationships.get("canonical_unique_edges", 0),
            "forward_sources": relationships.get("forward_sources", 0),
            "reverse_targets": relationships.get("reverse_targets", 0),
            "adjacency_nodes": relationships.get("adjacency_nodes", 0),
            "index_files": 5 + 3,
            "presentation_relationships": additional_relationships,
        },
        "explicit_identity_and_source_boundaries": {
            "wordpress_database_ids_verified": authors.get("wordpress_database_ids_verified", 0),
            "unresolved_graphql_author_projections": authors.get("unresolved_graphql_author_projections", 0),
            "author_identity_basis": authors.get("identity_basis"),
            "discussion_author_ids_linked_by_name": discussions.get("author_ids_linked_by_name", 0),
            "special_discussion_container_body": "unavailable_in_pinned_build",
            "missing_exact_media_variants": media_summary.get("missing_exact_paths", 0),
            "same_identity_media_fallbacks_verified": unique_fallback_count,
            "webp_only_fallbacks": webp_only_fallbacks,
            "external_fonts_unresolved": additional.get("media", {}).get("external_fonts_unresolved", 0),
            "advertiser_records_not_inferred": additional.get("advertising", {}).get("advertiser_records", 0),
            "campaign_records_not_inferred": additional.get("advertising", {}).get("campaign_records", 0),
            "ad13_active_placement_unconfirmed": additional.get("advertising", {}).get("ad13_active_placement_unconfirmed", True),
        },
        "exception_counts": additional.get("exceptions", {}),
        "supporting_reports": [
            "migration/reports/taxonomy-markdown-draft-validation.json",
            "migration/reports/taxonomy-membership-reconciliation.json",
            "migration/reports/content-media-format-fallbacks.json",
            "migration/reports/canonical-database-promotion.json",
            "migration/reports/canonical-database-exceptions.jsonl",
            "migration/reports/author-identity-candidates.jsonl",
            "migration/reports/additional-canonical-promotion.json",
            "migration/reports/vazir-font-asset-promotion.json",
            "migration/reconciliation/clean-database-promotion.json",
            "migration/reconciliation/discussion-promotion-report.json",
            "migration/reconciliation/navigation-promotion-report.json",
            "migration/reconciliation/design-system-promotion-report.json",
            "migration/reconciliation/advertising-promotion-report.json",
        ],
        "identity_boundary": promotion.get("identity_boundary"),
        "additional_scope_boundary": additional.get("scope_boundary"),
        "source_validation": additional.get("source_validation", {}),
        "navigation_call_sites": additional.get("menus", {}),
        "advertising_inventory": additional.get("advertising", {}),
        "media_inventory": additional.get("media", {}),
        "design_inventory": {
            "canonical_design_tokens": design_tokens.get("canonical_tokens", 0),
            "theme_records": design_theme.get("count", 0),
            "theme_mode": design_theme.get("mode", "unknown"),
            "responsive_contract_records": design_responsive.get("contract_count", 0),
            "active_breakpoint_tokens": design_tokens.get("active_width_breakpoints", 0),
            "style_module_media_blocks": design_responsive.get("style_module_media_blocks", {}),
            "navigation_breakpoints": design_responsive.get("navigation_breakpoints", 0),
            "source_style_file_count": design_report.get("source", {}).get("scss_source_files", 0),
            "application_style_file_count": design_report.get("source", {}).get("application_scss_files", 0),
            "vendor_style_file_count_excluded": design_report.get("source", {}).get("vendor_scss_files_excluded", 0),
            "style_module_file_count": design_report.get("source", {}).get("style_module_files", 0),
            "gatsby_template_count": design_report.get("source", {}).get("gatsby_templates", 0),
            "category_counts": design_tokens.get("category_counts", {}),
            "commented_only_widths": design_responsive.get("commented_only_widths", []),
            "vendor_media_exclusions": design_responsive.get("vendor_media_exclusions", []),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-log", type=Path, required=True)
    parser.add_argument("--deterministic-check-passed", action="store_true")
    parser.add_argument("--whitespace-check-passed", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "migration/reports/database-acceptance.json")
    args = parser.parse_args()

    load = lambda path: json.loads(path.read_text(encoding="utf-8"))
    promotion = load(ROOT / "migration/reports/canonical-database-promotion.json")
    taxonomy = load(ROOT / "migration/reports/taxonomy-markdown-draft-validation.json")
    membership = load(ROOT / "migration/reports/taxonomy-membership-reconciliation.json")
    media = load(ROOT / "migration/reports/content-media-format-fallbacks.json")
    additional = load(ROOT / "migration/reports/additional-canonical-promotion.json")
    design_report = load(ROOT / "migration/reconciliation/design-system-promotion-report.json")
    canonical_inventory = load_canonical_inventory()
    media_errors = validate_media_fallbacks(media, ROOT)
    report = build_report(
        promotion, taxonomy, membership, media, additional,
        canonical_inventory, design_report,
        args.test_log.read_text(encoding="utf-8"),
        media_errors, args.deterministic_check_passed, args.whitespace_check_passed,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["status"] in {"passed", "passed_with_documented_exceptions"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
