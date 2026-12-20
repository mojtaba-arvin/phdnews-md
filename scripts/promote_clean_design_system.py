#!/usr/bin/env python3
"""Promote source-backed design tokens, themes, and responsive contracts."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import phdnews_content as content
SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"
BUILD_COMMIT = "31e75b2f20d89b7b19db34a005246ea83cd8fae3"
RECORDED_AT = "2026-12-19T00:00:00Z"
REPORT_PATH = ROOT / "migration/reconciliation/design-system-promotion-report.json"
STYLE_MODULE_PATH = "gatsby-site/src/components/style-modules/all.module.scss"

SIZING_REMAP = {
    "design_token:breakpoint.max-width-1300px": {
        "id": "design_token:sass.page-container-max-width",
    },
    "design_token:breakpoint.max-width-600px": {
        "id": "design_token:sass.timeline-container-max-width",
    },
}


class PromotionError(ValueError):
    pass


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PromotionError(f"cannot read source JSON {path}: {exc}") from exc


def read_records(folder: Path):
    if not folder.exists():
        return []
    output = []
    for path in sorted(folder.glob("*.md")):
        record, body = content.parse_document(path)
        output.append((path, record, body))
    return output


def stable_id(kind: str, identity: str) -> str:
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
    return f"{kind}:{digest}"


def source_provenance(source_path: str):
    return {
        "origin": "legacy_migration",
        "recorded_at": RECORDED_AT,
        "extraction_run": "phdnews-design-system-promotion-build-31e75b2f",
        "source_repository": "p1458/phdnews",
        "source_commit": SOURCE_COMMIT,
        "source_build_commit": BUILD_COMMIT,
        "source_path": source_path,
        "extractor_version": "clean-design-system-promoter/1",
        "mapping_rule_version": "design-system-to-canonical/1",
    }


def safe_design_token_provenance_upgrade(previous: dict, current: dict) -> bool:
    """Allow only the pinned canonical-to-design-system provenance refinement."""
    if previous.get("type") != "design_token" or current.get("type") != "design_token":
        return False
    previous_fields = {key: value for key, value in previous.items() if key != "provenance"}
    current_fields = {key: value for key, value in current.items() if key != "provenance"}
    if previous_fields != current_fields:
        return False
    old = previous.get("provenance")
    new = current.get("provenance")
    if not isinstance(old, dict) or not isinstance(new, dict):
        return False
    stable_source_fields = ("source_repository", "source_commit", "source_build_commit", "source_path")
    return (
        old.get("origin") == new.get("origin") == "legacy_migration"
        and all(old.get(key) == new.get(key) for key in stable_source_fields)
        and old.get("extractor_version") == "canonical-markdown-promoter/1"
        and old.get("mapping_rule_version") == "build-to-canonical/1"
        and new.get("recorded_at") == RECORDED_AT
        and new.get("extraction_run") == "phdnews-design-system-promotion-build-31e75b2f"
        and new.get("extractor_version") == "clean-design-system-promoter/1"
        and new.get("mapping_rule_version") == "design-system-to-canonical/1"
    )


def canonical_path(record: dict) -> Path:
    kind, suffix = record["id"].split(":", 1)
    folders = {
        "design_token": "design/tokens",
        "theme": "design/themes",
        "responsive_contract": "design/responsive-contracts",
    }
    if kind == "relationship":
        root = ROOT / "database" / "relationships" / "design"
    else:
        if kind not in folders:
            raise PromotionError(f"unsupported design-system record type: {kind}")
        root = ROOT / "database" / "records" / folders[kind]
    return root / f"{suffix}.md"


def parse_media_rules(source_text: str, source_path: str):
    lines = source_text.splitlines()
    rules = []
    for index, raw_line in enumerate(lines):
        stripped = raw_line.strip()
        if "@media" not in stripped:
            continue
        commented = stripped.startswith("//") or stripped.startswith("/*")
        if commented:
            query = stripped.lstrip("/").lstrip("*").strip()
            query = query.split("//", 1)[0].strip()
            end_index = index
            excerpt = raw_line
        else:
            prelude = []
            cursor = index
            while cursor < len(lines):
                prelude.append(lines[cursor].strip())
                if "{" in lines[cursor]:
                    break
                cursor += 1
            query = " ".join(prelude).split("{", 1)[0].strip()
            depth = 0
            started = False
            end_index = cursor
            for scan in range(index, len(lines)):
                scan_line = lines[scan].split("//", 1)[0]
                for character in scan_line:
                    if character == "{":
                        depth += 1
                        started = True
                    elif character == "}":
                        depth -= 1
                if started and depth == 0:
                    end_index = scan
                    break
            excerpt = "\n".join(lines[index:end_index + 1])
        widths = [
            {"dimension": dimension.lower(), "value": value, "unit": unit.lower()}
            for dimension, value, unit in re.findall(
                r"(max|min)-width\s*:\s*([0-9.]+)\s*(px|em|rem)", query, flags=re.IGNORECASE
            )
        ]
        rules.append({
            "line_start": index + 1,
            "line_end": end_index + 1,
            "query": query,
            "state": "commented_out" if commented else "active",
            "source_excerpt": excerpt,
            "width_conditions": widths,
            "source_path": source_path,
        })
    return rules


def breakpoint_token_id(condition: dict) -> str:
    return f"design_token:breakpoint.{condition['dimension']}-width-{condition['value']}{condition['unit']}"


def literal_declaration_inventory(source_text: str):
    properties = Counter()
    samples = []
    declaration = re.compile(r"^([A-Za-z-]+)\s*:\s*([^;{}]+);")
    for line_number, raw in enumerate(source_text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith(("//", "/*", "*", "@")):
            continue
        match = declaration.match(stripped)
        if not match:
            continue
        prop, value = match.groups()
        if "$" in value or "var(" in value:
            continue
        properties[prop] += 1
        if len(samples) < 40:
            samples.append({"line": line_number, "property": prop, "value": value.strip()})
    return {
        "count": sum(properties.values()),
        "property_counts": dict(sorted(properties.items())),
        "sample_exclusions": samples,
        "reason": "Component-specific literal declarations have no shared source token identity; preserve them in the pinned stylesheet rather than inventing global tokens.",
    }


def build_plan():
    style_inventory = read_json(ROOT / "migration/reports/style-system-inventory.json")
    if style_inventory.get("source_commit") != SOURCE_COMMIT:
        raise PromotionError("style-system inventory source commit drifted")
    module = next((item for item in style_inventory.get("files", []) if item.get("path") == STYLE_MODULE_PATH), None)
    if not module or not module.get("content"):
        raise PromotionError("pinned all.module.scss source is missing")

    style_parts = []
    for number in ("001", "002", "003"):
        snapshot = read_json(ROOT / f"migration/snapshots/source/styles-part-{number}.json")
        if snapshot.get("source_commit") != SOURCE_COMMIT:
            raise PromotionError(f"styles-part-{number} source commit drifted")
        style_parts.extend(snapshot.get("files", []))
    if len(style_parts) != 31:
        raise PromotionError(f"expected 31 source SCSS files, found {len(style_parts)}")
    vendor_files = [item for item in style_parts if "/fontawesome6/" in item["path"] or "/ico/" in item["path"]]
    application_files = [item for item in style_parts if item not in vendor_files]
    if len(vendor_files) != 22 or len(application_files) != 9:
        raise PromotionError("source SCSS application/vendor classification drifted")

    templates_snapshot = read_json(ROOT / "migration/snapshots/source/templates.json")
    if templates_snapshot.get("source_commit") != SOURCE_COMMIT or len(templates_snapshot.get("files", [])) != 13:
        raise PromotionError("expected the pinned 13 Gatsby templates")

    staged_tokens = read_records(ROOT / "content/design-tokens")
    staged_themes = read_records(ROOT / "content/themes")
    if len(staged_tokens) != 46 or len(staged_themes) != 1:
        raise PromotionError(f"expected 46 staged tokens and one theme; found {len(staged_tokens)} and {len(staged_themes)}")
    source_theme = next((record for _, record, _ in staged_themes if record.get("id") == "theme:legacy-default"), None)
    if not source_theme or source_theme.get("mode") != "unknown" or len(source_theme.get("token_values", [])) != 46:
        raise PromotionError("legacy default theme must retain unknown mode and all 46 staged token values")

    nav_setting_path = ROOT / "content/site-settings/navigation-responsive-contract.md"
    nav_setting, _ = content.parse_document(nav_setting_path)
    nav_value = nav_setting.get("value") or {}
    footer = nav_value.get("footer_breakpoints_px") or {}

    media_rules = parse_media_rules(module["content"], STYLE_MODULE_PATH)
    active_rules = [rule for rule in media_rules if rule["state"] == "active"]
    commented_rules = [rule for rule in media_rules if rule["state"] == "commented_out"]
    if len(media_rules) != 30 or len(active_rules) != 25 or len(commented_rules) != 5:
        raise PromotionError(
            f"style-module media inventory drifted: total={len(media_rules)}, active={len(active_rules)}, commented={len(commented_rules)}"
        )

    breakpoint_occurrences = {}
    for rule in active_rules:
        for condition in rule["width_conditions"]:
            token_id = breakpoint_token_id(condition)
            occurrence = {
                "source_path": STYLE_MODULE_PATH,
                "line": rule["line_start"],
                "selector": rule["query"],
                "kind": "active_media_query_breakpoint",
            }
            occurrences = breakpoint_occurrences.setdefault(token_id, [])
            if occurrence not in occurrences:
                occurrences.append(occurrence)
            rule_breakpoints = rule.setdefault("breakpoint_ids", [])
            if token_id not in rule_breakpoints:
                rule_breakpoints.append(token_id)
    active_breakpoint_ids = sorted(breakpoint_occurrences)
    active_condition_set = {
        (condition["dimension"], condition["value"], condition["unit"])
        for rule in active_rules for condition in rule["width_conditions"]
    }
    commented_only_widths = sorted({
        f"{condition['dimension']}-width-{condition['value']}{condition['unit']}"
        for rule in commented_rules for condition in rule["width_conditions"]
        if (condition["dimension"], condition["value"], condition["unit"]) not in active_condition_set
    })
    if len(active_breakpoint_ids) != 17:
        raise PromotionError(f"expected 17 active style-module width breakpoints, found {len(active_breakpoint_ids)}")
    for rule in active_rules + commented_rules:
        rule.setdefault("breakpoint_ids", [])
        rule.pop("width_conditions", None)

    vendor_media_exclusions = []
    for source_file in vendor_files:
        for line_number, line in enumerate((source_file.get("content") or "").splitlines(), start=1):
            if "@media" in line and not line.strip().startswith("//"):
                vendor_media_exclusions.append({
                    "source_path": source_file["path"], "line": line_number,
                    "query": line.strip(),
                    "reason": "vendor stylesheet; preserved as source evidence and excluded from application design tokens",
                })

    legacy_taxonomy = read_records(ROOT / "content/taxonomies/categories") + read_records(ROOT / "content/taxonomies/tags")
    _ = legacy_taxonomy

    existing, load_errors = content.load_dataset()
    if load_errors:
        raise PromotionError("canonical dataset cannot be indexed:\n" + "\n".join(load_errors[:30]))
    planned = dict(existing)
    outputs = {}
    schemas, registry = content.load_schema_registry()

    def register(record: dict, body: str = ""):
        errors = content.validate_record(record, canonical_path(record), schemas, registry)
        if errors:
            raise PromotionError("\n".join(errors))
        path = canonical_path(record)
        serialized = content.serialize_document(record, body)
        prior = planned.get(record["id"])
        if prior:
            if prior[1] != path:
                raise PromotionError(f"canonical record path drift for {record['id']}: {prior[1]} != {path}")
            if not path.exists() or path.read_text(encoding="utf-8") != serialized:
                safe_upgrade = (
                    prior[2].rstrip() == body.rstrip()
                    and safe_design_token_provenance_upgrade(prior[0], record)
                )
                if not safe_upgrade:
                    raise PromotionError(f"refusing to overwrite differing canonical record: {record['id']}")
        elif path.exists() and path.read_text(encoding="utf-8") != serialized:
            raise PromotionError(f"refusing to overwrite differing canonical file: {path}")
        outputs[path] = serialized
        planned[record["id"]] = (record, path, body)

    token_records = []
    token_id_map = {}
    for path, staged, _body in staged_tokens:
        record = dict(staged)
        record["legacy"] = dict(record.get("legacy") or {})
        old_id = record["id"]
        if old_id in SIZING_REMAP:
            token_id_map[old_id] = SIZING_REMAP[old_id]["id"]
            continue
        if record["token_name"] in {"sass.page-container-max-width", "sass.timeline-container-max-width"}:
            record["category"] = "sizing"
            record["value_type"] = "length"
        elif record["token_name"] == "sass.border-gray-color":
            record["category"] = "border"
        source_path = ((record.get("legacy") or {}).get("source_locations") or [{}])[0].get("source_path")
        record["provenance"] = source_provenance(source_path or path.relative_to(ROOT).as_posix())
        token_id_map[old_id] = record["id"]
        token_records.append(record)

    for token_id in active_breakpoint_ids:
        suffix = token_id.split(":", 1)[1]
        match = re.fullmatch(r"breakpoint\.(max|min)-width-([0-9.]+)(px|em|rem)", suffix)
        if not match:
            raise PromotionError(f"invalid generated breakpoint ID: {token_id}")
        dimension, value, unit = match.groups()
        occurrences = breakpoint_occurrences[token_id]
        record = {
            "id": token_id,
            "type": "design_token",
            "schema_version": 1,
            "token_name": suffix,
            "category": "breakpoint",
            "value_type": "length",
            "value": f"{value}{unit}",
            "description": f"Active {dimension}-width responsive breakpoint extracted from all.module.scss.",
            "source_selector": occurrences[0]["selector"],
            "provenance": source_provenance(STYLE_MODULE_PATH),
            "legacy": {
                "source_locations": occurrences,
                "extraction_rule": "active_media_query_breakpoint",
                "dimension": f"{dimension}-width",
            },
        }
        token_records.append(record)

    if len({record["id"] for record in token_records}) != 61:
        raise PromotionError("canonical design-token IDs are not unique or expected 61 tokens")

    token_by_id = {record["id"]: record for record in token_records}
    for record in token_records:
        register(record)

    theme = dict(source_theme)
    theme["provenance"] = source_provenance("migration/reports/style-system-inventory.json")
    theme["legacy"] = dict(theme.get("legacy") or {})
    old_breakpoints = theme["legacy"].pop("breakpoints", [])
    theme["legacy"]["legacy_breakpoint_labels_reclassified_as_sizing"] = old_breakpoints
    theme["legacy"]["active_style_module_breakpoints"] = [
        token_by_id[token_id]["value"] for token_id in active_breakpoint_ids
    ]
    theme["legacy"]["source_style_file_count"] = 31
    theme["legacy"]["application_style_file_count"] = 9
    theme["legacy"]["vendor_style_file_count_excluded"] = 22
    theme["legacy"]["style_module_file_count"] = 1
    mapped_values = []
    mapped_by_id = {}
    for token_value in theme["token_values"]:
        token_id = token_id_map.get(token_value["token_id"], token_value["token_id"])
        value = token_value["value"]
        if token_id in mapped_by_id and mapped_by_id[token_id]["value"] != value:
            raise PromotionError(f"duplicate staged theme values disagree for {token_id}")
        mapped_by_id[token_id] = {"token_id": token_id, "value": value}
    for token_id in active_breakpoint_ids:
        mapped_by_id[token_id] = {"token_id": token_id, "value": token_by_id[token_id]["value"]}
    mapped_values = list(mapped_by_id.values())
    if len(mapped_values) != 61:
        raise PromotionError("theme token references are not one-to-one with the 61 canonical tokens")
    theme["token_values"] = mapped_values
    register(theme)

    style_rules = []
    for rule in media_rules:
        style_rules.append({
            "id": f"style-module-media-line-{rule['line_start']}",
            "state": rule["state"],
            "query": rule["query"],
            "source_path": STYLE_MODULE_PATH,
            "line_start": rule["line_start"],
            "line_end": rule["line_end"],
            "breakpoint_ids": rule["breakpoint_ids"],
            "source_excerpt": rule["source_excerpt"],
            "description": (
                "Active source responsive rule; declarations remain component-specific."
                if rule["state"] == "active"
                else "Commented-out source media rule; not treated as active responsive behavior."
            ),
        })
    style_contract = {
        "id": "responsive_contract:legacy-style-module",
        "type": "responsive_contract",
        "schema_version": 1,
        "name": "Legacy PhDNews style-module responsive contract",
        "scope": STYLE_MODULE_PATH,
        "breakpoint_ids": active_breakpoint_ids,
        "rules": style_rules,
        "provenance": source_provenance(STYLE_MODULE_PATH),
        "legacy": {
            "source_style_file_count": 31,
            "application_style_file_count": 9,
            "vendor_style_file_count_excluded": 22,
            "style_module_file_count": 1,
            "media_block_counts": {"total": 30, "active": 25, "commented_out": 5},
            "active_width_breakpoint_count": 17,
            "commented_width_conditions": [
                condition
                for rule in commented_rules
                for condition in re.findall(r"(max|min)-width\s*:\s*([0-9.]+)\s*(px|em|rem)", rule["query"], flags=re.IGNORECASE)
            ],
            "literal_component_declarations_excluded": literal_declaration_inventory(module["content"]),
            "token_policy": "Promote source variables, custom properties, font-family declarations and active media-query breakpoints. Keep component-specific literal declarations in the pinned stylesheet unless a reusable source token identity exists.",
        },
    }
    register(style_contract)

    navigation_breakpoint_ids = set()
    navigation_rules = []
    nav_source_path = "migration/intermediate/navigation-structure.json"
    for key in ("top_nav_breakpoints_px", "footer_column_breakpoints_px", "footer_copy_hide_breakpoints_px"):
        values = footer.get(key, [])
        ids = []
        for value in values:
            token_id = f"design_token:breakpoint.max-width-{value}px"
            if token_id not in token_by_id:
                raise PromotionError(f"navigation breakpoint {value}px has no active source token")
            ids.append(token_id)
            navigation_breakpoint_ids.add(token_id)
        navigation_rules.append({
            "id": f"navigation-{key}",
            "state": "documented_behavior",
            "query": f"{key}: {json.dumps(values)}",
            "source_path": nav_source_path,
            "line_start": 1,
            "line_end": 1,
            "breakpoint_ids": ids,
            "source_excerpt": json.dumps({key: values}, ensure_ascii=False, sort_keys=True),
            "description": "Source-backed navigation responsive breakpoint list.",
        })
    action_strip = footer.get("footer_action_strip")
    navigation_rules.append({
        "id": "navigation-footer-action-strip",
        "state": "documented_behavior",
        "query": f"footer_action_strip: {action_strip}",
        "source_path": nav_source_path,
        "line_start": 1,
        "line_end": 1,
        "breakpoint_ids": [],
        "source_excerpt": json.dumps({"footer_action_strip": action_strip}, ensure_ascii=False, sort_keys=True),
        "description": "Preserve the source-described horizontal scrolling behavior without inferring an undocumented threshold.",
    })
    nav_item_contract = nav_value.get("nav_item_contract") or {}
    navigation_rules.append({
        "id": "navigation-item-active-match",
        "state": "documented_behavior",
        "query": nav_item_contract.get("active_class", "active-path behavior not exposed"),
        "source_path": nav_item_contract.get("source_file", "gatsby-site/src/components/nav-item.js"),
        "line_start": 1,
        "line_end": 1,
        "breakpoint_ids": [],
        "source_excerpt": json.dumps(nav_item_contract, ensure_ascii=False, sort_keys=True),
        "description": "Preserve exact-path and containing-path active-state behavior from the source NavItem contract.",
    })
    navigation_contract = {
        "id": "responsive_contract:navigation",
        "type": "responsive_contract",
        "schema_version": 1,
        "name": "Legacy PhDNews navigation responsive contract",
        "scope": "top navigation and footer",
        "breakpoint_ids": sorted(navigation_breakpoint_ids),
        "rules": navigation_rules,
        "provenance": source_provenance(nav_source_path),
        "legacy": {
            "source_site_setting_id": nav_setting["id"],
            "source_site_setting_path": nav_setting_path.relative_to(ROOT).as_posix(),
            "top_navigation_breakpoints_px": nav_value.get("top_navigation_breakpoints_px", {}),
            "nav_item_contract": nav_item_contract,
            "no_unobserved_thresholds_inferred": True,
        },
    }
    register(navigation_contract)

    relationships = []
    for token in token_records:
        relationships.append({
            "relationship_type": "uses_design_token",
            "from": {"id": theme["id"], "type": "theme"},
            "to": {"id": token["id"], "type": "design_token"},
            "role": token["token_name"],
            "relationship_metadata": {"category": token["category"], "value": token["value"]},
            "source_path": "content/themes/legacy-default.md",
        })
    for contract in (style_contract, navigation_contract):
        for token_id in contract["breakpoint_ids"]:
            token = token_by_id[token_id]
            relationships.append({
                "relationship_type": "uses_breakpoint",
                "from": {"id": contract["id"], "type": "responsive_contract"},
                "to": {"id": token_id, "type": "design_token"},
                "role": token["token_name"],
                "relationship_metadata": {"value": token["value"]},
                "source_path": contract["provenance"]["source_path"],
            })
    if len(relationships) != 83:
        raise PromotionError(f"expected 83 typed design-system relationships, found {len(relationships)}")

    for relation in relationships:
        identity = "|".join((
            relation["relationship_type"], relation["from"]["id"],
            relation["to"]["id"], relation["role"],
        ))
        record = {
            "id": stable_id("relationship", identity),
            "type": "relationship",
            "schema_version": 1,
            "relationship_type": relation["relationship_type"],
            "from": relation["from"],
            "to": relation["to"],
            "role": relation["role"],
            "relationship_metadata": relation["relationship_metadata"],
            "provenance": source_provenance(relation["source_path"]),
        }
        register(record)

    for record, path, _body in planned.values():
        if record.get("type") in {"theme", "responsive_contract", "relationship", "design_token"}:
            errors = content.validate_references(record, planned, path)
            if errors:
                raise PromotionError("\n".join(errors))

    categories = Counter(record["category"] for record in token_records)
    report = {
        "source": {
            "source_repository": "p1458/phdnews",
            "source_commit": SOURCE_COMMIT,
            "source_build_commit": BUILD_COMMIT,
            "scss_source_files": 31,
            "application_scss_files": 9,
            "vendor_scss_files_excluded": 22,
            "style_module_files": 1,
            "gatsby_templates": 13,
            "source_scss_paths": [item["path"] for item in style_parts],
            "vendor_scss_exclusions": [item["path"] for item in vendor_files],
            "template_paths": [item["path"] for item in templates_snapshot["files"]],
        },
        "tokens": {
            "staged_tokens": 46,
            "canonical_tokens": len(token_records),
            "duplicate_staging_breakpoint_records_reclassified": 2,
            "sizing_reclassifications": 2,
            "active_width_breakpoints": len(active_breakpoint_ids),
            "active_breakpoint_ids": active_breakpoint_ids,
            "category_counts": dict(sorted(categories.items())),
            "categories_without_global_source_tokens": ["spacing", "radius", "shadow"],
        },
        "theme": {
            "count": 1,
            "id": theme["id"],
            "mode": theme["mode"],
            "token_values": len(theme["token_values"]),
            "variants_not_observed": ["dark", "high_contrast"],
        },
        "responsive": {
            "contract_count": 2,
            "style_module_media_blocks": {"total": len(media_rules), "active": len(active_rules), "commented_out": len(commented_rules)},
            "style_module_active_breakpoints": len(active_breakpoint_ids),
            "navigation_breakpoints": len(navigation_breakpoint_ids),
            "commented_only_widths": commented_only_widths,
            "vendor_media_exclusions": vendor_media_exclusions,
        },
        "relationships": {
            "count": len(relationships),
            "theme_token_relationships": len(token_records),
            "responsive_breakpoint_relationships": len(relationships) - len(token_records),
        },
        "exclusions": {
            "misclassified_staging_breakpoint_records": [
                {"staging_id": source_id, "canonical_sizing_id": mapping["id"],
                 "disposition": "deduplicated into the existing Sass sizing token"}
                for source_id, mapping in sorted(SIZING_REMAP.items())
            ],
            "vendor_scss_files": [item["path"] for item in vendor_files],
            "commented_out_media_rules": [
                {"source_path": STYLE_MODULE_PATH, "line_start": rule["line_start"], "query": rule["query"]}
                for rule in commented_rules
            ],
            "vendor_media_queries": vendor_media_exclusions,
            "literal_component_declarations": style_contract["legacy"]["literal_component_declarations_excluded"],
            "no_dark_or_high_contrast_theme_evidence": True,
        },
        "canonical": {
            "created_or_unchanged_files": len(outputs),
            "design_tokens": len(token_records),
            "themes": 1,
            "responsive_contracts": 2,
            "typed_relationships": len(relationships),
        },
        "validation": {
            "all_31_scss_source_files_classified": True,
            "all_13_templates_inventoried": True,
            "all_active_width_breakpoints_mapped": True,
            "all_theme_token_references_resolve": True,
            "all_responsive_breakpoint_references_resolve": True,
            "theme_mode_remains_unknown": theme["mode"] == "unknown",
            "no_unobserved_theme_variants_invented": True,
        },
    }
    return outputs, report, planned


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run", action="store_true")
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        outputs, report, _planned = build_plan()
        report_text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if args.dry_run:
            print(report_text, end="")
            return 0
        if args.check:
            errors = []
            for path, expected in outputs.items():
                if not path.exists() or path.read_text(encoding="utf-8") != expected:
                    errors.append(f"generated design-system record differs: {path.relative_to(ROOT)}")
            if not REPORT_PATH.exists() or REPORT_PATH.read_text(encoding="utf-8") != report_text:
                errors.append(f"design-system promotion report differs: {REPORT_PATH.relative_to(ROOT)}")
            if errors:
                raise PromotionError("\n".join(errors))
            print("Design-system promotion is deterministic and canonical records are current.")
            return 0
        for path, serialized in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists() and path.read_text(encoding="utf-8") != serialized:
                raise PromotionError(f"refusing to overwrite differing canonical file: {path}")
            path.write_text(serialized, encoding="utf-8", newline="\n")
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(report_text, encoding="utf-8", newline="\n")
        print(json.dumps({"written_or_verified": len(outputs), "report": str(REPORT_PATH.relative_to(ROOT))}, ensure_ascii=False))
        return 0
    except (OSError, content.ContentError, PromotionError, KeyError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
