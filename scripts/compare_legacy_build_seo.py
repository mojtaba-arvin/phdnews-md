#!/usr/bin/env python3
"""Compare canonical SEO route metadata with a pinned legacy Gatsby Build snapshot.

This is an offline migration/evidence utility. Gatsby is not a runtime dependency.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "migration/manifests/route-page-data-paths.json"
DEFAULT_METADATA = ROOT / "generated/seo/route-metadata.json"
DEFAULT_OUTPUT = ROOT / "migration/reports/seo-legacy-build-route-comparison.json"
DEFAULT_SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"


class ComparisonError(ValueError):
    """Raised when the pinned source inventory cannot be compared completely."""


def normalized(value: Any) -> Any:
    return None if value == "" else value


def find_legacy_seo(payload: dict[str, Any]) -> dict[str, Any] | None:
    data = payload.get("result", {}).get("data", {})
    if not isinstance(data, dict):
        return None
    for key in ("post", "cat", "tag", "page", "topic", "discussion"):
        candidate = data.get(key)
        if isinstance(candidate, dict) and isinstance(candidate.get("seo"), dict):
            return candidate["seo"]
    for candidate in data.values():
        if isinstance(candidate, dict) and isinstance(candidate.get("seo"), dict):
            return candidate["seo"]
    return None


def json_types(value: Any) -> list[str]:
    if not isinstance(value, dict):
        return []
    nodes = value.get("@graph")
    if not isinstance(nodes, list):
        nodes = [value]
    types: set[str] = set()
    for node in nodes:
        if not isinstance(node, dict):
            continue
        node_type = node.get("@type")
        if isinstance(node_type, str):
            types.add(node_type)
        elif isinstance(node_type, list):
            types.update(item for item in node_type if isinstance(item, str))
    return sorted(types)


def stable_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def compare_route(route: dict[str, Any], source_root: Path) -> dict[str, Any]:
    source_path = route.get("source_path")
    if not isinstance(source_path, str) or not source_path:
        raise ComparisonError(f"route has no source_path: {route.get('route')!r}")
    path = source_root / source_path
    if not path.is_file():
        raise ComparisonError(f"pinned Build payload is missing: {source_path}")
    raw = path.read_bytes()
    try:
        payload = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ComparisonError(f"invalid JSON in {source_path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ComparisonError(f"page-data root must be an object: {source_path}")

    seo = find_legacy_seo(payload)
    legacy_structured = None
    structured_valid: bool | None = None
    structured_raw_present = bool(
        seo and isinstance(seo.get("sc"), dict) and seo["sc"].get("raw") not in (None, "")
    )
    if structured_raw_present:
        try:
            legacy_structured = json.loads(seo["sc"]["raw"])
            structured_valid = isinstance(legacy_structured, dict)
            if not structured_valid:
                legacy_structured = None
        except (TypeError, json.JSONDecodeError):
            structured_valid = False

    current_og = route.get("open_graph") or {}
    current_twitter = route.get("twitter") or {}
    legacy = {
        "title": normalized(seo.get("title")) if seo else None,
        "description": normalized(seo.get("md")) if seo else None,
        "canonical_url_candidate": normalized(seo.get("ca")) if seo else None,
        "open_graph": {
            "title": normalized(seo.get("ot")) if seo else None,
            "description": normalized(seo.get("od")) if seo else None,
            "image": normalized(seo.get("oi")) if seo else None,
        },
        "twitter": {
            "title": normalized(seo.get("tt")) if seo else None,
            "description": normalized(seo.get("td")) if seo else None,
            "image": normalized(seo.get("ti")) if seo else None,
        },
    }
    current = {
        "title": route.get("title"),
        "description": route.get("description"),
        "canonical_url_candidate": route.get("canonical_url_candidate"),
        "open_graph": {
            "title": current_og.get("title"),
            "description": current_og.get("description"),
            "image": current_og.get("image", current_og.get("image_url")),
        },
        "twitter": {
            "title": current_twitter.get("title"),
            "description": current_twitter.get("description"),
            "image": current_twitter.get("image", current_twitter.get("image_url")),
        },
    }

    differences: dict[str, Any] = {}
    for field in ("title", "description", "canonical_url_candidate"):
        if legacy[field] != current[field]:
            differences[field] = {"legacy": legacy[field], "current": current[field]}
    for family in ("open_graph", "twitter"):
        for field in ("title", "description", "image"):
            if legacy[family][field] != current[family][field]:
                differences[f"{family}.{field}"] = {
                    "legacy": legacy[family][field],
                    "current": current[family][field],
                }

    current_structured = route.get("structured_data")
    structured_equal = (
        not structured_raw_present and current_structured is None
    ) or (
        structured_raw_present
        and structured_valid is True
        and legacy_structured is not None
        and current_structured is not None
        and stable_json(legacy_structured) == stable_json(current_structured)
    )
    if not structured_equal:
        differences["structured_data"] = {
            "legacy_present": legacy_structured is not None,
            "legacy_valid": structured_valid,
            "current_present": current_structured is not None,
            "legacy_types": json_types(legacy_structured),
            "current_types": json_types(current_structured),
        }

    legacy_fields = []
    if seo:
        legacy_fields = [
            field for field in ("title", "md", "ca", "ot", "od", "oi", "tt", "td", "ti")
            if normalized(seo.get(field)) is not None
        ]
        if isinstance(seo.get("sc"), dict) and seo["sc"].get("raw") not in (None, ""):
            legacy_fields.append("structured_data")

    return {
        "route": route.get("route"),
        "legacy_route": payload.get("path"),
        "family": route.get("family"),
        "source_path": source_path,
        "source_file_sha256": hashlib.sha256(raw).hexdigest(),
        "legacy_seo_present": seo is not None,
        "legacy_fields": legacy_fields,
        "legacy_structured_data_valid": structured_valid,
        "legacy_structured_data_types": json_types(legacy_structured),
        "current_disposition": route.get("metadata_disposition"),
        "current_robots": route.get("robots"),
        "current_sitemap_eligible": route.get("sitemap_eligible"),
        "current_news_sitemap_eligible": route.get("news_sitemap_eligible"),
        "difference_fields": sorted(differences),
        "differences": differences,
    }


def build_comparison(
    manifest: dict[str, Any],
    metadata: dict[str, Any],
    source_root: Path,
    source_commit: str,
) -> dict[str, Any]:
    expected_paths = manifest.get("files")
    routes = metadata.get("routes")
    if not isinstance(expected_paths, list) or not isinstance(routes, list):
        raise ComparisonError("manifest.files and route_metadata.routes must be arrays")
    if len(expected_paths) != len(routes):
        raise ComparisonError(
            f"route inventory mismatch: manifest={len(expected_paths)} metadata={len(routes)}"
        )
    if len(set(expected_paths)) != len(expected_paths):
        raise ComparisonError("manifest contains duplicate source paths")
    routes_by_path = {route.get("source_path"): route for route in routes}
    if set(expected_paths) != set(routes_by_path):
        raise ComparisonError("manifest source paths do not exactly match route metadata")

    comparisons = [
        compare_route(routes_by_path[path], source_root)
        for path in expected_paths
    ]
    comparisons.sort(key=lambda item: item["route"] or "")
    field_counts: dict[str, int] = {}
    for item in comparisons:
        for field in item["difference_fields"]:
            field_counts[field] = field_counts.get(field, 0) + 1

    source = manifest.get("source", {})
    summary = {
        "route_count": len(comparisons),
        "legacy_seo_present_count": sum(item["legacy_seo_present"] for item in comparisons),
        "legacy_seo_missing_count": sum(not item["legacy_seo_present"] for item in comparisons),
        "legacy_structured_data_valid_count": sum(item["legacy_structured_data_valid"] is True for item in comparisons),
        "legacy_structured_data_invalid_count": sum(item["legacy_structured_data_valid"] is False for item in comparisons),
        "exact_metadata_match_count": sum(not item["difference_fields"] for item in comparisons),
        "metadata_difference_count": sum(bool(item["difference_fields"]) for item in comparisons),
        "route_path_mismatch_count": sum(
            bool(item["legacy_route"]) and item["legacy_route"] != item["route"]
            for item in comparisons
        ),
        "field_difference_counts": dict(sorted(field_counts.items())),
    }
    return {
        "schema_version": 1,
        "comparison_type": "legacy_build_vs_canonical_seo_route_metadata",
        "source": {
            "repository": "p1458/phdnews",
            "source_commit": source_commit,
            "build_commit": source.get("source_commit"),
            "route_page_data_manifest": "migration/manifests/route-page-data-paths.json",
        },
        "target": {
            "repository": "mojtaba-arvin/phdnews-md",
            "route_metadata": "generated/seo/route-metadata.json",
            "route_report_sha256": metadata.get("route_report_sha256"),
        },
        "method": {
            "source_fields": {
                "title": "seo.title",
                "description": "seo.md",
                "canonical_url_candidate": "seo.ca",
                "open_graph": {"title": "seo.ot", "description": "seo.od", "image": "seo.oi"},
                "twitter": {"title": "seo.tt", "description": "seo.td", "image": "seo.ti"},
                "structured_data": "seo.sc.raw",
            },
            "comparison": (
                "Empty legacy strings normalize to null. JSON-LD is compared as parsed JSON "
                "with object keys sorted. Emitted canonical URL and robots/sitemap dispositions "
                "are recorded separately; they are not treated as legacy canonical candidates."
            ),
        },
        "summary": summary,
        "routes": comparisons,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-build-root", type=Path, required=True)
    parser.add_argument("--source-commit", default=DEFAULT_SOURCE_COMMIT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--route-metadata", type=Path, default=DEFAULT_METADATA)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    metadata = json.loads(args.route_metadata.read_text(encoding="utf-8"))
    report = build_comparison(manifest, metadata, args.legacy_build_root, args.source_commit)
    report["source"]["route_page_data_manifest_sha256"] = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    report["target"]["route_metadata_file_sha256"] = hashlib.sha256(args.route_metadata.read_bytes()).hexdigest()
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.check:
        if not args.output.is_file() or args.output.read_text(encoding="utf-8") != rendered:
            raise SystemExit(f"legacy Build comparison report is stale: {args.output}")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(
        f"routes={report['summary']['route_count']} "
        f"exact={report['summary']['exact_metadata_match_count']} "
        f"different={report['summary']['metadata_difference_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
