#!/usr/bin/env python3
"""Render provisional Markdown drafts from pinned Gatsby Build discussion IR."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any
from collections import defaultdict

SAFE_KEY = re.compile(r"[a-f0-9]{6}\Z")



def validate_thread_relationships(ir: dict[str, Any]) -> dict[str, Any]:
    entities = ir["entities"]
    entity_by_key = {}
    status_record_by_key = {}
    for entity in entities:
        key = str(entity["permalink_key"])
        if not SAFE_KEY.fullmatch(key):
            raise ValueError(f"unsafe permalink key: {key!r}")
        if key in entity_by_key:
            raise ValueError(f"duplicate permalink key: {key}")
        observation = next((item for item in entity["observations"] if item["projection"] == "status"), None)
        if observation is None:
            raise ValueError(f"missing full status projection for {key}")
        entity_by_key[key] = entity
        status_record_by_key[key] = observation["record"]

    observations = ir["relationship_observations"]
    root_by_status = {}
    root_evidence = defaultdict(list)
    for item in observations.get("status_page_root", []):
        key, root = str(item["status_key"]), str(item["root_key"])
        if key in root_by_status and root_by_status[key] != root:
            raise ValueError(f"conflicting thread roots for {key}")
        if key not in entity_by_key or root not in entity_by_key:
            raise ValueError(f"thread root references missing discussion entity: {key} -> {root}")
        root_by_status[key] = root
        root_evidence[key].append({"source_payload_path": item.get("source_payload_path")})
    if set(root_by_status) != set(entity_by_key):
        raise ValueError("missing status-page root observations")

    parent_by_child = {}
    parent_evidence = defaultdict(list)
    for item in observations.get("parent", []):
        child, parent = str(item["from"]), str(item["to"])
        if child not in entity_by_key or parent not in entity_by_key:
            raise ValueError(f"parent relationship references missing discussion entity: {child} -> {parent}")
        if child in parent_by_child and parent_by_child[child] != parent:
            raise ValueError(f"conflicting parent relationships for {child}")
        parent_by_child[child] = parent
        parent_evidence[child].append({"projection": item.get("projection"), "source_payload_path": item.get("source_payload_path")})

    children_by_parent = defaultdict(list)
    child_parent = {}
    child_position = {}
    for item in observations.get("all_comments_children", []):
        child, parent = str(item["pk"]), str(item["parent"])
        if child not in entity_by_key or parent not in entity_by_key:
            raise ValueError(f"allComments child references missing discussion entity: {child} -> {parent}")
        if child in child_position:
            raise ValueError(f"duplicate allComments child observation for {child}")
        if parent_by_child.get(child) != parent:
            raise ValueError(f"allComments parent disagrees with status parent for {child}")
        child_parent[child] = parent
        position = len(children_by_parent[parent])
        child_position[child] = position
        children_by_parent[parent].append({"permalink_key": child, "position": position, "source_payload_path": item.get("path")})
    if set(child_parent) != set(parent_by_child):
        raise ValueError("allComments child coverage does not match the unique parent relationship set")

    nested_keys = set()
    for item in observations.get("all_comments_nested_replies", []):
        child, parent = str(item["pk"]), str(item["parent"])
        if child not in child_parent or child_parent[child] != parent:
            raise ValueError(f"nested reply projection disagrees with child relationship: {child} -> {parent}")
        if child in nested_keys:
            raise ValueError(f"duplicate nested reply projection for {child}")
        nested_keys.add(child)

    commented_on = {}
    for item in observations.get("commented_on", []):
        child, target = str(item["from"]), str(item["to"])
        if child not in entity_by_key:
            raise ValueError(f"commented_on references missing discussion entity: {child}")
        if target != str(ir["summary"]["container_permalink_key"]) or item.get("target_uri") != ir["summary"]["container_uri"]:
            raise ValueError(f"discussion {child} has an unexpected commented_on target")
        if child in commented_on:
            raise ValueError(f"duplicate commented_on relationship for {child}")
        commented_on[child] = {"post_key": target, "post_uri": item["target_uri"]}
    if set(commented_on) != set(entity_by_key):
        raise ValueError("commented_on coverage does not match the discussion entities")

    for key, record in status_record_by_key.items():
        parent = record.get("prk")
        if parent != parent_by_child.get(key):
            raise ValueError(f"status parent field disagrees with relationship evidence for {key}")
        if bool(record.get("hasParent")) != bool(parent):
            raise ValueError(f"hasParent flag disagrees with parent key for {key}")
        root = root_by_status[key]
        if parent:
            if root_by_status.get(parent) != root or root == key:
                raise ValueError(f"parent and thread root disagree for {key}")
        elif root != key:
            raise ValueError(f"root topic must point to itself: {key}")

    visiting, visited = set(), set()
    def visit(key):
        if key in visiting:
            raise ValueError(f"discussion parent cycle detected at {key}")
        if key in visited:
            return
        visiting.add(key)
        parent = parent_by_child.get(key)
        if parent:
            visit(parent)
        visiting.remove(key)
        visited.add(key)
    for key in entity_by_key:
        visit(key)

    return {
        "entity_by_key": entity_by_key,
        "status_record_by_key": status_record_by_key,
        "root_by_status": root_by_status,
        "root_evidence": root_evidence,
        "parent_by_child": parent_by_child,
        "parent_evidence": parent_evidence,
        "children_by_parent": children_by_parent,
        "child_position": child_position,
        "nested_keys": nested_keys,
        "commented_on": commented_on,
    }


def build_thread_index(ir: dict[str, Any]) -> dict[str, Any]:
    validated = validate_thread_relationships(ir)
    entities = ir["entities"]
    roots_in_order = []
    for entity in entities:
        root = validated["root_by_status"][str(entity["permalink_key"])]
        if root not in roots_in_order:
            roots_in_order.append(root)

    def depth_for(key):
        depth, current, seen = 0, key, set()
        while current in validated["parent_by_child"]:
            if current in seen:
                raise ValueError(f"discussion parent cycle detected at {current}")
            seen.add(current)
            current = validated["parent_by_child"][current]
            depth += 1
        return depth

    entries = []
    for source_order, entity in enumerate(entities):
        key = str(entity["permalink_key"])
        record = validated["status_record_by_key"][key]
        author_node = (record.get("usr") or {}).get("node") or {}
        body = record.get("content")
        entries.append({
            "permalink_key": key,
            "source_entity_order": source_order,
            "parent_permalink_key": validated["parent_by_child"].get(key),
            "thread_root_permalink_key": validated["root_by_status"][key],
            "thread_depth": depth_for(key),
            "thread_position": validated["child_position"].get(key),
            "direct_children": validated["children_by_parent"].get(key, []),
            "commented_on": validated["commented_on"][key],
            "author_projection_status": "available" if author_node.get("fn") else "unavailable",
            "body_content_state": "string" if isinstance(body, str) else "unavailable",
            "body_characters": len(body) if isinstance(body, str) else 0,
            "date_projection": {"dt": record.get("dt"), "hm": record.get("hm"), "jalali_date": record.get("jd")},
            "parent_evidence": validated["parent_evidence"].get(key, []),
            "root_evidence": validated["root_evidence"].get(key, []),
            "nested_reply_projection_present": key in validated["nested_keys"],
            "observed_projections": [{"projection": item["projection"], "source_payload_path": item["source"]} for item in entity["observations"]],
        })

    root_records = []
    for root in roots_in_order:
        children = validated["children_by_parent"].get(root, [])
        nested = []
        for child in children:
            nested.extend(validated["children_by_parent"].get(child["permalink_key"], []))
        root_records.append({
            "root_permalink_key": root,
            "source_entity_order": next(i for i, entity in enumerate(entities) if str(entity["permalink_key"]) == root),
            "children": children,
            "nested_replies": nested,
            "empty_thread": not children,
        })

    summary = ir["summary"]
    return {
        "schema": "phdnews-discussion-thread-index/v1",
        "canonical_status": "provisional_build_projection",
        "source": {"repository": "p1458/phdnews", "source_commit": summary["source_commit"], "build_commit": summary["source_build_commit"]},
        "container": {
            "permalink_key": summary["container_permalink_key"],
            "uri": summary["container_uri"],
            "title": summary["container_title"],
            "content_state": "available" if summary["container_content_present"] else "unavailable",
            "comment_count": summary["container_comment_count"],
        },
        "summary": {
            "discussion_entries": len(entries),
            "thread_roots": len(root_records),
            "replies": sum(entry["thread_depth"] > 0 for entry in entries),
            "nested_replies": sum(entry["thread_depth"] > 1 for entry in entries),
            "empty_threads": sum(root["empty_thread"] for root in root_records),
            "commented_on_relationships": len(validated["commented_on"]),
        },
        "roots": root_records,
        "entries": entries,
        "identity_boundary": "Permalink keys are provisional Build identities; author names are projections only and are not identity joins.",
    }


def build_documents(ir: dict[str, Any]) -> dict[str, str]:
    """Return deterministic Markdown documents keyed by permalinkKey."""
    summary = ir["summary"]
    root_by_status = {
        str(item["status_key"]): str(item["root_key"])
        for item in ir["relationship_observations"]["status_page_root"]
    }
    documents: dict[str, str] = {}
    for entity in ir["entities"]:
        key = str(entity["permalink_key"])
        if not SAFE_KEY.fullmatch(key):
            raise ValueError(f"unsafe permalink key: {key!r}")
        if key in documents:
            raise ValueError(f"duplicate permalink key: {key}")
        observation = next(
            (item for item in entity["observations"] if item["projection"] == "status"),
            None,
        )
        if observation is None:
            raise ValueError(f"missing full status projection for {key}")
        record = dict(observation["record"])
        body = record.pop("content", None)
        if body is not None and not isinstance(body, str):
            raise ValueError(f"non-string content for {key}")
        context = root_by_status.get(key)
        metadata = {
            "schema": "phdnews-build-discussion-draft/v1",
            "record_type": "discussion_entry",
            "canonical_status": "provisional_build_projection",
            "field_disposition_status": "pending_database_reconciliation",
            "source": {
                "repository": "p1458/phdnews",
                "source_commit": summary["source_commit"],
                "build_commit": summary["source_build_commit"],
                "payload_path": observation["source"],
            },
            "identity": {
                "permalink_key": key,
                "comment_type": record.get("ct"),
            },
            "relationships": {
                "parent_permalink_key": record.get("prk"),
                "thread_root_permalink_key": context,
                "commented_on_post_key": "964e",
                "commented_on_post_uri": "/shared/964e/topics/",
            },
            "dates": {
                "date_projection_dt": record.get("dt"),
                "date_projection_hm": record.get("hm"),
                "jalali_date": record.get("jd"),
            },
            "content_format": "html",
            "content_state": "string" if isinstance(body, str) else "unavailable",
            "content_characters": len(body or ""),
            "raw_non_body_projection_json": record,
        }
        record_json = json.dumps(metadata, ensure_ascii=False, indent=2)
        indented = "\n".join("  " + line for line in record_json.splitlines())
        documents[key] = (
            "---\n"
            f"schema: {metadata['schema']}\n"
            f"record_type: {metadata['record_type']}\n"
            f"canonical_status: {metadata['canonical_status']}\n"
            f"field_disposition_status: {metadata['field_disposition_status']}\n"
            "record_json: |\n"
            f"{indented}\n"
            "---\n\n"
            f"{body or ''}"
        )
    return documents


def write_atomically(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ir", type=Path, default=Path("migration/intermediate/build-discussion-records.json"))
    parser.add_argument("--output", type=Path, default=Path("migration/intermediate/markdown-drafts/discussions"))
    parser.add_argument("--thread-index-output", type=Path, default=Path("migration/intermediate/relationships/discussion-thread-index.json"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    ir = json.loads(args.ir.read_text(encoding="utf-8"))
    thread_index = build_thread_index(ir)
    documents = build_documents(ir)
    mismatches = []
    for key, content in documents.items():
        path = args.output / f"{key}.md"
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                mismatches.append(str(path))
        else:
            write_atomically(path, content)
    if args.check:
        if not args.thread_index_output.is_file() or args.thread_index_output.read_text(encoding="utf-8") != json.dumps(thread_index, ensure_ascii=False, indent=2) + "\n":
            mismatches.append(str(args.thread_index_output))
        if mismatches:
            print("\n".join(mismatches), file=sys.stderr)
            return 1
        print(f"verified {len(documents)} discussion Markdown drafts")
    else:
        write_atomically(args.thread_index_output, json.dumps(thread_index, ensure_ascii=False, indent=2) + "\n")
        print("rendered discussion Markdown drafts and deterministic thread index")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
