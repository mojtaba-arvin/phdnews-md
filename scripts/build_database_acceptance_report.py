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

    checks = {
        "repository_test_suite": {"status": "passed" if tests_passed else "failed", "test_count": test_count},
        "taxonomy_drafts": {"status": "passed" if taxonomy_passed else "failed", "documents": taxonomy_count},
        "taxonomy_membership": {
            "status": "passed" if membership_passed else "failed",
            "edge_count": membership_count,
            "dispositions": dispositions,
        },
        "media_fallbacks": {
            "status": "passed" if media_passed else "failed",
            "fallback_count": fallback_count,
            "affected_url_occurrences": media_summary.get("affected_url_occurrences", 0),
            "validation_errors": media_errors,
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
    success = all(item["status"] == "passed" for item in checks.values())
    authors = promotion.get("authors", {})
    discussions = promotion.get("discussions", {})
    return {
        "schema_version": 1,
        "status": "passed" if success else "failed",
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
        },
        "relationship_indexes": {
            "canonical_unique_edges": relationships.get("canonical_unique_edges", 0),
            "forward_sources": relationships.get("forward_sources", 0),
            "reverse_targets": relationships.get("reverse_targets", 0),
            "adjacency_nodes": relationships.get("adjacency_nodes", 0),
            "index_files": 5,
        },
        "explicit_identity_and_source_boundaries": {
            "wordpress_database_ids_verified": authors.get("wordpress_database_ids_verified", 0),
            "unresolved_graphql_author_projections": authors.get("unresolved_graphql_author_projections", 0),
            "author_identity_basis": authors.get("identity_basis"),
            "discussion_author_ids_linked_by_name": discussions.get("author_ids_linked_by_name", 0),
            "special_discussion_container_body": "unavailable_in_pinned_build",
            "missing_exact_media_variants": media_summary.get("missing_exact_paths", 0),
            "same_identity_media_fallbacks_verified": fallback_count,
        },
        "supporting_reports": [
            "migration/reports/taxonomy-markdown-draft-validation.json",
            "migration/reports/taxonomy-membership-reconciliation.json",
            "migration/reports/content-media-format-fallbacks.json",
            "migration/reports/canonical-database-promotion.json",
            "migration/reports/canonical-database-exceptions.jsonl",
            "migration/reports/author-identity-candidates.jsonl",
        ],
        "identity_boundary": promotion.get("identity_boundary"),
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
    media_errors = validate_media_fallbacks(media, ROOT)
    report = build_report(
        promotion, taxonomy, membership, media,
        args.test_log.read_text(encoding="utf-8"),
        media_errors, args.deterministic_check_passed, args.whitespace_check_passed,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
