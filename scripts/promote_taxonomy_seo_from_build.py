#!/usr/bin/env python3
"""Promote SEO metadata from exact, digest-verified taxonomy Build payloads."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import phdnews_content as content

MANIFEST = Path("migration/manifests/taxonomy-route-payload-materialization.json")
ROUTE_METADATA = Path("generated/seo/route-metadata.json")
COMPARISON_REPORT = Path("migration/reports/seo-legacy-build-route-comparison.json")
REPORT = Path("migration/reconciliation/taxonomy-seo-promotion-report.json")
SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"
BUILD_COMMIT = "31e75b2f20d89b7b19db34a005246ea83cd8fae3"
SOURCE_REPOSITORY = "p1458/phdnews"
ALLOWED_JSONLD_TYPES = {
    "WebSite", "CollectionPage", "BreadcrumbList", "ListItem", "ReadAction",
    "ImageObject",
}


class PromotionError(ValueError):
    pass


def git_blob_sha(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PromotionError(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise PromotionError(f"JSON root must be an object: {path}")
    return value


def normalized_string(value, *, field: str, route: str, exceptions: list) -> str | None:
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        exceptions.append({"route": route, "field": field, "reason": "source_value_not_string"})
        return None
    if not value.strip():
        return None
    return value


def valid_absolute_http_url(value: str) -> bool:
    parsed = urlsplit(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc) and not any(ch.isspace() for ch in value)


def valid_uri_reference(value: str) -> bool:
    parsed = urlsplit(value)
    if any(ch.isspace() for ch in value):
        return False
    if parsed.scheme and parsed.scheme not in {"http", "https"}:
        return False
    if parsed.scheme in {"http", "https"} and not parsed.netloc:
        return False
    return True


def collect_jsonld_types(value) -> list[str]:
    found = set()
    def visit(item):
        if isinstance(item, dict):
            node_type = item.get("@type")
            if isinstance(node_type, str):
                found.add(node_type)
            elif isinstance(node_type, list):
                found.update(x for x in node_type if isinstance(x, str))
            for child in item.values():
                visit(child)
        elif isinstance(item, list):
            for child in item:
                visit(child)
    visit(value)
    return sorted(found)


def validate_jsonld(raw: str, route: str) -> dict:
    result = {"status": "invalid", "types": [], "errors": []}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        result["errors"].append(f"invalid_json:{exc.msg}")
        return result
    if not isinstance(value, dict):
        result["errors"].append("root_must_be_object")
        return result
    if value.get("@context") != "https://schema.org":
        result["errors"].append("unsupported_or_missing_schema_org_context")
    graph = value.get("@graph")
    if not isinstance(graph, list) or not graph:
        result["errors"].append("graph_must_be_nonempty_array")
        return result
    ids = set()
    page_nodes = []
    top_level_types = set()
    for index, node in enumerate(graph):
        if not isinstance(node, dict):
            result["errors"].append(f"graph_node_{index}_must_be_object")
            continue
        node_type = node.get("@type")
        node_types = {node_type} if isinstance(node_type, str) else set(node_type) if isinstance(node_type, list) else set()
        node_types = {item for item in node_types if isinstance(item, str)}
        if not node_types:
            result["errors"].append(f"graph_node_{index}_missing_type")
        top_level_types.update(node_types)
        unknown = sorted(node_types - ALLOWED_JSONLD_TYPES)
        if unknown:
            result["errors"].append(f"graph_node_{index}_unsupported_types:{','.join(unknown)}")
        node_id = node.get("@id")
        if node_id is not None:
            if not isinstance(node_id, str) or not node_id:
                result["errors"].append(f"graph_node_{index}_invalid_id")
            elif node_id in ids:
                result["errors"].append(f"duplicate_graph_id:{node_id}")
            else:
                ids.add(node_id)
        if "CollectionPage" in node_types:
            page_nodes.append(node)
    if not {"WebSite", "CollectionPage", "BreadcrumbList"}.issubset(top_level_types):
        result["errors"].append("required_graph_types_missing")
    decoded_route = unquote(route)
    matching_page = False
    for node in page_nodes:
        page_url = node.get("url")
        if isinstance(page_url, str) and unquote(urlsplit(page_url).path) == decoded_route:
            matching_page = True
        for key in ("isPartOf", "breadcrumb"):
            reference = node.get(key)
            if isinstance(reference, dict) and isinstance(reference.get("@id"), str):
                if reference["@id"] not in ids:
                    result["errors"].append(f"unresolved_{key}_graph_reference")
    if not matching_page:
        result["errors"].append("collection_page_url_does_not_match_exact_route")
    result["types"] = sorted(top_level_types)
    if not result["errors"]:
        result["status"] = "valid"
    elif any("unsupported_types" in error for error in result["errors"]):
        result["status"] = "unsupported"
    return result


def set_source_value(target: dict, key: str, value, *, route: str, field: str,
                     conflicts: list) -> bool:
    if value in (None, ""):
        return False
    if key not in target or target[key] in (None, ""):
        target[key] = value
        return True
    if target[key] != value:
        conflicts.append({
            "route": route, "field": field, "reason": "existing_canonical_value_differs",
            "existing": target[key], "source": value,
        })
    return False


def load_records(root: Path) -> dict:
    result = {}
    records_root = root / "database/records"
    for path in sorted(records_root.rglob("*.md")):
        record, body = content.parse_document(path)
        identity = record.get("id")
        if not isinstance(identity, str) or not identity:
            raise PromotionError(f"record has no stable id: {path}")
        if identity in result:
            raise PromotionError(f"duplicate record identity: {identity}")
        result[identity] = (record, path, body)
    return result


def build_plan(root: Path, expected_families: dict | None = None) -> tuple[dict[Path, bytes], dict]:
    manifest_path = root / MANIFEST
    metadata_path = root / ROUTE_METADATA
    report_path = root / REPORT
    manifest = read_json(manifest_path)
    metadata = read_json(metadata_path)
    source = manifest.get("source", {})
    if source.get("repository") != SOURCE_REPOSITORY or source.get("commit") != BUILD_COMMIT:
        raise PromotionError("taxonomy payload manifest does not match the pinned source repository/build commit")
    materialization = manifest.get("summary", {})
    expected_materialization = {
        "expected_payloads": 298,
        "source_paths_found": 298,
        "materialized_payloads": 298,
        "source_destination_blob_sha_matches": 298,
        "missing_payloads": 0,
        "digest_mismatches": 0,
    }
    if any(materialization.get(key) != value for key, value in expected_materialization.items()):
        raise PromotionError("pinned taxonomy payload materialization summary is incomplete or inconsistent")
    comparison = read_json(root / COMPARISON_REPORT)
    comparison_source = comparison.get("source", {})
    if comparison_source.get("source_commit") != SOURCE_COMMIT or comparison_source.get("build_commit") != BUILD_COMMIT:
        raise PromotionError("legacy SEO comparison does not match the pinned source/build commits")
    comparison_by_path = {}
    for item in comparison.get("routes", []):
        path = item.get("source_path")
        if not isinstance(path, str) or path in comparison_by_path:
            raise PromotionError(f"duplicate or missing comparison source path: {path!r}")
        comparison_by_path[path] = item
    metadata_source = metadata.get("source", {})
    if metadata_source.get("source_commit") not in (None, SOURCE_COMMIT):
        raise PromotionError("route metadata source commit differs from the pinned source commit")
    if metadata_source.get("build_commit") not in (None, BUILD_COMMIT):
        raise PromotionError("route metadata Build commit differs from the pinned Build commit")

    manifest_entries = manifest.get("files")
    routes = metadata.get("routes")
    if not isinstance(manifest_entries, list) or not isinstance(routes, list):
        raise PromotionError("payload manifest and route metadata must contain arrays")
    entries_by_source = {}
    for entry in manifest_entries:
        source_path = entry.get("source_path")
        if not isinstance(source_path, str) or source_path in entries_by_source:
            raise PromotionError(f"missing or duplicate payload source path: {source_path!r}")
        entries_by_source[source_path] = entry

    taxonomy_routes = [route for route in routes if route.get("family") in {"category_index", "hashtag_index"}]
    expected_families = expected_families or {"category_index": 13, "hashtag_index": 255}
    family_counts = {family: sum(route.get("family") == family for route in taxonomy_routes)
                     for family in expected_families}
    if len(taxonomy_routes) != sum(expected_families.values()) or family_counts != expected_families:
        raise PromotionError(f"unexpected taxonomy route inventory: {family_counts}")

    records = load_records(root)
    schemas, registry = content.load_schema_registry()
    changed_documents = {}
    route_results = []
    exceptions = []
    conflicts = []
    promoted_counts = {}
    structured_counts = {"valid": 0, "invalid": 0, "unsupported": 0, "missing": 0}
    seen_routes = set()
    seen_records = set()

    for route_info in sorted(taxonomy_routes, key=lambda item: item["route"]):
        route = route_info.get("route")
        family = route_info.get("family")
        source_path = route_info.get("source_path")
        record_id = route_info.get("source_record_id")
        if not all(isinstance(item, str) and item for item in (route, source_path, record_id)):
            raise PromotionError(f"taxonomy route is missing exact identity fields: {route_info}")
        if route in seen_routes:
            raise PromotionError(f"duplicate taxonomy route: {route}")
        seen_routes.add(route)
        if record_id in seen_records:
            raise PromotionError(f"multiple base routes map to the same canonical record: {record_id}")
        seen_records.add(record_id)

        entry = entries_by_source.get(source_path)
        if not entry:
            raise PromotionError(f"no pinned Build payload manifest entry for {source_path}")
        if entry.get("source_commit") not in (None, BUILD_COMMIT):
            raise PromotionError(f"payload source commit mismatch: {source_path}")
        destination_path = entry.get("destination_path")
        if not isinstance(destination_path, str) or not destination_path.startswith(
            "migration/snapshots/build/taxonomy-route-payloads/"
        ):
            raise PromotionError(f"payload destination is outside the immutable Build snapshot: {source_path}")
        payload_path = root / destination_path
        raw_payload = payload_path.read_bytes()
        blob_sha = git_blob_sha(raw_payload)
        if blob_sha != entry.get("source_git_blob_sha") or blob_sha != entry.get("destination_git_blob_sha"):
            raise PromotionError(f"pinned Build payload digest mismatch: {source_path}")
        comparison_item = comparison_by_path.get(source_path)
        if (
            comparison_item is None
            or comparison_item.get("route") != route
            or comparison_item.get("source_blob_sha") != blob_sha
            or comparison_item.get("source_content_sha256") != sha256(raw_payload)
        ):
            raise PromotionError(f"pinned payload does not match the 421-route comparison evidence: {source_path}")
        try:
            payload = json.loads(raw_payload)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise PromotionError(f"invalid pinned Build payload {source_path}: {exc}") from exc
        if not isinstance(payload, dict) or payload.get("path") != route:
            raise PromotionError(f"payload route does not exactly match route inventory: {source_path}")

        expected_entity = "cat" if family == "category_index" else "tag"
        data = payload.get("result", {}).get("data", {})
        entity = data.get(expected_entity) if isinstance(data, dict) else None
        entity_uri = entity.get("uri") if isinstance(entity, dict) else None
        if not isinstance(entity_uri, str) or unquote(entity_uri) != unquote(route):
            raise PromotionError(f"payload taxonomy entity does not match exact route: {route}")
        expected_type = "category" if family == "category_index" else "tag"
        if record_id not in records:
            raise PromotionError(f"canonical taxonomy record is missing: {record_id}")
        record, record_path, body = records[record_id]
        if record.get("type") != expected_type:
            raise PromotionError(f"canonical record type mismatch for {record_id}")
        locator = record.get("uri_locator")
        if not isinstance(locator, str) or unquote(locator) != unquote(route):
            raise PromotionError(f"canonical URI locator does not exactly resolve to source route: {route}")
        provenance = record.get("provenance") or {}
        if (
            provenance.get("source_repository") != SOURCE_REPOSITORY
            or provenance.get("source_commit") != SOURCE_COMMIT
            or provenance.get("source_build_commit") != BUILD_COMMIT
            or provenance.get("source_path") != source_path
        ):
            raise PromotionError(f"canonical record provenance does not match exact source payload: {record_id}")

        legacy_seo = entity.get("seo")
        if not isinstance(legacy_seo, dict):
            exceptions.append({"route": route, "field": "seo", "reason": "legacy_seo_object_missing"})
            structured_counts["missing"] += 1
            route_results.append({
                "route": route, "family": family, "record_id": record_id,
                "source_path": source_path, "source_git_blob_sha": blob_sha,
                "source_payload_sha256": sha256(raw_payload), "promoted_fields": [],
                "structured_data_status": "missing",
            })
            continue

        updated = copy.deepcopy(record)
        seo = updated.setdefault("seo", {})
        if not isinstance(seo, dict):
            raise PromotionError(f"canonical seo field is not an object: {record_id}")
        route_conflicts_before = len(conflicts)
        promoted = []

        simple_fields = {
            "title": normalized_string(legacy_seo.get("title"), field="title", route=route, exceptions=exceptions),
            "meta_description": normalized_string(legacy_seo.get("md"), field="meta_description", route=route, exceptions=exceptions),
        }
        for field, value in simple_fields.items():
            set_source_value(seo, field, value, route=route, field=f"seo.{field}", conflicts=conflicts)
            if value is not None and seo.get(field) == value:
                promoted.append(f"seo.{field}")

        canonical = normalized_string(legacy_seo.get("ca"), field="canonical_url", route=route, exceptions=exceptions)
        if canonical and not valid_absolute_http_url(canonical):
            exceptions.append({"route": route, "field": "seo.canonical_url", "reason": "invalid_absolute_http_url"})
            canonical = None
        set_source_value(seo, "canonical_url", canonical, route=route,
                         field="seo.canonical_url", conflicts=conflicts)
        if canonical is not None and seo.get("canonical_url") == canonical:
            promoted.append("seo.canonical_url")

        for channel, source_keys in (
            ("open_graph", {"title": "ot", "description": "od", "image_url_candidate": "oi"}),
            ("twitter", {"title": "tt", "description": "td", "image_url_candidate": "ti"}),
        ):
            channel_values = {}
            for target_key, source_key in source_keys.items():
                value = normalized_string(legacy_seo.get(source_key), field=f"{channel}.{target_key}",
                                          route=route, exceptions=exceptions)
                if target_key == "image_url_candidate" and value and not valid_uri_reference(value):
                    exceptions.append({"route": route, "field": f"seo.{channel}.{target_key}",
                                       "reason": "invalid_uri_reference"})
                    value = None
                if value is not None:
                    channel_values[target_key] = value
            if channel_values:
                current_channel = seo.setdefault(channel, {})
                if not isinstance(current_channel, dict):
                    conflicts.append({"route": route, "field": f"seo.{channel}",
                                      "reason": "existing_canonical_channel_is_not_object"})
                    continue
                for key, value in channel_values.items():
                    set_source_value(current_channel, key, value, route=route,
                                     field=f"seo.{channel}.{key}", conflicts=conflicts)
                    if current_channel.get(key) == value:
                        promoted.append(f"seo.{channel}.{key}")

        raw_structured = (legacy_seo.get("sc") or {}).get("raw") if isinstance(legacy_seo.get("sc"), dict) else None
        if raw_structured in (None, ""):
            structured_counts["missing"] += 1
            structured_status = "missing"
        elif not isinstance(raw_structured, str):
            structured_counts["invalid"] += 1
            structured_status = "invalid"
            exceptions.append({"route": route, "field": "seo.schema_raw", "reason": "source_jsonld_not_string"})
        else:
            validation = validate_jsonld(raw_structured, route)
            structured_status = validation["status"]
            structured_counts[structured_status] += 1
            if structured_status == "valid":
                set_source_value(seo, "schema_raw", raw_structured, route=route,
                                 field="seo.schema_raw", conflicts=conflicts)
                if seo.get("schema_raw") == raw_structured:
                    promoted.append("seo.schema_raw")
            else:
                exceptions.append({
                    "route": route, "field": "seo.schema_raw",
                    "reason": "legacy_jsonld_" + structured_status,
                    "details": validation["errors"],
                    "types": validation["types"],
                })

        digest_value = "git-blob-sha1:" + blob_sha
        provenance_target = updated.setdefault("provenance", {})
        set_source_value(provenance_target, "source_snapshot_digest",
                         digest_value, route=route, field="provenance.source_snapshot_digest",
                         conflicts=conflicts)
        if provenance_target.get("source_snapshot_digest") == digest_value:
            promoted.append("provenance.source_snapshot_digest")

        validation_errors = content.validate_record(updated, record_path, schemas, registry)
        if validation_errors:
            raise PromotionError("canonical schema validation failed for " + record_id + ":\n" +
                                 "\n".join(validation_errors))
        if updated != record:
            changed_documents[record_path] = content.serialize_document(updated, body).encode("utf-8")

        promoted_counts_for_route = sorted(set(promoted))
        for field in promoted_counts_for_route:
            promoted_counts[field] = promoted_counts.get(field, 0) + 1
        route_results.append({
            "route": route,
            "family": family,
            "record_id": record_id,
            "record_path": record_path.relative_to(root).as_posix(),
            "source_path": source_path,
            "source_git_blob_sha": blob_sha,
            "source_payload_sha256": sha256(raw_payload),
            "promoted_fields": promoted_counts_for_route,
            "preserved_conflict_count": len(conflicts) - route_conflicts_before,
            "structured_data_status": structured_status,
            "structured_data_types": validation.get("types", []) if raw_structured else [],
        })

    if len(seen_routes) != sum(expected_families.values()):
        raise PromotionError(f"only {len(seen_routes)} of {sum(expected_families.values())} exact taxonomy routes were reconciled")
    report = {
        "schema_version": 1,
        "operation": "source_backed_taxonomy_seo_promotion",
        "source": {
            "repository": SOURCE_REPOSITORY,
            "source_commit": SOURCE_COMMIT,
            "build_commit": BUILD_COMMIT,
            "payload_manifest": MANIFEST.as_posix(),
            "payload_manifest_sha256": sha256((root / MANIFEST).read_bytes()),
            "comparison_report": COMPARISON_REPORT.as_posix(),
            "comparison_report_sha256": sha256((root / COMPARISON_REPORT).read_bytes()),
            "route_metadata": ROUTE_METADATA.as_posix(),
        },
        "summary": {
            "route_count": len(route_results),
            "category_route_count": family_counts["category_index"],
            "hashtag_route_count": family_counts["hashtag_index"],
            "records_reconciled": sum(1 for item in route_results if item.get("promoted_fields")),
            "promoted_field_counts": dict(sorted(promoted_counts.items())),
            "structured_data": structured_counts,
            "preserved_conflict_count": len(conflicts),
            "exception_count": len(exceptions),
            "noindex_route_count": sum(
                1 for item in taxonomy_routes if str(item.get("robots", "")).startswith("noindex")
            ),
            "sitemap_eligible_route_count": sum(1 for item in taxonomy_routes if item.get("sitemap_eligible")),
        },
        "policy": {
            "existing_nonempty_values_are_never_overwritten": True,
            "pagination_payloads_are_never_promoted": True,
            "route_and_record_identity_require_exact_uri": True,
            "robots_and_sitemap_dispositions_are_not_changed": True,
            "image_urls_are_candidates_not_media_asset_mappings": True,
            "invalid_or_unsupported_jsonld_is_retained_as_an_exception": True,
        },
        "conflicts": conflicts,
        "exceptions": exceptions,
        "routes": route_results,
    }
    outputs = dict(changed_documents)
    outputs[report_path] = (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return outputs, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs, report = build_plan(args.root)
    errors = []
    for path, expected in sorted(outputs.items(), key=lambda item: item[0].as_posix()):
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.is_file() or path.read_bytes() != expected:
                path.write_bytes(expected)
        elif not path.is_file() or path.read_bytes() != expected:
            errors.append(f"taxonomy SEO output is stale: {path.relative_to(args.root)}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(json.dumps(report["summary"], ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
