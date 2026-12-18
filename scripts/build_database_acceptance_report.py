#!/usr/bin/env python3
"""Build a deterministic, consolidated acceptance report for the Markdown database."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_content_media_fallbacks import validate as validate_media_fallbacks


def build_report(
    promotion: dict[str, Any],
    taxonomy: dict[str, Any],
    membership: dict[str, Any],
    media: dict[str, Any],
    additional: dict[str, Any],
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
    fallback_count = len(media.get("fallbacks", []))
    media_passed = bool(
        not media_errors
        and fallback_count == 3
        and media_summary.get("missing_exact_paths") == 3
        and media_summary.get("verified_same_identity_alternate_renditions") == 3
        and media_summary.get("affected_url_occurrences") == 30
    )

    additional_integrity = additional.get("integrity", {})
    additional_passed = bool(additional_integrity.get("success"))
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
            "affected_url_occurrences": media_summary.get("affected_url_occurrences", 0),
            "validation_errors": media_errors,
        },
        "additional_canonical_promotion": {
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
        "canonical_promotion": {
            "status": "passed" if promotion_passed else "failed",
            "record_count": integrity.get("canonical_record_count", 0),
            "schema_validated_records": integrity.get("schema_validated_records", 0),
            "relationship_count": relationships.get("canonical_unique_edges", 0),
            "relationship_exceptions": relationships.get("exceptions", 0),
            "reference_errors": integrity.get("reference_errors", 0),
            "output_file_count": promotion.get("outputs", {}).get("file_count", 0),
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
    core_record_count = promotion.get("integrity", {}).get("canonical_record_count", 0)
    return {
        "schema_version": 1,
        "status": report_status,
        "source": promotion.get("source", {}),
        "checks": checks,
        "canonical_records": {
            "categories": promotion.get("taxonomy", {}).get("categories", 0),
            "tags": promotion.get("taxonomy", {}).get("tags", 0),
            "taxonomy_total": promotion.get("taxonomy", {}).get("canonical_records", 0),
            "articles": promotion.get("articles", {}).get("canonical_records", 0),
            "authors": authors.get("canonical_records", 0),
            "discussions": discussions.get("canonical_records", 0),
            "discussion_roots": discussions.get("roots", 0),
            "discussion_replies": discussions.get("replies", 0),
            "discussion_container_records": discussions.get("container_record", 0),
            "menus": additional.get("menus", {}).get("canonical_records", 0),
            "icons": additional.get("icons", {}).get("canonical_records", 0),
            "icon_maps": additional.get("icons", {}).get("icon_map_records", 0),
            "creatives": additional.get("advertising", {}).get("creative_records", 0),
            "placements": additional.get("advertising", {}).get("placement_records", 0),
            "media_assets": additional.get("media", {}).get("canonical_records", 0),
            "site_settings": additional.get("site_settings", {}).get("canonical_records", 0),
            "design_tokens": additional.get("design", {}).get("design_token_records", 0),
            "themes": additional.get("design", {}).get("theme_records", 0),
            "additional_records_excluding_relationships": additional_record_count,
            "total_canonical_records_excluding_relationships": core_record_count + additional_record_count,
        },
        "relationship_indexes": {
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
            "same_identity_media_fallbacks_verified": fallback_count,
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
        ],
        "identity_boundary": promotion.get("identity_boundary"),
        "additional_scope_boundary": additional.get("scope_boundary"),
        "source_validation": additional.get("source_validation", {}),
        "navigation_call_sites": additional.get("menus", {}),
        "advertising_inventory": additional.get("advertising", {}),
        "media_inventory": additional.get("media", {}),
        "design_inventory": additional.get("design", {}),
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
    media_errors = validate_media_fallbacks(media, ROOT)
    report = build_report(
        promotion, taxonomy, membership, media, additional,
        args.test_log.read_text(encoding="utf-8"),
        media_errors, args.deterministic_check_passed, args.whitespace_check_passed,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["status"] in {"passed", "passed_with_documented_exceptions"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
