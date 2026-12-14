#!/usr/bin/env python3
"""Parse and validate provisional PhDNews taxonomy Markdown drafts."""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from yaml.tokens import AnchorToken, AliasToken, TagToken

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas" / "phdnews"
TAXONOMY_TYPES = {"category", "tag", "topic"}
BLOCK_TYPES = {
    "image", "quote", "table", "embed", "faq", "related_content",
    "subscription", "source", "form", "gallery", "legacy_html",
}


class DraftError(ValueError):
    """A source document violates the documented Markdown grammar."""


class UniqueKeyLoader(yaml.SafeLoader):
    pass


# PyYAML defaults to YAML 1.1. Use YAML 1.2 boolean spelling and keep
# timestamps as strings rather than implicitly constructing datetime values.
UniqueKeyLoader.yaml_implicit_resolvers = {
    key: [(tag, pattern) for tag, pattern in resolvers
          if tag not in {"tag:yaml.org,2002:bool", "tag:yaml.org,2002:timestamp"}]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
UniqueKeyLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
    list("tTfF"),
)


def _unique_mapping(loader: UniqueKeyLoader, node: yaml.MappingNode, deep: bool = False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str):
            raise DraftError("YAML mapping keys must be strings")
        if key == "<<":
            raise DraftError("YAML merge keys are forbidden")
        if key in mapping:
            raise DraftError(f"duplicate YAML key: {key}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping
)


def _reject_yaml_features(source: str) -> None:
    try:
        for token in yaml.scan(source, Loader=UniqueKeyLoader):
            if isinstance(token, (AnchorToken, AliasToken, TagToken)):
                raise DraftError("YAML anchors, aliases, and custom tags are forbidden")
    except yaml.YAMLError as exc:
        raise DraftError(f"malformed YAML: {exc}") from exc


def _reject_implicit_values(value: Any, path: str = "$") -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise DraftError(f"non-finite number at {path}")
    if isinstance(value, (dict, list)):
        items = value.items() if isinstance(value, dict) else enumerate(value)
        for key, child in items:
            _reject_implicit_values(child, f"{path}.{key}")
    elif value is not None and not isinstance(value, (str, bool, int, float)):
        raise DraftError(f"unsupported YAML value at {path}: {type(value).__name__}")


def load_yaml_mapping(source: str, *, label: str) -> dict[str, Any]:
    _reject_yaml_features(source)
    try:
        value = yaml.load(source, Loader=UniqueKeyLoader)
    except (yaml.YAMLError, DraftError) as exc:
        raise DraftError(f"{label}: {exc}") from exc
    if value is None:
        value = {}
    if not isinstance(value, dict):
        raise DraftError(f"{label}: YAML document must be a mapping")
    _reject_implicit_values(value)
    return value


def parse_document(text: str, *, label: str = "<document>") -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if text.startswith("\ufeff"):
        raise DraftError(f"{label}: UTF-8 BOM is forbidden")
    if "\r" in text:
        raise DraftError(f"{label}: CRLF or bare CR line endings are forbidden")
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise DraftError(f"{label}: frontmatter must start at byte zero with ---")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise DraftError(f"{label}: frontmatter closing delimiter is missing") from exc
    frontmatter = load_yaml_mapping("\n".join(lines[1:end]), label=f"{label} frontmatter")
    body = lines[end + 1:]
    blocks: list[dict[str, Any]] = []
    index = 0
    fence_char: str | None = None
    fence_length = 0
    while index < len(body):
        line = body[index]
        fence = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence_char is not None:
            closing = re.match(r"^ {0,3}([`~]+)\s*$", line)
            if closing and closing.group(1)[0] == fence_char and len(closing.group(1)) >= fence_length:
                fence_char = None
                fence_length = 0
            index += 1
            continue
        if fence:
            fence_char = fence.group(1)[0]
            fence_length = len(fence.group(1))
            index += 1
            continue
        if line.startswith("\\:::"):
            index += 1
            continue
        if not line.startswith(":::"):
            index += 1
            continue
        block_type = line[3:].strip()
        if not block_type or block_type not in BLOCK_TYPES:
            raise DraftError(f"{label}: unknown or empty directive type at body line {index + 1}")
        start = index + 1
        cursor = start
        while cursor < len(body) and body[cursor] != ":::":
            if body[cursor].startswith(":::"):
                raise DraftError(f"{label}: nested or malformed directive at body line {cursor + 1}")
            cursor += 1
        if cursor == len(body):
            raise DraftError(f"{label}: missing closing ::: for {block_type}")
        props = load_yaml_mapping("\n".join(body[start:cursor]), label=f"{label} {block_type} props")
        blocks.append({"block_type": block_type, "version": 1, "props": props})
        index = cursor + 1
    if blocks and frontmatter.get("body_grammar_version") != 1:
        raise DraftError(f"{label}: typed directives require body_grammar_version: 1")
    return frontmatter, blocks


def _load_schemas() -> tuple[dict[str, dict[str, Any]], Registry]:
    envelope = json.loads((SCHEMA_DIR / "record-envelope-v1.schema.json").read_text(encoding="utf-8"))
    taxonomy = json.loads((SCHEMA_DIR / "taxonomy-term-v1.schema.json").read_text(encoding="utf-8"))
    block = json.loads((SCHEMA_DIR / "block-v1.schema.json").read_text(encoding="utf-8"))
    for schema in (envelope, taxonomy, block):
        Draft202012Validator.check_schema(schema)
    registry = Registry().with_resource(envelope["$id"], Resource.from_contents(envelope))
    return {"taxonomy": taxonomy, "block": block}, registry



def resolve_references(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Resolve only explicit stable IDs; URI locators are lookup metadata, never identity."""
    id_index: dict[str, dict[str, Any]] = {}
    uri_index: dict[str, str] = {}
    duplicate_ids: set[str] = set()
    duplicate_uris: set[str] = set()
    for record in records:
        stable_id = record["id"]
        if stable_id in id_index:
            duplicate_ids.add(stable_id)
        else:
            id_index[stable_id] = record
        locator = record.get("uri_locator")
        if locator:
            if locator in uri_index:
                duplicate_uris.add(locator)
            else:
                uri_index[locator] = stable_id

    unresolved: list[dict[str, str]] = []
    wrong_type: list[dict[str, str]] = []
    for record in records:
        for parent_id in record.get("parent_ids", []):
            target = id_index.get(parent_id)
            if target is None:
                unresolved.append({"source": record["id"], "target": parent_id, "field": "parent_ids"})
            elif target.get("type") != parent_id.split(":", 1)[0]:
                wrong_type.append({"source": record["id"], "target": parent_id, "field": "parent_ids"})
        for reference in record.get("references", []):
            if reference.get("external") is True:
                continue
            target_id = reference.get("target_id")
            target = id_index.get(target_id)
            if target is None:
                unresolved.append({"source": record["id"], "target": str(target_id), "field": "references"})
            elif target.get("type") != reference.get("target_type"):
                wrong_type.append({"source": record["id"], "target": str(target_id), "field": "references"})

    return {
        "unique_stable_ids": len(id_index),
        "duplicate_stable_ids": sorted(duplicate_ids),
        "unique_uri_locators": len(uri_index),
        "duplicate_uri_locators": sorted(duplicate_uris),
        "unresolved_internal_references": unresolved,
        "wrong_type_internal_references": wrong_type,
    }


def validate_documents(paths: list[Path]) -> dict[str, Any]:
    schemas, registry = _load_schemas()
    taxonomy_validator = Draft202012Validator(
        schemas["taxonomy"], registry=registry, format_checker=FormatChecker()
    )
    block_validator = Draft202012Validator(
        schemas["block"], format_checker=FormatChecker()
    )
    records: list[tuple[Path, dict[str, Any]]] = []
    errors: list[dict[str, str]] = []
    for path in sorted(paths):
        try:
            raw = path.read_text(encoding="utf-8")
            label = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)
            record, blocks = parse_document(raw, label=label)
            for error in taxonomy_validator.iter_errors(record):
                location = ".".join(str(part) for part in error.absolute_path) or "$"
                raise DraftError(f"schema {location}: {error.message}")
            for block_index, block in enumerate(blocks):
                for error in block_validator.iter_errors(block):
                    location = ".".join(str(part) for part in error.absolute_path) or "$"
                    raise DraftError(f"block[{block_index}] {location}: {error.message}")
            if record.get("type") not in TAXONOMY_TYPES:
                raise DraftError("record type is not category, tag, or topic")
            expected_dir = "categories" if record["type"] == "category" else "tags" if record["type"] == "tag" else "topics"
            if path.parent.name != expected_dir:
                raise DraftError(f"type/path mismatch: {record['type']} must be under {expected_dir}/")
            if not str(record.get("id", "")).startswith(record["type"] + ":"):
                raise DraftError("stable ID prefix does not match taxonomy type")
            provenance = record.get("provenance", {})
            if provenance.get("origin") != "legacy_migration" or not provenance.get("source_path"):
                raise DraftError("legacy source provenance is incomplete")
            legacy = record.get("legacy", {})
            if legacy.get("database_identifier_present") is not False:
                raise DraftError("provisional draft must explicitly state database_identifier_present: false")
            schema_raw = record.get("seo", {}).get("schema_raw")
            if schema_raw:
                json.loads(schema_raw)
            records.append((path, record))
        except (OSError, UnicodeError, json.JSONDecodeError, DraftError, yaml.YAMLError) as exc:
            errors.append({"path": str(path), "error": str(exc)})

    resolution = resolve_references([record for _, record in records])

    return {
        "documents_seen": len(paths),
        "documents_parsed_and_schema_valid": len(records),
        "document_errors": errors,
        "unique_stable_ids": resolution["unique_stable_ids"],
        "duplicate_stable_ids": resolution["duplicate_stable_ids"],
        "unique_uri_locators": resolution["unique_uri_locators"],
        "duplicate_uri_locators": resolution["duplicate_uri_locators"],
        "unresolved_internal_references": resolution["unresolved_internal_references"],
        "wrong_type_internal_references": resolution["wrong_type_internal_references"],
        "canonical_records_promoted": 0,
        "reference_resolution_policy": "stable IDs only; URI locators are indexed but never treated as identity",
        "success": not (errors or resolution["duplicate_stable_ids"] or resolution["duplicate_uri_locators"] or resolution["unresolved_internal_references"] or resolution["wrong_type_internal_references"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "migration/intermediate/markdown-drafts/taxonomies")
    parser.add_argument("--expected-count", type=int, default=60)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    paths = sorted(p for p in args.root.rglob("*.md") if p.is_file())
    result = validate_documents(paths)
    result["expected_documents"] = args.expected_count
    result["count_matches_expected"] = len(paths) == args.expected_count
    result["success"] = result["success"] and result["count_matches_expected"]
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
