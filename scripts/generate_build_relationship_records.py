#!/usr/bin/env python3
"""Generate provisional typed relationship records and integrity indexes from Build evidence."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_taxonomy_markdown_drafts import parse_document  # noqa: E402

SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"
BUILD_COMMIT = "31e75b2f20d89b7b19db34a005246ea83cd8fae3"
SPECIAL_DISCUSSION_POST_KEY = "964e"


def normalize_uri(value: str) -> str:
    parsed = urlsplit(value.strip())
    path = unicodedata.normalize("NFC", unquote(parsed.path or value.strip()))
    if not path.startswith("/"):
        path = "/" + path
    if path != "/" and not path.endswith("/"):
        path += "/"
    return path


def load_endpoint_registry(article_root: Path, discussion_root: Path, taxonomy_root: Path):
    registry = {}
    uri_index = defaultdict(list)
    for path in sorted(article_root.rglob("*.md")):
        key = path.stem
        record_id = f"article:{key}"
        registry[( "article", key)] = {"id": record_id, "type": "article", "path": str(path), "source_key": key, "identity_status": "provisional_build_permalink_key"}
    for path in sorted(discussion_root.rglob("*.md")):
        key = path.stem
        record_id = f"discussion_entry:{key}"
        registry[("discussion_entry", key)] = {"id": record_id, "type": "discussion_entry", "path": str(path), "identity_status": "provisional_build_permalink_key"}
    for path in sorted(taxonomy_root.rglob("*.md")):
        frontmatter, _ = parse_document(path.read_text(encoding="utf-8"), label=str(path))
        if frontmatter.get("type") != "tag":
            continue
        record = {"id": frontmatter["id"], "type": "tag", "path": str(path), "source_key": frontmatter.get("uri_locator"), "identity_status": "provisional_build_uri_locator"}
        registry[("tag", record["id"])] = record
        for locator in [frontmatter.get("uri_locator"), *frontmatter.get("aliases", [])]:
            if isinstance(locator, str) and locator.strip().startswith("/"):
                uri_index[normalize_uri(locator)].append(record)
    special = {
        "id": "source_record:wp-post-964e", "type": "source_record",
        "path": "Build evidence: special discussion-container post permalinkKey=964e",
        "source_key": SPECIAL_DISCUSSION_POST_KEY,
        "role": "discussion_container",
        "identity_status": "provisional_special_discussion_container",
    }
    registry[("source_record", SPECIAL_DISCUSSION_POST_KEY)] = special
    return registry, {key: sorted({item["id"]: item for item in values}.values(), key=lambda x: x["id"])
                      for key, values in uri_index.items()}


def resolve_endpoint(endpoint_type: str, key: str, key_kind: str, relation: str, registry: dict, uri_index: dict):
    if endpoint_type == "hashtag":
        if key_kind != "uri_locator" or not key:
            return None, "unavailable", "tag endpoint has no URI locator"
        matches = uri_index.get(normalize_uri(key), [])
        if len(matches) == 1:
            return {"id": matches[0]["id"], "type": "tag"}, None, None
        if len(matches) > 1:
            return None, "ambiguous", "tag URI locator maps to multiple provisional tag records"
        return None, "unresolved", "tag URI locator has no provisional taxonomy record"
    if endpoint_type == "article" and key == SPECIAL_DISCUSSION_POST_KEY and relation == "commented_on":
        item = registry.get(("source_record", SPECIAL_DISCUSSION_POST_KEY))
        return ({"id": item["id"], "type": item["type"]}, None, None) if item else (None, "unavailable", "special discussion container endpoint is not registered")
    item = registry.get((endpoint_type, key))
    if item:
        return {"id": item["id"], "type": item["type"]}, None, None
    return None, "unresolved", f"{endpoint_type} Build key {key!r} has no corresponding provisional record"


def edge_signature(row: dict) -> tuple[str, ...]:
    return tuple(row[key] for key in ("from_type", "from_key", "relation", "to_type", "to_key", "to_key_kind"))


def build_relationship_records(rows: list[dict], registry: dict, uri_index: dict):
    records, exceptions = [], []
    seen = set()
    duplicates = []
    for row in rows:
        signature = edge_signature(row)
        if signature in seen:
            duplicates.append(signature)
            exceptions.append({"disposition": "duplicate", "reason": "duplicate source edge signature",
                               "source_edge": list(signature), "evidence_path": row["evidence_paths_json"]})
            continue
        seen.add(signature)
        from_endpoint, from_status, from_reason = resolve_endpoint(
            row["from_type"], row["from_key"], "build_key", row["relation"], registry, uri_index)
        to_endpoint, to_status, to_reason = resolve_endpoint(
            row["to_type"], row["to_key"], row["to_key_kind"], row["relation"], registry, uri_index)
        if from_status or to_status:
            exceptions.append({
                "disposition": from_status or to_status,
                "reason": "; ".join(value for value in (from_reason, to_reason) if value),
                "source_edge": list(signature),
                "observations": int(row["observations"]),
                "source_payload_paths": json.loads(row["source_payload_paths_json"]),
                "evidence_paths": json.loads(row["evidence_paths_json"]),
                "route_roles": row["route_roles"].split("|") if row["route_roles"] else [],
            })
            continue
        record_id = "relationship:" + hashlib.sha256(
            json.dumps(signature, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:24]
        source_paths = json.loads(row["source_payload_paths_json"])
        evidence_paths = json.loads(row["evidence_paths_json"])
        records.append({
            "id": record_id,
            "type": "relationship",
            "schema_version": 1,
            "relationship_type": row["relation"],
            "from": from_endpoint,
            "to": to_endpoint,
            "role": row["relation"],
            "provenance": {
                "origin": "legacy_migration",
                "recorded_at": "2026-12-17T00:00:00Z",
                "extraction_run": "build-relationship-extraction-31e75b2f",
                "source_repository": "p1458/phdnews",
                "source_commit": SOURCE_COMMIT,
                "source_build_commit": BUILD_COMMIT,
                "source_path": source_paths[0] if source_paths else None,
                "extractor_version": "1",
                "mapping_rule_version": "relationship-records-v1",
            },
            "relationship_metadata": {
                "observations": int(row["observations"]),
                "source_payload_paths": source_paths,
                "evidence_paths": evidence_paths,
                "route_roles": row["route_roles"].split("|") if row["route_roles"] else [],
                "source_identity_basis": "Build permalink key or URI locator; not a WordPress database primary key",
                "database_foreign_key_status": "unverified",
            },
        })
    return sorted(records, key=lambda x: x["id"]), exceptions, duplicates


def build_indexes(records: list[dict]):
    forward, reverse, adjacency = defaultdict(list), defaultdict(list), defaultdict(lambda: {"outgoing": [], "incoming": []})
    for record in records:
        source_id, target_id = record["from"]["id"], record["to"]["id"]
        forward[source_id].append(record["id"])
        reverse[target_id].append(record["id"])
        adjacency[source_id]["outgoing"].append(record["id"])
        adjacency[target_id]["incoming"].append(record["id"])
    return (
        {key: sorted(value) for key, value in sorted(forward.items())},
        {key: sorted(value) for key, value in sorted(reverse.items())},
        {key: {"outgoing": sorted(value["outgoing"]), "incoming": sorted(value["incoming"])}
         for key, value in sorted(adjacency.items())},
    )


def validate_integrity(records: list[dict], registry: dict):
    errors = []
    ids = [record["id"] for record in records]
    if len(ids) != len(set(ids)):
        errors.append("duplicate relationship stable IDs")
    signatures = set()
    parent_graph = defaultdict(list)
    thread_roots = {}
    relation_counts = defaultdict(Counter)
    for record in records:
        relation = record["relationship_type"]
        source, target = record["from"], record["to"]
        signature = (source["id"], relation, target["id"])
        if signature in signatures:
            errors.append(f"duplicate relationship edge: {signature}")
        signatures.add(signature)
        for endpoint in (source, target):
            if endpoint["id"].split(":", 1)[0] != endpoint["type"]:
                errors.append(f"wrong-type endpoint prefix: {endpoint}")
            if not any(item["id"] == endpoint["id"] and item["type"] == endpoint["type"] for item in registry.values()):
                errors.append(f"dangling endpoint: {endpoint}")
        if relation == "parent":
            if source["type"] != "discussion_entry" or target["type"] != "discussion_entry":
                errors.append("parent relationship must connect discussion entries")
            parent_graph[source["id"]].append(target["id"])
        elif relation == "thread_root":
            if source["type"] != "discussion_entry" or target["type"] != "discussion_entry":
                errors.append("thread_root relationship must connect discussion entries")
            thread_roots[source["id"]] = target["id"]
        elif relation == "commented_on":
            if source["type"] != "discussion_entry" or target["type"] != "source_record":
                errors.append("commented_on must connect a discussion entry to the special source record")
        elif relation == "tag_reference":
            if source["type"] not in {"article", "discussion_entry"} or target["type"] != "tag":
                errors.append("tag_reference must target a provisional tag")
        relation_counts[(source["id"], relation)][target["id"]] += 1

    visiting, visited = set(), set()
    def visit(node):
        if node in visiting:
            errors.append(f"parent cycle detected at {node}")
            return
        if node in visited:
            return
        visiting.add(node)
        for parent in parent_graph.get(node, []):
            visit(parent)
        visiting.remove(node)
        visited.add(node)
    for node in list(parent_graph):
        visit(node)

    for child, parents in parent_graph.items():
        child_root = thread_roots.get(child)
        for parent in parents:
            parent_root = thread_roots.get(parent)
            if child_root and parent_root and child_root != parent_root:
                errors.append(f"parent/thread_root inconsistency: {child} -> {parent}")
    for (endpoint_type, _), endpoint in registry.items():
        if endpoint_type != "discussion_entry":
            continue
        source_id = endpoint["id"]
        commented_targets = relation_counts.get((source_id, "commented_on"), {})
        root_targets = relation_counts.get((source_id, "thread_root"), {})
        parent_targets = relation_counts.get((source_id, "parent"), {})
        if sum(commented_targets.values()) != 1:
            errors.append(f"commented_on cardinality must be exactly one for {source_id}")
        if sum(root_targets.values()) != 1:
            errors.append(f"thread_root cardinality must be exactly one for {source_id}")
        if sum(parent_targets.values()) > 1:
            errors.append(f"parent cardinality exceeds one for {source_id}")
        root_id = next(iter(root_targets), None)
        if parent_targets and root_id == source_id:
            errors.append(f"reply cannot identify itself as thread root: {source_id}")
        if not parent_targets and root_id is not None and root_id != source_id:
            errors.append(f"root topic must point to itself: {source_id}")
    return sorted(set(errors))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=ROOT / "migration/mappings/build-evidence-relationship-ledger.deduplicated.csv")
    parser.add_argument("--article-root", type=Path, default=ROOT / "migration/intermediate/markdown-drafts/articles")
    parser.add_argument("--discussion-root", type=Path, default=ROOT / "migration/intermediate/markdown-drafts/discussions")
    parser.add_argument("--taxonomy-root", type=Path, default=ROOT / "migration/intermediate/markdown-drafts/taxonomies")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "migration/intermediate/relationships")
    parser.add_argument("--report", type=Path, default=ROOT / "migration/reports/build-relationship-record-generation.json")
    args = parser.parse_args()
    registry, uri_index = load_endpoint_registry(args.article_root, args.discussion_root, args.taxonomy_root)
    with args.ledger.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    records, exceptions, duplicates = build_relationship_records(rows, registry, uri_index)
    errors = validate_integrity(records, registry)
    forward, reverse, adjacency = build_indexes(records)
    counts = Counter(record["relationship_type"] for record in records)
    report = {
        "schema_version": 1,
        "source_commit": SOURCE_COMMIT,
        "source_build_commit": BUILD_COMMIT,
        "ledger_edge_count": len(rows),
        "relationship_record_count": len(records),
        "exception_count": len(exceptions),
        "duplicate_source_edge_count": len(duplicates),
        "relationship_counts": dict(sorted(counts.items())),
        "index_counts": {"forward_sources": len(forward), "reverse_targets": len(reverse), "adjacency_nodes": len(adjacency)},
        "endpoint_registry_count": len(registry),
        "endpoint_registry_type_counts": dict(sorted(Counter(item["type"] for item in registry.values()).items())),
        "integrity_errors": errors,
        "identity_boundary": "All endpoint IDs are Build-evidence provisional identities. No WordPress database primary keys or foreign keys are inferred.",
        "success": len(records) + len(exceptions) == len(rows) and not duplicates and not errors,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "provisional-relationship-records.jsonl").write_text(
        "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in records), encoding="utf-8")
    (args.output_dir / "relationship-exceptions.jsonl").write_text(
        "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in exceptions), encoding="utf-8")
    endpoint_registry = sorted(registry.values(), key=lambda item: item["id"])
    (args.output_dir / "endpoint-registry.json").write_text(json.dumps(endpoint_registry, ensure_ascii=False, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    for name, value in (("forward-index.json", forward), ("reverse-index.json", reverse), ("adjacency-index.json", adjacency)):
        (args.output_dir / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
