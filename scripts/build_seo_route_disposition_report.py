#!/usr/bin/env python3
"""Evaluate SEO dispositions for the pinned public Build route inventory.

This is a read-only migration evaluator. It never makes draft records indexable.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path("migration/manifests/route-page-data-paths.json")
INVENTORY = Path("migration/inventory/public-page-data-route-family-inventory.yaml")
REPORT = Path("migration/reports/seo-route-disposition-report.json")
PREFIX = "gatsby-site/public/page-data/"
SUFFIX = "/page-data.json"
EXPECTED = {
    "not_found": 2, "home": 1, "article_post": 33, "shared_landing": 33,
    "discussion_status": 45, "category_index": 13,
    "category_post_pagination": 14, "category_topic_pagination": 3,
    "hashtag_index": 255, "hashtag_post_pagination": 13,
    "topics_archive_first_page": 1, "topics_archive_pagination": 7,
    "offline_fallback": 1,
}


class RouteInventoryError(ValueError):
    pass


def route_path(source_path: str) -> str:
    if not source_path.startswith(PREFIX) or not source_path.endswith(SUFFIX):
        raise RouteInventoryError(f"unexpected route manifest path: {source_path}")
    value = source_path[len(PREFIX):-len(SUFFIX)]
    if value == "index":
        return "/"
    if value == "404":
        return "/404/"
    if value == "404.html":
        return "/404.html/"
    if value == "offline-plugin-app-shell-fallback":
        return "/offline-plugin-app-shell-fallback/"
    return "/" + value.strip("/") + "/"


def classify(source_path: str) -> tuple[str, str | None]:
    value = source_path[len(PREFIX):-len(SUFFIX)]
    parts = value.split("/")
    if value in {"404", "404.html"}:
        return "not_found", None
    if value == "offline-plugin-app-shell-fallback":
        return "offline_fallback", None
    if value == "index":
        return "home", None
    if parts[0] == "shared":
        if len(parts) == 2:
            return "shared_landing", parts[1]
        if len(parts) == 3:
            return "article_post", parts[1]
    if parts[0] == "status" and len(parts) == 2:
        return "discussion_status", parts[1]
    if parts[0] == "channels":
        if len(parts) == 2:
            return "category_index", parts[1]
        if len(parts) == 4 and parts[2] == "page":
            return "category_post_pagination", parts[1]
        if len(parts) == 5 and parts[2:] == ["topics", "page", parts[4]]:
            return "category_topic_pagination", parts[1]
    if parts[0] == "hashtags":
        if len(parts) == 2:
            return "hashtag_index", parts[1]
        if len(parts) == 4 and parts[2] == "page":
            return "hashtag_post_pagination", parts[1]
    if parts[0] == "topics":
        if len(parts) == 1:
            return "topics_archive_first_page", None
        if len(parts) == 3 and parts[1] == "page":
            return "topics_archive_pagination", None
    raise RouteInventoryError(f"unclassified route: {source_path}")


def build_report(root: Path = ROOT) -> dict:
    manifest_path = root / MANIFEST
    inventory_path = root / INVENTORY
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    inventory = yaml.safe_load(inventory_path.read_text(encoding="utf-8"))
    if manifest.get("source_commit") != inventory.get("source", {}).get("build_commit"):
        raise RouteInventoryError("manifest and route inventory Build SHAs differ")
    paths = manifest.get("files")
    if not isinstance(paths, list) or len(paths) != manifest.get("route_page_data_count"):
        raise RouteInventoryError("route manifest count does not match its file list")
    if len(paths) != 421:
        raise RouteInventoryError(f"expected 421 pinned routes, found {len(paths)}")
    if len(paths) != len(set(paths)):
        raise RouteInventoryError("route manifest contains duplicate paths")

    routes = []
    counts = Counter()
    for source_path in sorted(paths, key=route_path):
        family, key = classify(source_path)
        counts[family] += 1
        route = {
            "source_path": source_path,
            "route": route_path(source_path),
            "family": family,
            "canonical_target": None,
            "canonical_url": None,
            "robots": "noindex,follow",
            "sitemap_eligible": False,
            "news_sitemap_eligible": False,
            "reason": "canonical_record_not_approved_for_publication",
        }
        if family == "article_post" and key:
            route["canonical_target"] = f"article:{key}"
            route["reason"] = "canonical_article_record_is_migration_draft"
        elif family == "shared_landing" and key:
            route["canonical_target"] = f"article:{key}"
            route["reason"] = "distinct_shared_route_has_no_approved_canonical_or_redirect_rule"
        elif family == "discussion_status" and key:
            route["canonical_target"] = f"discussion_entry:{key}"
            route["reason"] = "discussion_publication_and_moderation_state_not_approved"
        elif family == "home":
            route["canonical_target"] = "page:home"
        elif family == "topics_archive_first_page":
            route["canonical_target"] = "page:topics"
        elif family in {"not_found", "offline_fallback"}:
            route["robots"] = "noindex,nofollow"
            route["reason"] = "non_content_fallback_route"
        elif family in {"category_post_pagination", "category_topic_pagination"} and key:
            route["canonical_target"] = f"/channels/{key}/"
            route["reason"] = "pagination_metadata_inherited_from_exact_base_category_record_noindex"
        elif family == "hashtag_post_pagination" and key:
            route["canonical_target"] = f"/hashtags/{key}/"
            route["reason"] = "pagination_metadata_inherited_from_exact_base_tag_record_noindex"
        elif family.endswith("_pagination"):
            route["reason"] = "pagination_canonical_policy_requires_reviewed_source_rule"
        elif family in {"category_index", "hashtag_index"}:
            route["reason"] = "taxonomy_archive_publication_policy_not_approved"
        routes.append(route)

    expected_inventory = {
        item["id"]: item["count"] for item in inventory.get("route_families", [])
    }
    if dict(counts) != EXPECTED or expected_inventory != EXPECTED:
        raise RouteInventoryError(
            f"route family count mismatch: observed={dict(sorted(counts.items()))}, "
            f"expected={EXPECTED}, inventory={expected_inventory}"
        )
    return {
        "schema_version": 1,
        "source": {
            "repository": inventory["source"]["repository"],
            "source_commit": inventory["source"]["source_commit"],
            "build_commit": inventory["source"]["build_commit"],
            "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        },
        "summary": {
            "route_count": len(routes),
            "classified_count": sum(counts.values()),
            "unclassified_count": 0,
            "family_counts": dict(sorted(counts.items())),
            "index_count": 0,
            "noindex_count": len(routes),
            "sitemap_eligible_count": 0,
            "news_sitemap_eligible_count": 0,
        },
        "feeds": {
            "rss.xml": {"status": "omitted", "reason": "no approved canonical published items and channel metadata contract"},
            "rss-news.xml": {"status": "omitted", "reason": "no approved canonical published articles"},
            "rss-topics.xml": {"status": "omitted", "reason": "canonical topic records and eligible relationships are unavailable"},
            "rss-replies.xml": {"status": "omitted", "reason": "canonical reply records and eligible relationships are unavailable"},
        },
        "routes": routes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=REPORT)
    parser.add_argument("--check", action="store_true", help="fail if the committed report differs")
    args = parser.parse_args()
    report = build_report(args.root)
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    output = args.root / args.output
    if args.check:
        if not output.exists() or output.read_text(encoding="utf-8") != rendered:
            raise SystemExit("SEO route disposition report is stale; regenerate it")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    print(f"routes={report['summary']['route_count']} noindex={report['summary']['noindex_count']} sitemap={report['summary']['sitemap_eligible_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
