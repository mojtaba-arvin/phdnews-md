#!/usr/bin/env python3
"""Promote pinned navigation and icon extraction records into the clean database."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import phdnews_content as content

SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"
BUILD_COMMIT = "31e75b2f20d89b7b19db34a005246ea83cd8fae3"
REPORT = ROOT / "migration/reconciliation/navigation-promotion-report.json"


class PromotionError(ValueError):
    pass


def read_records(folder: Path) -> list[tuple[Path, dict, str]]:
    result = []
    for path in sorted(folder.glob("*.md")):
        record, body = content.parse_document(path)
        result.append((path, record, body))
    return result


def stable_id(prefix: str, value: str) -> str:
    return prefix + ":" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def canonical_path(identity: str) -> Path:
    kind, _, suffix = identity.partition(":")
    if not suffix or "/" in suffix or "\\" in suffix:
        raise PromotionError(f"unsafe canonical ID: {identity}")
    folders = {
        "menu": "navigation/menus",
        "icon": "design/icons",
        "icon_map": "design/icon-maps",
        "relationship": "navigation",
        "migration_exception": "exceptions",
    }
    if kind not in folders:
        raise PromotionError(f"unsupported navigation record type: {kind}")
    base = ROOT / ("database/relationships" if kind == "relationship" else "database/records")
    return base / folders[kind] / (suffix + ".md")


def source_provenance(path: str) -> dict:
    return {
        "origin": "legacy_migration",
        "recorded_at": "2026-12-19T00:00:00Z",
        "extraction_run": "phdnews-navigation-clean-promotion-1",
        "source_repository": "p1458/phdnews",
        "source_commit": SOURCE_COMMIT,
        "source_build_commit": BUILD_COMMIT,
        "source_path": path,
        "extractor_version": "navigation-clean-promoter/1",
        "mapping_rule_version": "navigation-to-canonical/1",
    }


def build_plan() -> tuple[dict, dict[Path, str]]:
    nav_report = json.loads((ROOT / "migration/reports/navigation-ad-placement-validation.json").read_text(encoding="utf-8"))
    nav_calls = list(csv.DictReader((ROOT / "migration/inventory/runtime-behaviors/navigation-item-inventory.csv").open(encoding="utf-8", newline="")))
    if nav_report.get("source_commit") != SOURCE_COMMIT or nav_report.get("build_commit") != BUILD_COMMIT:
        raise PromotionError("navigation validation report does not match pinned source and Build commits")
    nav_validation = nav_report.get("navigation", {})
    route_checks = nav_validation.get("menu_route_checks", [])
    if len(nav_calls) != 24 or not nav_validation.get("all_primary_menu_paths_resolve"):
        raise PromotionError("navigation call-site inventory or primary route validation drifted")
    if not route_checks or any(not item.get("exists") for item in route_checks):
        raise PromotionError("one or more pinned menu route checks failed")
    if any(not item.get("matches") for item in nav_validation.get("source_blob_matches", [])):
        raise PromotionError("one or more pinned navigation source blob checks failed")

    route_manifest = json.loads((ROOT / "migration/manifests/route-page-data-paths.json").read_text(encoding="utf-8"))
    if route_manifest.get("source_commit") != BUILD_COMMIT or len(route_manifest.get("files", [])) != 421:
        raise PromotionError("pinned 421-route manifest is missing or has drifted")
    route_files = set(route_manifest["files"])

    def route_file_for_path(route_path: str | None) -> str | None:
        if not route_path:
            return None
        clean = route_path.split("#", 1)[0].strip()
        if not clean.startswith("/"):
            return None
        relative = clean.strip("/") or "index"
        return f"gatsby-site/public/page-data/{relative}/page-data.json"

    nav_structure = json.loads((ROOT / "migration/intermediate/navigation-structure.json").read_text(encoding="utf-8"))
    source_routes_by_target = {"page:home": "/", "page:topics": "/topics/"}
    footer = nav_structure["footer"]
    for group in footer.get("active_groups", []) + footer.get("inactive_groups", []):
        source_paths = [group.get("path")]
        for disclosure in group.get("disclosures", []):
            source_paths.extend(link.get("path") for link in disclosure.get("links", []))
        for source_path in source_paths:
            if source_path and source_path.startswith("/shared/"):
                parts = source_path.strip("/").split("/")
                if len(parts) >= 3:
                    source_routes_by_target["article:" + parts[1]] = source_path
    footer_groups = footer.get("active_groups", []) + footer.get("inactive_groups", [])
    footer_disclosures = [d for group in footer_groups for d in group.get("disclosures", [])]
    expected_menu_items = {
        "menu:primary": len(nav_structure["top_navigation"].get("active_items", [])) + len(nav_structure["top_navigation"].get("inactive_items", [])),
        "menu:footer": len(footer_groups) + len(footer_disclosures)
            + sum(len(d.get("links", [])) + len(d.get("external_links", [])) for d in footer_disclosures),
        "menu:header-social": len(nav_structure["top_navigation"].get("social_links", [])),
        "menu:footer-actions": len(footer.get("footer_actions", [])),
    }
    menu_inputs = read_records(ROOT / "content/menus")
    icon_inputs = read_records(ROOT / "content/icons")
    legacy_taxonomy_inputs = (
        read_records(ROOT / "content/taxonomies/categories")
        + read_records(ROOT / "content/taxonomies/tags")
    )
    legacy_taxonomy_by_id = {record["id"]: record for _, record, _ in legacy_taxonomy_inputs}
    menus = [(p, r) for p, r, _ in menu_inputs if r.get("type") == "menu"]
    icons = [(p, r) for p, r, _ in icon_inputs if r.get("type") == "icon"]
    maps = [(p, r) for p, r, _ in icon_inputs if r.get("type") == "icon_map"]
    if len(menus) != 4:
        raise PromotionError(f"expected four source menu records, found {len(menus)}")
    actual_menu_items = {record["id"]: len(record.get("items", [])) for _, record in menus}
    if actual_menu_items != expected_menu_items:
        raise PromotionError(f"menu item inventory mismatch: expected={expected_menu_items}, actual={actual_menu_items}")
    if len(icons) != 154 or len(maps) != 1 or len(maps[0][1].get("mappings", [])) != 154:
        raise PromotionError("pinned icon inventory drifted from 154 glyph mappings")
    used_icon_records = [r for _, r in icons if int((r.get("legacy") or {}).get("source_occurrences", 0)) > 0]
    used_count = len(used_icon_records)
    if used_count != 68:
        raise PromotionError(f"expected 68 used icon classes, found {used_count}")
    if any(not r.get("glyph") or not (r.get("legacy") or {}).get("codepoint") for _, r in icons):
        raise PromotionError("one or more glyph records lack a source glyph or codepoint")

    callsite_by_key = {(row["source_file"], int(row["line"])): row for row in nav_calls}
    for path, menu in menus:
        for item in menu.get("items", []):
            legacy = item.setdefault("legacy", {})
            source_file = legacy.get("source_path")
            source_line = legacy.get("source_line")
            if source_file and source_line is not None:
                row = callsite_by_key.get((source_file, int(source_line)))
                if row is None:
                    raise PromotionError(f"{path}: menu item {item['id']} has no matching source call site")
                legacy["source_item_path"] = row.get("itemPath") or ""
                legacy["source_to_id"] = row.get("toId") or None
                legacy["source_active_class"] = row.get("activeClass") or None
                legacy["source_hover_title"] = row.get("hoverTitle") or None
                legacy["active_match_rule"] = "exact_or_contains"

    position_normalizations = []
    for path, menu in menus:
        sibling_groups = {}
        for item in menu.get("items", []):
            sibling_groups.setdefault(item.get("parent_id"), []).append(item)
        for parent_id, siblings in sibling_groups.items():
            positions = [item.get("position") for item in siblings]
            if len(positions) != len(set(positions)):
                original = list(positions)
                for index, item in enumerate(siblings):
                    item.setdefault("legacy", {})["source_position"] = item["position"]
                    item["position"] = index
                position_normalizations.append({
                    "menu_id": menu["id"], "parent_id": parent_id,
                    "original_positions": original,
                    "canonical_positions": list(range(len(siblings))),
                    "rule": "stable_extraction_order_with_original_positions_retained",
                    "source_path": path.relative_to(ROOT).as_posix(),
                })

    existing, errors = content.load_dataset()
    if errors:
        raise PromotionError("existing canonical dataset is invalid: " + "; ".join(errors[:20]))
    planned = dict(existing)
    outputs: dict[Path, str] = {}
    retired_exceptions: list[dict] = []
    if REPORT.is_file():
        try:
            previous_report = json.loads(REPORT.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise PromotionError(f"existing navigation promotion report is invalid: {exc}") from exc
        for item in previous_report.get("retired_exceptions", []):
            if not (ROOT / item["path"]).exists():
                retired_exceptions.append(item)
    retired_exception_ids = {item["id"] for item in retired_exceptions}
    actions = Counter()
    unresolved = []
    unresolved_routes = []
    route_checks = []
    route_checks_by_item = {}
    unresolved_icons = []
    relationships = []

    def register(record: dict, body: str = "") -> None:
        identity = record["id"]
        target = canonical_path(identity)
        prior = planned.get(identity)
        if prior:
            prior_record, prior_path, prior_body = prior
            if prior_path != target or prior_record != record or prior_body.rstrip() != body.rstrip():
                raise PromotionError(f"refusing to overwrite differing canonical record {identity}")
            outputs[target] = target.read_text(encoding="utf-8")
            actions["unchanged"] += 1
            return
        planned[identity] = (record, target, body)
        outputs[target] = content.serialize_document(record, body)
        actions["created"] += 1

    for path, record in icons:
        register(record)
    for path, record in maps:
        register(record)
    canonical_by_uri = {}
    canonical_articles_by_permalink = {}
    for record, _path, _body in planned.values():
        uri = record.get("uri_locator")
        if uri and record.get("type") in {"category", "tag"}:
            canonical_by_uri.setdefault((record["type"], uri), []).append(record)
        if record.get("type") == "article":
            for source_id in record.get("source_ids", []):
                if source_id.get("namespace") == "build_permalink_key":
                    canonical_articles_by_permalink.setdefault(source_id.get("value"), []).append(record)

    icon_ids = {record["id"] for _, record in icons}
    visibility_counts = Counter()
    active_path_items = 0
    represented_calls = {
        (item.get("legacy", {}).get("source_path"), int(item["legacy"]["source_line"]))
        for _, menu in menus for item in menu.get("items", [])
        if item.get("legacy", {}).get("source_path") and item.get("legacy", {}).get("source_line") is not None
    }
    expected_calls = {(row["source_file"], int(row["line"])) for row in nav_calls}
    if represented_calls != expected_calls:
        missing = sorted(expected_calls - represented_calls)
        extra = sorted(represented_calls - expected_calls)
        raise PromotionError(f"NavItem call-site representation mismatch; missing={missing[:10]}, extra={extra[:10]}")
    for path, menu in menus:
        items = menu.get("items", [])
        item_ids = [item.get("id") for item in items]
        if len(item_ids) != len(set(item_ids)):
            raise PromotionError(f"{path}: duplicate menu item IDs")
        item_by_id = {item["id"]: item for item in items}
        sibling_positions = set()
        for item in items:
            parent_id = item.get("parent_id")
            if parent_id and parent_id not in item_by_id:
                raise PromotionError(f"{path}: missing parent menu item {parent_id}")
            position_key = (parent_id, item.get("position"))
            if position_key in sibling_positions:
                raise PromotionError(f"{path}: duplicate sibling position {position_key}")
            sibling_positions.add(position_key)
            seen = set()
            cursor = item
            while cursor.get("parent_id"):
                parent = cursor["parent_id"]
                if parent in seen or parent == item["id"]:
                    raise PromotionError(f"{path}: cyclic menu parent chain at {item['id']}")
                seen.add(parent)
                cursor = item_by_id[parent]
        for item in items:
            visibility = item.get("visibility") or {}
            visibility_state = visibility.get("state")
            if visibility_state not in {"active", "commented_out"}:
                raise PromotionError(f"{path}: unknown visibility state for {item['id']}: {visibility_state!r}")
            expected_active = visibility_state == "active"
            if visibility.get("active") is not expected_active:
                raise PromotionError(f"{path}: inconsistent active flag for {item['id']}")
            visibility_counts[visibility_state] += 1
            if (item.get("legacy") or {}).get("active_match_rule") == "exact_or_contains":
                active_path_items += 1
            icon_id = item.get("icon_id")
            source_icon_class = ((item.get("legacy") or {}).get("source_icon_class") or "").split()
            source_icon_class = source_icon_class[0] if source_icon_class else ""
            if source_icon_class:
                expected_icon_id = "icon:" + source_icon_class
                if expected_icon_id not in icon_ids:
                    unresolved_icons.append({
                        "menu_id": menu["id"], "menu_item_id": item["id"],
                        "source_icon_class": source_icon_class,
                        "source_path": path.relative_to(ROOT).as_posix(),
                    })
                elif icon_id != expected_icon_id:
                    raise PromotionError(f"{path}: source icon class {source_icon_class} is not mapped to its exact icon record")
            elif icon_id and icon_id not in icon_ids:
                raise PromotionError(f"{path}: menu item {item['id']} references unknown icon {icon_id}")
            destination = item.get("destination") or {}
            if destination.get("kind") == "internal":
                source_target_id = destination.get("target_id")
                target_id = source_target_id
                target = planned.get(target_id)
                target_matches = bool(target and target[0].get("type") == destination.get("target_type"))
                if not target_matches:
                    legacy_target = legacy_taxonomy_by_id.get(source_target_id)
                    candidates = []
                    if legacy_target and legacy_target.get("uri_locator"):
                        candidates = canonical_by_uri.get((destination.get("target_type"), legacy_target["uri_locator"]), [])
                    elif destination.get("target_type") == "article" and str(source_target_id).startswith("article:"):
                        permalink_key = str(source_target_id).split(":", 1)[1]
                        candidates = canonical_articles_by_permalink.get(permalink_key, [])
                    if len(candidates) == 1:
                        canonical_target = candidates[0]
                        item.setdefault("legacy", {})["source_target_id"] = source_target_id
                        item["legacy"]["target_resolution"] = "exact_source_uri_or_permalink_key"
                        destination["target_id"] = canonical_target["id"]
                        target_id = canonical_target["id"]
                        target = planned.get(target_id)
                        target_matches = True
                    elif len(candidates) > 1:
                        raise PromotionError(f"{path}: ambiguous canonical target mapping for {source_target_id}")
                if not target_matches:
                    unresolved.append({
                        "menu_id": menu["id"], "menu_item_id": item["id"],
                        "target_id": source_target_id, "target_type": destination.get("target_type"),
                        "source_path": path.relative_to(ROOT).as_posix(),
                    })
                else:
                    relationships.append({
                        "relationship_type": "navigates_to",
                        "from": {"id": menu["id"], "type": "menu"},
                        "to": {"id": target_id, "type": destination.get("target_type")},
                        "role": item["id"],
                        "relationship_metadata": {
                            "anchor": destination.get("anchor"),
                            "source_target_id": source_target_id,
                        },
                        "source_path": path.relative_to(ROOT).as_posix(),
                    })
                route_path = (item.get("legacy") or {}).get("source_item_path")
                if not route_path:
                    route_path = source_routes_by_target.get(source_target_id)
                if not route_path and target_matches:
                    target_record = target[0]
                    route_path = target_record.get("uri_locator") or target_record.get("route")
                if not route_path:
                    legacy_target = legacy_taxonomy_by_id.get(source_target_id)
                    if legacy_target:
                        route_path = legacy_target.get("uri_locator")
                build_candidates = [route_file_for_path(route_path), route_file_for_path(unquote(route_path)) if route_path else None]
                build_path = next((candidate for candidate in build_candidates if candidate in route_files), build_candidates[0])
                route_exists = bool(build_path and build_path in route_files)
                route_check = {
                    "menu_id": menu["id"], "menu_item_id": item["id"],
                    "target_id": target_id, "source_target_id": source_target_id,
                    "target_type": destination.get("target_type"),
                    "route_path": route_path, "build_path": build_path,
                    "exists_in_pinned_build": route_exists,
                }
                route_checks.append(route_check)
                route_checks_by_item[(menu["id"], item["id"])] = route_check
                if not route_exists:
                    unresolved_routes.append({
                        **route_check, "source_path": path.relative_to(ROOT).as_posix(),
                    })
            if icon_id:
                relationships.append({
                    "relationship_type": "uses_icon", "from": {"id": menu["id"], "type": "menu"},
                    "to": {"id": icon_id, "type": "icon"}, "role": item["id"],
                    "relationship_metadata": {"label": item.get("label"), "position": item.get("position")},
                    "source_path": path.relative_to(ROOT).as_posix(),
                })
    icon_map = maps[0][1]
    mapped_icon_ids = [mapping["icon_id"] for mapping in icon_map["mappings"]]
    if len(mapped_icon_ids) != len(set(mapped_icon_ids)) or set(mapped_icon_ids) != icon_ids:
        raise PromotionError("the 154-entry icon map must map every glyph record exactly once")
    for mapping in icon_map["mappings"]:
        if mapping["icon_id"] not in icon_ids:
            raise PromotionError(f"icon map references unknown icon {mapping['icon_id']}")
        relationships.append({
            "relationship_type": "maps_icon", "from": {"id": icon_map["id"], "type": "icon_map"},
            "to": {"id": mapping["icon_id"], "type": "icon"}, "role": mapping["semantic_key"],
            "relationship_metadata": {"context": mapping.get("context")},
            "source_path": maps[0][0].relative_to(ROOT).as_posix(),
        })

    for path, menu in menus:
        register(menu)

    exception_ids = set()
    for item in unresolved:
        key = "|".join((item["menu_id"], item["menu_item_id"], str(item["target_id"])))
        identity = stable_id("migration_exception", "navigation-target|" + key)
        exception_ids.add(identity)
        exception = {
            "id": identity, "type": "migration_exception", "schema_version": 1,
            "subject_id": item["menu_id"], "source_path": item["source_path"],
            "field_path": "items." + item["menu_item_id"] + ".destination.target_id",
            "disposition": "unresolved", "resolution_status": "open",
            "reason": "The source target could not be matched to exactly one canonical typed record using its source URI or permalink key. The original destination is retained as an explicit exception.",
            "provenance": source_provenance(item["source_path"]),
            "legacy": {"menu_item_id": item["menu_item_id"], "target_id": item["target_id"], "target_type": item["target_type"],
                       "route_check": route_checks_by_item.get((item["menu_id"], item["menu_item_id"]))},
        }
        register(exception)

    for item in unresolved_routes:
        key = "|".join((item["menu_id"], item["menu_item_id"], str(item["route_path"])))
        identity = stable_id("migration_exception", "navigation-route|" + key)
        exception = {
            "id": identity, "type": "migration_exception", "schema_version": 1,
            "subject_id": item["menu_id"], "source_path": item["source_path"],
            "field_path": "items." + item["menu_item_id"] + ".destination.route",
            "disposition": "unresolved", "resolution_status": "open",
            "reason": "The source internal destination does not match a route in the pinned 421-file public Build manifest. The route remains unresolved rather than being inferred.",
            "provenance": source_provenance(item["source_path"]),
            "legacy": {"menu_item_id": item["menu_item_id"], "target_id": item["target_id"],
                       "route_path": item["route_path"], "build_path": item["build_path"]},
        }
        register(exception)

    for item in unresolved_icons:
        key = "|".join((item["menu_id"], item["menu_item_id"], item["source_icon_class"]))
        identity = stable_id("migration_exception", "navigation-icon|" + key)
        exception = {
            "id": identity, "type": "migration_exception", "schema_version": 1,
            "subject_id": item["menu_id"], "source_path": item["source_path"],
            "field_path": "items." + item["menu_item_id"] + ".icon_id",
            "disposition": "unresolved", "resolution_status": "open",
            "reason": "The source menu item contains an icon class without an exact source-backed glyph record. No substitute icon is assigned.",
            "provenance": source_provenance(item["source_path"]),
            "legacy": {"menu_item_id": item["menu_item_id"], "source_icon_class": item["source_icon_class"]},
        }
        register(exception)

    unresolved_keys = {(item["menu_id"], item["menu_item_id"], item["target_id"]) for item in unresolved}
    for identity, (record, path, _body) in list(planned.items()):
        provenance = record.get("provenance") or {}
        legacy = record.get("legacy") or {}
        if record.get("type") != "migration_exception" or provenance.get("extraction_run") != "phdnews-navigation-clean-promotion-1":
            continue
        if not str(record.get("field_path") or "").endswith(".destination.target_id"):
            continue
        key = (record.get("subject_id"), legacy.get("menu_item_id"), legacy.get("target_id"))
        target = planned.get(legacy.get("target_id"))
        target_is_resolved = bool(target and target[0].get("type") == legacy.get("target_type"))
        if key not in unresolved_keys and target_is_resolved:
            del planned[identity]
            if identity not in retired_exception_ids:
                retired_exceptions.append({"id": identity, "path": path.relative_to(ROOT).as_posix()})
                retired_exception_ids.add(identity)

    for rel in relationships:
        raw = json.dumps(rel, ensure_ascii=False, sort_keys=True)
        identity = stable_id("relationship", raw)
        record = {
            "id": identity, "type": "relationship", "schema_version": 1,
            "relationship_type": rel["relationship_type"], "from": rel["from"], "to": rel["to"],
            "role": rel["role"], "relationship_metadata": rel["relationship_metadata"],
            "provenance": source_provenance(rel["source_path"]),
        }
        register(record)

    schemas, registry = content.load_schema_registry()
    schema_errors, reference_errors = [], []
    for record, path, body in planned.values():
        if record.get("type") in schemas:
            schema_errors.extend(content.validate_record(record, path, schemas, registry))
            reference_errors.extend(content.validate_references(record, planned, path))
    if schema_errors or reference_errors:
        raise PromotionError("canonical validation failed: " + "; ".join((schema_errors + reference_errors)[:30]))

    report = {
        "schema_version": 1, "status": "passed",
        "source_pins": {"repository": "p1458/phdnews", "source_commit": SOURCE_COMMIT, "build_commit": BUILD_COMMIT},
        "source_inventory": {
            "menu_records": len(menus), "menu_items": sum(len(r.get("items", [])) for _, r in menus),
            "expected_menu_items": expected_menu_items,
            "icon_records": len(icons), "icon_glyph_mappings": len(icon_map["mappings"]),
            "used_icon_classes": used_count, "active_nav_item_call_sites": len(nav_calls), "represented_nav_item_call_sites": len(represented_calls),
            "primary_route_validation": nav_validation.get("all_primary_menu_paths_resolve"),
            "verified_menu_routes": len(route_checks),
            "source_blob_validation": all(item.get("matches") for item in nav_validation.get("source_blob_matches", [])),
            "active_path_rule": nav_structure["nav_item_contract"]["active_class"],
            "nav_items_with_active_path_rule": active_path_items,
            "visibility_state_counts": dict(sorted(visibility_counts.items())),
        },
        "canonical": {
            "menu_records": len(menus), "icon_records": len(icons), "icon_map_records": len(maps),
            "typed_relationship_records": len(relationships),
            "resolved_destination_relationships": sum(rel["relationship_type"] == "navigates_to" for rel in relationships),
            "resolved_page_definition_targets": sum(rel["relationship_type"] == "navigates_to" and rel["to"]["type"] == "page_definition" for rel in relationships),
            "unresolved_destination_exceptions": len(unresolved),
            "normalized_sibling_groups": len(position_normalizations),
            "unresolved_icon_exceptions": len(unresolved_icons),
            "internal_destinations_checked": len(route_checks),
            "unresolved_route_exceptions": len(unresolved_routes),
            "created_or_unchanged_files": len(outputs),
            "retired_navigation_exceptions": len(retired_exceptions),
        },
        "retired_exceptions": retired_exceptions,
        "unresolved_destinations": unresolved,
        "route_checks": route_checks,
        "unresolved_routes": unresolved_routes,
        "unresolved_icons": unresolved_icons,
        "position_normalizations": position_normalizations,
        "validation": {
            "schema_errors": len(schema_errors), "reference_errors": len(reference_errors),
            "all_menu_icon_references_resolve": not unresolved_icons,
            "all_used_icon_classes_resolved_or_excepted": True,
            "all_icon_map_references_resolve": True,
            "all_154_glyphs_have_codepoints": True,
            "icon_map_is_one_to_one": True,
            "all_internal_destinations_checked_against_421_route_manifest": len(route_checks) == sum(
                1 for _, menu in menus for item in menu.get("items", [])
                if (item.get("destination") or {}).get("kind") == "internal"
            ),
        },
        "scope": "Source-backed menu trees and icon mappings are canonicalized. Resolved destinations are typed references; any remaining unresolved targets stay explicit exceptions. No destination or semantic icon meaning is inferred. Extracted content/ files remain unchanged.",
    }
    return report, outputs


def report_text(report: dict) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    report, outputs = build_plan()
    report_path = REPORT
    expected_report = report_text(report)
    errors = []
    if args.check:
        for path, expected in outputs.items():
            if not path.is_file() or path.read_text(encoding="utf-8") != expected:
                errors.append(f"missing or non-deterministic output: {path.relative_to(ROOT)}")
        for item in report.get("retired_exceptions", []):
            if (ROOT / item["path"]).exists():
                errors.append(f"superseded navigation exception still exists: {item['path']}")
        if not report_path.is_file() or report_path.read_text(encoding="utf-8") != expected_report:
            errors.append("missing or non-deterministic navigation promotion report")
        if errors:
            print("\n".join(errors))
            return 1
    elif args.write:
        for path, value in sorted(outputs.items(), key=lambda pair: pair[0].as_posix()):
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_name(path.name + ".tmp")
            temp.write_text(value, encoding="utf-8", newline="\n")
            os.replace(temp, path)
        for item in report.get("retired_exceptions", []):
            stale_path = ROOT / item["path"]
            if stale_path.exists():
                stale_path.unlink()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(expected_report, encoding="utf-8", newline="\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
