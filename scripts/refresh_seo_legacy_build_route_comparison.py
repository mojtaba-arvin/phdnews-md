#!/usr/bin/env python3
"""Refresh the 421-route legacy SEO comparison after canonical metadata generation."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.promote_taxonomy_seo_from_build import (
    BUILD_COMMIT,
    SOURCE_COMMIT,
    SOURCE_REPOSITORY,
    git_blob_sha,
    sha256,
    validate_jsonld,
    PromotionError,
)
from scripts.build_seo_discovery_artifacts import load_canonical_records
from scripts.build_seo_route_metadata import (
    canonical_urls_equivalent,
    load_article_route_metadata_snapshots,
)

MANIFEST = Path("migration/manifests/taxonomy-route-payload-materialization.json")
ROUTE_METADATA = Path("generated/seo/route-metadata.json")
COMPARISON_REPORT = Path("migration/reports/seo-legacy-build-route-comparison.json")


class RefreshError(ValueError):
    pass


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RefreshError(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise RefreshError(f"JSON root must be an object: {path}")
    return value


def normalized(value):
    return None if value in (None, "") else value


def json_types(value) -> list[str]:
    if not isinstance(value, dict):
        return []
    graph = value.get("@graph")
    if not isinstance(graph, list):
        graph = [value]
    types = set()
    for node in graph:
        if not isinstance(node, dict):
            continue
        node_type = node.get("@type")
        if isinstance(node_type, str):
            types.add(node_type)
        elif isinstance(node_type, list):
            types.update(item for item in node_type if isinstance(item, str))
    return sorted(types)


def stable_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def base_taxonomy_route(route: str, family: str) -> str:
    if family in {"category_index", "hashtag_index"}:
        return route
    if family in {"category_post_pagination", "hashtag_post_pagination"}:
        base, count = re.subn(r"/page/\d+/$", "/", route)
    elif family == "category_topic_pagination":
        base, count = re.subn(r"/topics/page/\d+/$", "/", route)
    else:
        raise RefreshError(f"unsupported taxonomy route family: {family}")
    if count != 1:
        raise RefreshError(f"pagination route does not have one exact base route: {route}")
    return base


def route_differences(legacy: dict, current: dict, legacy_structured, legacy_status: str,
                      current_structured, current_status: str) -> dict:
    current_og = current.get("open_graph") or {}
    current_twitter = current.get("twitter") or {}
    legacy_values = {
        "title": normalized(legacy.get("title")),
        "description": normalized(legacy.get("md")),
        "canonical_url_candidate": normalized(legacy.get("ca")),
        "open_graph": {
            "title": normalized(legacy.get("ot")),
            "description": normalized(legacy.get("od")),
            "image": normalized(legacy.get("oi")),
        },
        "twitter": {
            "title": normalized(legacy.get("tt")),
            "description": normalized(legacy.get("td")),
            "image": normalized(legacy.get("ti")),
        },
    }
    current_values = {
        "title": normalized(current.get("title")),
        "description": normalized(current.get("description")),
        "canonical_url_candidate": normalized(current.get("canonical_url_candidate")),
        "open_graph": {
            "title": normalized(current_og.get("title")),
            "description": normalized(current_og.get("description")),
            "image": normalized(current_og.get("image_url_candidate", current_og.get("image_url", current_og.get("image")))),
        },
        "twitter": {
            "title": normalized(current_twitter.get("title")),
            "description": normalized(current_twitter.get("description")),
            "image": normalized(current_twitter.get("image_url_candidate", current_twitter.get("image_url", current_twitter.get("image")))),
        },
    }
    differences = {}
    for field in ("title", "description", "canonical_url_candidate"):
        if legacy_values[field] != current_values[field]:
            if field == "canonical_url_candidate" and canonical_urls_equivalent(
                legacy_values[field], current_values[field]
            ):
                continue
            differences[field] = {"legacy": legacy_values[field], "current": current_values[field]}
    for channel in ("open_graph", "twitter"):
        for field in ("title", "description", "image"):
            if legacy_values[channel][field] != current_values[channel][field]:
                differences[f"{channel}.{field}"] = {
                    "legacy": legacy_values[channel][field],
                    "current": current_values[channel][field],
                }
    structured_equal = (
        legacy_status == "missing" and current_structured is None
    ) or (
        legacy_status == "valid"
        and current_status == "valid"
        and legacy_structured is not None
        and current_structured is not None
        and stable_json(legacy_structured) == stable_json(current_structured)
    )
    if not structured_equal:
        differences["structured_data"] = {
            "legacy_present": legacy_status != "missing",
            "legacy_valid": legacy_status == "valid",
            "current_present": current_structured is not None,
            "legacy_types": json_types(legacy_structured),
            "current_types": json_types(current_structured),
        }
    return differences



def canonical_url_normalizations(legacy: dict, current: dict) -> dict:
    legacy_url = normalized(legacy.get("ca"))
    current_url = normalized(current.get("canonical_url_candidate"))
    if legacy_url and current_url and legacy_url != current_url and canonical_urls_equivalent(legacy_url, current_url):
        return {
            "canonical_url_candidate": {
                "legacy": legacy_url,
                "canonical": current_url,
                "rule": "same_scheme_authority_and_decoded_path_segments",
            }
        }
    return {}


def build_plan(root: Path, expected_families: dict | None = None) -> tuple[bytes, dict]:
    manifest = read_json(root / MANIFEST)
    metadata = read_json(root / ROUTE_METADATA)
    report = read_json(root / COMPARISON_REPORT)
    source = manifest.get("source", {})
    if source.get("repository") != SOURCE_REPOSITORY or source.get("commit") != BUILD_COMMIT:
        raise RefreshError("taxonomy materialization manifest is not pinned to the expected Build")
    if report.get("source", {}).get("source_commit") != SOURCE_COMMIT:
        raise RefreshError("comparison report source commit is not the pinned source commit")
    if report.get("source", {}).get("build_commit") != BUILD_COMMIT:
        raise RefreshError("comparison report Build commit is not the pinned Build")
    metadata_source = metadata.get("source", {})
    if metadata_source.get("source_commit") not in (None, SOURCE_COMMIT):
        raise RefreshError("route metadata source commit mismatch")
    if metadata_source.get("build_commit") not in (None, BUILD_COMMIT):
        raise RefreshError("route metadata Build commit mismatch")

    manifest_files = manifest.get("files")
    report_routes = report.get("routes")
    metadata_routes = metadata.get("routes")
    if not all(isinstance(value, list) for value in (manifest_files, report_routes, metadata_routes)):
        raise RefreshError("manifest, comparison report, and route metadata must contain arrays")
    report_by_route = {item.get("route"): item for item in report_routes}
    metadata_by_route = {item.get("route"): item for item in metadata_routes}
    if len(report_by_route) != len(report_routes) or len(metadata_by_route) != len(metadata_routes):
        raise RefreshError("duplicate route identity in comparison or metadata report")
    if set(report_by_route) != set(metadata_by_route):
        raise RefreshError("comparison report and route metadata route inventories differ")

    entries_by_source = {item.get("source_path"): item for item in manifest_files}
    if len(entries_by_source) != len(manifest_files):
        raise RefreshError("duplicate source path in taxonomy materialization manifest")

    article_routes = [
        item for item in metadata_routes
        if item.get("family") in {"article_post", "shared_landing"}
    ]
    article_snapshots = {}
    article_records = {}
    if expected_families is None:
        article_snapshots, snapshot_build_commit = load_article_route_metadata_snapshots(root)
        if snapshot_build_commit != BUILD_COMMIT:
            raise RefreshError("article SEO snapshots are not pinned to the expected Build commit")
        article_records, _site_name = load_canonical_records(root)
        article_family_counts = {
            family: sum(item.get("family") == family for item in article_routes)
            for family in ("article_post", "shared_landing")
        }
        if article_family_counts != {"article_post": 33, "shared_landing": 33} or len(article_snapshots) != 66:
            raise RefreshError(f"unexpected article route inventory: {article_family_counts}")
        article_ids = set()
        for current in article_routes:
            route = current.get("route")
            family = current.get("family")
            snapshot = article_snapshots.get(route)
            if snapshot is None:
                raise RefreshError(f"missing pinned article route snapshot: {route}")
            post_id = snapshot.get("post_id")
            record = article_records.get(post_id)
            prior = report_by_route.get(route)
            if record is None or record.get("type") != "article" or record.get("route") != snapshot.get("post_uri"):
                raise RefreshError(f"Build post identity does not resolve to the exact canonical article record: {route}")
            if current.get("source_record_id") != post_id:
                raise RefreshError(f"route metadata does not use the exact article record: {route}")
            if prior is None or prior.get("source_blob_sha") != snapshot.get("source_blob_sha") or prior.get("source_content_sha256") != snapshot.get("source_content_sha256"):
                raise RefreshError(f"article route source digest differs from pinned comparison evidence: {route}")
            if family == "article_post" and unquote(route) != unquote(record["route"]):
                raise RefreshError(f"article-post route does not match canonical article route: {route}")
            if family == "shared_landing":
                expected_landing = f"/shared/{post_id.split(':', 1)[1]}/"
                inheritance = current.get("metadata_inheritance") or {}
                if route != expected_landing or inheritance.get("type") != "exact_article_record" or inheritance.get("source_route") != record["route"] or inheritance.get("source_record_id") != post_id:
                    raise RefreshError(f"shared landing does not inherit the exact canonical article record: {route}")
            article_ids.add(post_id)
        if len(article_ids) != 33:
            raise RefreshError("article route snapshots do not cover 33 unique canonical article records")

    taxonomy_routes = [
        item for item in metadata_routes
        if item.get("family") in {
            "category_index", "hashtag_index",
            "category_post_pagination", "category_topic_pagination", "hashtag_post_pagination",
        }
    ]
    expected_families = expected_families or {
        "category_index": 13,
        "hashtag_index": 255,
        "category_post_pagination": 14,
        "category_topic_pagination": 3,
        "hashtag_post_pagination": 13,
    }
    family_counts = {
        family: sum(item.get("family") == family for item in taxonomy_routes)
        for family in expected_families
    }
    if len(taxonomy_routes) != sum(expected_families.values()) or family_counts != expected_families:
        raise RefreshError(f"unexpected taxonomy route inventory: {family_counts}")

    structured_counts = {"valid": 0, "invalid": 0, "unsupported": 0, "missing": 0}
    exact_count = 0
    for current in sorted(taxonomy_routes, key=lambda item: item["route"]):
        route = current.get("route")
        family = current.get("family")
        source_path = current.get("source_path")
        if not all(isinstance(value, str) and value for value in (route, source_path)):
            raise RefreshError(f"taxonomy route is missing exact identity: {current}")
        prior = report_by_route.get(route)
        if prior is None or prior.get("source_path") != source_path or prior.get("family") != family:
            raise RefreshError(f"comparison report does not identify the same route/source: {route}")
        entry = entries_by_source.get(source_path)
        if entry is None:
            raise RefreshError(f"no materialized payload manifest entry: {source_path}")
        destination = entry.get("destination_path")
        if not isinstance(destination, str) or not destination.startswith(
            "migration/snapshots/build/taxonomy-route-payloads/"
        ):
            raise RefreshError(f"payload destination is outside immutable Build snapshots: {source_path}")
        raw = (root / destination).read_bytes()
        blob = git_blob_sha(raw)
        if blob != entry.get("source_git_blob_sha") or blob != entry.get("destination_git_blob_sha"):
            raise RefreshError(f"payload Git blob digest mismatch: {source_path}")
        if blob != prior.get("source_blob_sha") or sha256(raw) != prior.get("source_content_sha256"):
            raise RefreshError(f"payload differs from pinned route comparison evidence: {source_path}")
        try:
            payload = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RefreshError(f"invalid pinned Build payload {source_path}: {exc}") from exc
        if not isinstance(payload, dict) or payload.get("path") != route:
            raise RefreshError(f"payload page path does not exactly match route: {route}")
        entity_key = "cat" if family in {
            "category_index", "category_post_pagination", "category_topic_pagination"
        } else "tag"
        entity = payload.get("result", {}).get("data", {}).get(entity_key)
        if not isinstance(entity, dict) or not isinstance(entity.get("uri"), str):
            raise RefreshError(f"taxonomy entity is missing from source payload: {route}")
        base_route = base_taxonomy_route(route, family)
        if unquote(entity["uri"]) != unquote(base_route):
            raise RefreshError(f"taxonomy entity URI does not resolve to exact base route: {route}")
        base_item = metadata_by_route.get(base_route)
        expected_base_family = "category_index" if entity_key == "cat" else "hashtag_index"
        if (
            base_item is None
            or base_item.get("family") != expected_base_family
            or not current.get("source_record_id")
            or current.get("source_record_id") != base_item.get("source_record_id")
        ):
            raise RefreshError(f"pagination route does not inherit the exact base taxonomy record: {route}")
        if family.endswith("_pagination"):
            inheritance = current.get("metadata_inheritance") or {}
            if (
                inheritance.get("type") != "exact_base_taxonomy_record"
                or inheritance.get("source_route") != base_route
                or inheritance.get("source_record_id") != current.get("source_record_id")
            ):
                raise RefreshError(f"pagination metadata inheritance evidence is missing or inconsistent: {route}")
        legacy = entity.get("seo")
        if not isinstance(legacy, dict):
            raise RefreshError(f"legacy SEO object missing for exact taxonomy route: {route}")

        raw_structured = (legacy.get("sc") or {}).get("raw") if isinstance(legacy.get("sc"), dict) else None
        legacy_structured = None
        legacy_types = []
        if raw_structured in (None, ""):
            legacy_status = "missing"
        elif not isinstance(raw_structured, str):
            legacy_status = "invalid"
        else:
            validation = validate_jsonld(raw_structured, base_route)
            legacy_status = validation["status"]
            legacy_types = validation.get("types", [])
            try:
                legacy_structured = json.loads(raw_structured)
            except json.JSONDecodeError:
                legacy_structured = None
        structured_counts[legacy_status] += 1

        current_structured = current.get("structured_data")
        if current_structured is None:
            current_status = "missing"
        else:
            current_validation = validate_jsonld(
                json.dumps(current_structured, ensure_ascii=False), base_route
            )
            current_status = current_validation["status"]
        differences = route_differences(
            legacy, current, legacy_structured, legacy_status,
            current_structured, current_status,
        )
        prior.update({
            "legacy_route": payload.get("path"),
            "legacy_seo_present": True,
            "legacy_fields": [
                field for field in ("title", "md", "ca", "ot", "od", "oi", "tt", "td", "ti")
                if normalized(legacy.get(field)) is not None
            ] + (["structured_data"] if raw_structured not in (None, "") else []),
            "legacy_structured_data_valid": legacy_status == "valid",
            "legacy_structured_data_types": legacy_types,
            "current_disposition": current.get("metadata_disposition"),
            "current_source_record_id": current.get("source_record_id"),
            "current_metadata_inheritance": current.get("metadata_inheritance"),
            "current_robots": current.get("robots"),
            "current_sitemap_eligible": bool(current.get("sitemap_eligible")),
            "current_news_sitemap_eligible": bool(current.get("news_sitemap_eligible")),
            "difference_fields": sorted(differences),
            "differences": differences,
            "normalizations": canonical_url_normalizations(legacy, current),
            "current_structured_data_present": current_structured is not None,
            "current_structured_data_types": json_types(current_structured),
            "current_structured_data_valid": current_status == "valid" if current_structured is not None else None,
        })
        if not differences:
            exact_count += 1


    if expected_families is None:
        for current in sorted(article_routes, key=lambda item: item["route"]):
            route = current["route"]
            snapshot = article_snapshots[route]
            record = article_records[snapshot["post_id"]]
            prior = report_by_route[route]
            source_seo = snapshot["seo"]
            legacy = {
                "title": source_seo.get("title"),
                "md": source_seo.get("meta_description"),
                "ca": source_seo.get("canonical_url_candidate"),
                "ot": (source_seo.get("open_graph") or {}).get("title"),
                "od": (source_seo.get("open_graph") or {}).get("description"),
                "oi": (source_seo.get("open_graph") or {}).get("image_url_candidate"),
                "tt": (source_seo.get("twitter") or {}).get("title"),
                "td": (source_seo.get("twitter") or {}).get("description"),
                "ti": (source_seo.get("twitter") or {}).get("image_url_candidate"),
            }
            raw_structured = source_seo.get("structured_data_raw")
            legacy_structured = None
            legacy_types = []
            if raw_structured in (None, ""):
                legacy_status = "missing"
            elif not isinstance(raw_structured, str):
                legacy_status = "invalid"
            else:
                validation = validate_jsonld(raw_structured, record["route"])
                legacy_status = validation["status"]
                legacy_types = validation.get("types", [])
                try:
                    legacy_structured = json.loads(raw_structured)
                except json.JSONDecodeError:
                    legacy_structured = None
            current_structured = current.get("structured_data")
            if current_structured is None:
                current_status = "missing"
            else:
                current_status = validate_jsonld(
                    json.dumps(current_structured, ensure_ascii=False), record["route"]
                )["status"]
            differences = route_differences(
                legacy, current, legacy_structured, legacy_status,
                current_structured, current_status,
            )
            prior.update({
                "legacy_route": route,
                "legacy_seo_present": True,
                "legacy_fields": [
                    field for field in ("title", "md", "ca", "ot", "od", "oi", "tt", "td", "ti")
                    if normalized(legacy.get(field)) is not None
                ] + (["structured_data"] if raw_structured not in (None, "") else []),
                "legacy_structured_data_valid": legacy_status == "valid",
                "legacy_structured_data_types": legacy_types,
                "current_disposition": current.get("metadata_disposition"),
                "current_source_record_id": current.get("source_record_id"),
                "current_metadata_inheritance": current.get("metadata_inheritance"),
                "current_robots": current.get("robots"),
                "current_sitemap_eligible": bool(current.get("sitemap_eligible")),
                "current_news_sitemap_eligible": bool(current.get("news_sitemap_eligible")),
                "difference_fields": sorted(differences),
                "differences": differences,
                "normalizations": canonical_url_normalizations(legacy, current),
                "current_structured_data_present": current_structured is not None,
                "current_structured_data_types": json_types(current_structured),
                "current_structured_data_valid": current_status == "valid" if current_structured is not None else None,
            })

    field_counts = {}
    for item in report_routes:
        for field in item.get("difference_fields", []):
            field_counts[field] = field_counts.get(field, 0) + 1
    summary = {
        "route_count": len(report_routes),
        "legacy_seo_present_count": sum(bool(item.get("legacy_seo_present")) for item in report_routes),
        "legacy_seo_missing_count": sum(not bool(item.get("legacy_seo_present")) for item in report_routes),
        "legacy_structured_data_valid_count": sum(item.get("legacy_structured_data_valid") is True for item in report_routes),
        "legacy_structured_data_invalid_count": sum(item.get("legacy_structured_data_valid") is False for item in report_routes),
        "exact_metadata_match_count": sum(not item.get("difference_fields") for item in report_routes),
        "metadata_difference_count": sum(bool(item.get("difference_fields")) for item in report_routes),
        "route_path_mismatch_count": sum(
            bool(item.get("legacy_route")) and item.get("legacy_route") != item.get("route")
            for item in report_routes
        ),
        "field_difference_counts": dict(sorted(field_counts.items())),
    }
    report["summary"] = summary
    report["target"] = {
        **(report.get("target") or {}),
        "repository": "mojtaba-arvin/phdnews-md",
        "route_metadata": ROUTE_METADATA.as_posix(),
        "route_metadata_file_sha256": sha256((root / ROUTE_METADATA).read_bytes()),
        "route_report_sha256": metadata.get("route_report_sha256"),
    }
    pagination_count = sum(
        family_counts.get(family, 0)
        for family in (
            "category_post_pagination", "category_topic_pagination", "hashtag_post_pagination"
        )
    )
    report["taxonomy_refresh"] = {
        "route_count": len(taxonomy_routes),
        "base_taxonomy_route_count": family_counts.get("category_index", 0) + family_counts.get("hashtag_index", 0),
        "pagination_route_count": pagination_count,
        "category_route_count": family_counts.get("category_index", 0),
        "hashtag_route_count": family_counts.get("hashtag_index", 0),
        "category_post_pagination_count": family_counts.get("category_post_pagination", 0),
        "category_topic_pagination_count": family_counts.get("category_topic_pagination", 0),
        "hashtag_post_pagination_count": family_counts.get("hashtag_post_pagination", 0),
        "exact_metadata_match_count": exact_count,
        "metadata_difference_count": len(taxonomy_routes) - exact_count,
        "structured_data": structured_counts,
        "source_commit": SOURCE_COMMIT,
        "build_commit": BUILD_COMMIT,
    }
    rendered = (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return rendered, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered, report = build_plan(args.root)
    path = args.root / COMPARISON_REPORT
    if args.write:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file() or path.read_bytes() != rendered:
            path.write_bytes(rendered)
    elif not path.is_file() or path.read_bytes() != rendered:
        raise SystemExit(f"legacy Build route comparison is stale: {COMPARISON_REPORT}")
    print(json.dumps({
        "route_count": report["summary"]["route_count"],
        "exact_metadata_match_count": report["summary"]["exact_metadata_match_count"],
        "metadata_difference_count": report["summary"]["metadata_difference_count"],
        "taxonomy_refresh": report["taxonomy_refresh"],
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
