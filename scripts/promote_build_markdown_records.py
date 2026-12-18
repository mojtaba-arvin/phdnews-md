#!/usr/bin/env python3
"""Promote pinned Build projections into a deterministic Markdown content database.

This generator creates repository-local stable IDs. It never claims that Build
permalink keys or JSON-LD person URIs are WordPress database primary keys.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"
BUILD_COMMIT = "31e75b2f20d89b7b19db34a005246ea83cd8fae3"
EXTRACTION_RUN = "phdnews-canonical-promotion-build-31e75b2f"
SPECIAL_CONTAINER_KEY = "964e"
SPECIAL_CONTAINER_ID = "source_record:wp-post-964e"


def json_bytes(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def markdown_document(record: dict, body: str = "") -> str:
    # JSON is a valid YAML 1.2 mapping and avoids serializer-dependent quoting.
    frontmatter = "---\n" + json.dumps(record, ensure_ascii=False, indent=2) + "\n---\n"
    return frontmatter + ("\n" + body if body else "")


def source_provenance(source_path: str | None, recorded_at: str = "2026-12-18T00:00:00Z") -> dict:
    return {key: value for key, value in {
        "origin": "legacy_migration",
        "recorded_at": recorded_at,
        "extraction_run": EXTRACTION_RUN,
        "source_repository": "p1458/phdnews",
        "source_commit": SOURCE_COMMIT,
        "source_build_commit": BUILD_COMMIT,
        "source_path": source_path,
        "extractor_version": "canonical-markdown-promoter/1",
        "mapping_rule_version": "build-to-canonical/1",
    }.items() if value is not None}


def source_id(namespace: str, value: str, locator: str | None = None) -> dict:
    result = {"source": "p1458/phdnews", "namespace": namespace, "value": value}
    if locator:
        result["locator"] = locator
    return result


def fnv1a64(value: str) -> str:
    state = 0xCBF29CE484222325
    for byte in value.encode("utf-8"):
        state ^= byte
        state = (state * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return f"{state:016x}"


def author_id_from_uri(uri: str) -> str:
    if not isinstance(uri, str) or not uri.startswith(("https://", "http://")):
        raise ValueError(f"JSON-LD author @id must be an absolute HTTP(S) URI: {uri!r}")
    return "author:jsonld-" + fnv1a64(uri)


def normalize_uri(value: str) -> str:
    parsed = urlsplit(value.strip())
    path = unicodedata.normalize("NFC", unquote(parsed.path or value.strip()))
    if not path.startswith("/"):
        path = "/" + path
    if path != "/" and not path.endswith("/"):
        path += "/"
    return path


def parse_frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: missing frontmatter opener")
    parts = re.split(r"(?m)^---[ \t]*$", text, maxsplit=2)
    if len(parts) != 3:
        raise ValueError(f"{path}: malformed frontmatter delimiters")
    value = yaml.safe_load(parts[1])
    if not isinstance(value, dict):
        raise ValueError(f"{path}: frontmatter must be a mapping")
    return value, parts[2].lstrip("\r\n")


def load_taxonomy(draft_root: Path) -> tuple[list[dict], dict[str, dict], dict[str, list[dict]]]:
    from validate_taxonomy_markdown_drafts import validate_documents

    paths = sorted(draft_root.rglob("*.md"))
    validation = validate_documents(paths)
    validation_ok = not (
        validation["document_errors"]
        or validation["duplicate_stable_ids"]
        or validation["duplicate_uri_locators"]
        or validation["unresolved_internal_references"]
        or validation["wrong_type_internal_references"]
    )
    if not validation_ok or len(paths) != 268 or validation["documents_parsed_and_schema_valid"] != 268:
        raise ValueError("taxonomy draft corpus must contain exactly 268 fully validated documents")
    records, by_id, uri_index = [], {}, defaultdict(list)
    for path in paths:
        draft, body = parse_frontmatter(path)
        kind = draft.get("type")
        if kind not in {"category", "tag"}:
            raise ValueError(f"{path}: unsupported canonical taxonomy type {kind!r}")
        record_id = draft.get("id")
        if not isinstance(record_id, str) or not record_id.startswith(kind + ":"):
            raise ValueError(f"{path}: taxonomy ID/type mismatch")
        if record_id in by_id:
            raise ValueError(f"duplicate taxonomy ID: {record_id}")
        uri = draft.get("uri_locator")
        legacy = dict(draft.get("legacy") or {})
        provenance = draft.get("provenance")
        if not isinstance(provenance, dict):
            raise ValueError(f"{path}: missing source provenance")
        record = {
            "id": record_id,
            "type": kind,
            "schema_version": 1,
            "name": draft["name"],
            "slug": draft.get("slug"),
            "description": draft.get("description"),
            "uri_locator": uri,
            "aliases": draft.get("aliases"),
            "parent_ids": draft.get("parent_ids"),
            "seo": {
                "title": (draft.get("seo") or {}).get("title"),
                "meta_description": (draft.get("seo") or {}).get("meta_description"),
                "schema_raw": (draft.get("seo") or {}).get("schema_raw"),
            },
            "source_ids": [source_id("build_uri_locator", uri, uri)] if uri else [],
            "identifiers": [{"scheme": "legacy_build_uri", "value": uri, "preferred": True}] if uri else [],
            "provenance": provenance,
            "legacy": legacy,
        }
        record = {key: value for key, value in record.items() if value is not None}
        records.append({"record": record, "body": body, "source_path": provenance.get("source_path")})
        by_id[record_id] = record
        for locator in [uri, *(draft.get("aliases") or [])]:
            if isinstance(locator, str) and locator.startswith("/"):
                uri_index[normalize_uri(locator)].append(record)
    duplicate_uris = {key: values for key, values in uri_index.items() if len({v["id"] for v in values}) > 1}
    if duplicate_uris:
        raise ValueError(f"ambiguous taxonomy URI locators: {len(duplicate_uris)}")
    return records, by_id, {key: values[0] for key, values in uri_index.items()}


def load_schema_registry(schema_dir: Path):
    schemas = {}
    resources = []
    for path in sorted(schema_dir.glob("*.schema.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        schemas[path.name] = schema
        resources.append((schema["$id"], Resource.from_contents(schema)))
    return schemas, Registry().with_resources(resources)


def validate_record(record: dict, schema: dict, registry: Registry, label: str) -> None:
    validator = Draft202012Validator(schema, registry=registry, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(record), key=lambda error: list(error.path))
    if errors:
        detail = "; ".join(f"{list(error.path)}: {error.message}" for error in errors[:5])
        raise ValueError(f"{label} failed schema validation: {detail}")


def jsonld_people(post: dict) -> list[dict]:
    raw = (((post.get("seo") or {}).get("sc") or {}).get("raw"))
    if not isinstance(raw, str) or not raw:
        return []
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return []
    graph = payload.get("@graph", []) if isinstance(payload, dict) else []
    people = []
    for node in graph if isinstance(graph, list) else []:
        node_type = node.get("@type") if isinstance(node, dict) else None
        is_person = node_type == "Person" or (isinstance(node_type, list) and "Person" in node_type)
        if is_person and isinstance(node.get("@id"), str):
            people.append({"uri": node["@id"], "name": node.get("name"), "same_as": node.get("sameAs", [])})
    return people


def jsonld_webpage(post: dict) -> dict:
    raw = (((post.get("seo") or {}).get("sc") or {}).get("raw"))
    if not isinstance(raw, str) or not raw:
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    graph = payload.get("@graph", []) if isinstance(payload, dict) else []
    for node in graph if isinstance(graph, list) else []:
        if isinstance(node, dict) and (node.get("@type") in {"WebPage", "Article", "NewsArticle"} or (isinstance(node.get("@type"), list) and set(node["@type"]) & {"WebPage", "Article", "NewsArticle"})):
            return node
    return {}


def canonical_seo(source: dict) -> dict:
    seo = source or {}
    result = {
        "title": seo.get("title"),
        "meta_description": seo.get("md"),
        "canonical_url": seo.get("ca"),
        "structured_data_raw": ((seo.get("sc") or {}).get("raw")),
    }
    for source_key, target_key in (("ot", "open_graph"), ("tt", "twitter")):
        if seo.get(source_key) is not None or seo.get("od" if source_key == "ot" else "td") is not None:
            result[target_key] = {
                "title": seo.get(source_key),
                "description": seo.get("od" if source_key == "ot" else "td"),
            }
    breadcrumbs = seo.get("bc")
    if isinstance(breadcrumbs, list):
        result["breadcrumbs"] = [
            {"label": item["text"], "url": item["url"]}
            for item in breadcrumbs if isinstance(item, dict) and isinstance(item.get("text"), str) and isinstance(item.get("url"), str)
        ]
    return {key: value for key, value in result.items() if value is not None}


def load_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def parse_json_list(value: str | None) -> list:
    if not value:
        return []
    try:
        result = json.loads(value)
        return result if isinstance(result, list) else []
    except json.JSONDecodeError:
        return []


def endpoint(endpoint_type: str, key: str, key_kind: str, relation: str,
             article_ids: dict, discussion_ids: dict, taxonomy_uri: dict) -> dict | None:
    if endpoint_type == "article" and relation == "commented_on" and key == SPECIAL_CONTAINER_KEY:
        return {"id": SPECIAL_CONTAINER_ID, "type": "source_record"}
    if endpoint_type == "article":
        return {"id": article_ids[key], "type": "article"} if key in article_ids else None
    if endpoint_type == "discussion_entry":
        return {"id": discussion_ids[key], "type": "discussion_entry"} if key in discussion_ids else None
    if endpoint_type in {"hashtag", "tag", "category"}:
        if key_kind != "uri_locator" and not key.startswith("/"):
            return None
        target = taxonomy_uri.get(normalize_uri(key))
        expected = "tag" if endpoint_type in {"hashtag", "tag"} else "category"
        return {"id": target["id"], "type": expected} if target and target["type"] == expected else None
    return None


def build_relationships(build_rows: list[dict], membership_rows: list[dict],
                        article_ids: dict, discussion_ids: dict, taxonomy_uri: dict):
    combined: dict[tuple[str, str, str], dict] = {}
    exceptions = []

    def add(row: dict, ledger_name: str):
        from_type, from_key = row.get("from_type", ""), row.get("from_key", "")
        relation = row.get("relation", "")
        to_type, to_key = row.get("to_type", ""), row.get("to_key", "")
        from_ep = endpoint(from_type, from_key, "build_key", relation, article_ids, discussion_ids, taxonomy_uri)
        to_ep = endpoint(to_type, to_key, row.get("to_key_kind", ""), relation, article_ids, discussion_ids, taxonomy_uri)
        paths = parse_json_list(row.get("source_payload_paths_json"))
        evidence = parse_json_list(row.get("evidence_paths_json"))
        if row.get("evidence_path"):
            evidence.append(row["evidence_path"])
        if not from_ep or not to_ep:
            exceptions.append({
                "disposition": "unresolved",
                "reason": "one or both source endpoints cannot be resolved to a canonical record",
                "source_edge": [from_type, from_key, relation, to_type, to_key],
                "source_payload_paths": paths,
                "evidence_paths": evidence,
                "ledger": ledger_name,
                "observations": int(row.get("observations") or 0),
            })
            return
        signature = (from_ep["id"], relation, to_ep["id"])
        item = combined.setdefault(signature, {
            "from": from_ep, "to": to_ep, "relation": relation,
            "observation_counts": {}, "source_payload_paths": [], "evidence_paths": [],
            "source_edge_keys": [],
        })
        item["observation_counts"][ledger_name] = max(
            item["observation_counts"].get(ledger_name, 0), int(row.get("observations") or 0))
        item["source_payload_paths"] = sorted(set(item["source_payload_paths"] + paths))
        item["evidence_paths"] = sorted(set(item["evidence_paths"] + evidence))
        item["source_edge_keys"].append([from_type, from_key, relation, to_type, to_key])

    for row in build_rows:
        add(row, "build_relationship_ledger")
    for row in membership_rows:
        add(row, "taxonomy_membership_ledger")

    records = []
    for signature, item in sorted(combined.items()):
        record_id = "relationship:" + hashlib.sha256(
            json.dumps(signature, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:24]
        record = {
            "id": record_id,
            "type": "relationship",
            "schema_version": 1,
            "relationship_type": item["relation"],
            "from": item["from"],
            "to": item["to"],
            "role": item["relation"],
            "provenance": source_provenance(item["source_payload_paths"][0] if item["source_payload_paths"] else None),
            "relationship_metadata": {
                "observation_counts_by_ledger": item["observation_counts"],
                "source_payload_paths": item["source_payload_paths"],
                "evidence_paths": item["evidence_paths"],
                "source_edge_keys": item["source_edge_keys"],
                "source_identity_basis": "repository-local ID derived from pinned Build key or taxonomy URI",
                "database_foreign_key_status": "unverified_without_legacy_database_snapshot",
            },
        }
        records.append(record)
    return records, exceptions


def build_taxonomy_membership_indexes(relationships: list[dict]) -> tuple[dict, dict]:
    # The membership ledger contains both article taxonomy and discussion topic/reply
    # associations. Keep all four typed membership relations in both directions.
    membership_types = {"has_article", "tag_reference", "has_topic", "has_reply"}
    forward, reverse = defaultdict(set), defaultdict(set)
    for relationship in relationships:
        if relationship["relationship_type"] not in membership_types:
            continue
        source_id = relationship["from"]["id"]
        target_id = relationship["to"]["id"]
        forward[source_id].add(target_id)
        reverse[target_id].add(source_id)
    return (
        {key: sorted(value) for key, value in sorted(forward.items())},
        {key: sorted(value) for key, value in sorted(reverse.items())},
    )


def promote(input_dir: Path, taxonomy_root: Path, output_root: Path) -> tuple[dict[str, str], dict]:
    taxonomy, taxonomy_by_id, taxonomy_uri = load_taxonomy(taxonomy_root)
    article_ir = json.loads((input_dir / "build-article-records.json").read_text(encoding="utf-8"))
    discussion_ir = json.loads((input_dir / "build-discussion-records.json").read_text(encoding="utf-8"))
    if article_ir.get("records_count") != 33 or len(article_ir.get("records", [])) != 33:
        raise ValueError("expected exactly 33 pinned article records")
    if len(discussion_ir.get("entities", [])) != 45:
        raise ValueError("expected exactly 45 pinned discussion entries")

    files: dict[str, str] = {}
    schemas, schema_registry = load_schema_registry(ROOT / "schemas/phdnews")
    records_by_id: dict[str, dict] = {}
    article_ids, discussion_ids = {}, {}
    authors_by_uri: dict[str, dict] = {}
    author_ids_by_id: dict[str, str] = {}
    article_tag_ids: dict[str, set[str]] = defaultdict(set)
    article_category_ids: dict[str, set[str]] = defaultdict(set)
    author_exceptions = []

    for item in taxonomy:
        record = item["record"]
        validate_record(record, schemas["taxonomy-term-v1.schema.json"], schema_registry, record["id"])
        suffix = record["id"].split(":", 1)[1]
        folder = "categories" if record["type"] == "category" else "tags"
        path = f"content/taxonomies/{folder}/{suffix}.md"
        files[path] = markdown_document(record, item["body"])
        records_by_id[record["id"]] = record

    for source in article_ir["records"]:
        post = source.get("post") or {}
        key = str(source.get("permalink_key") or "")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", key):
            raise ValueError(f"unsafe article permalink key: {key!r}")
        record_id = "article:" + key
        if record_id in records_by_id:
            raise ValueError(f"duplicate canonical ID: {record_id}")
        article_ids[key] = record_id
        people = jsonld_people(post)
        person_ids = []
        for person in people:
            uri, name = person["uri"], person.get("name")
            if not isinstance(name, str) or not name.strip():
                author_exceptions.append({"source_path": source.get("source_payload_path"), "author_uri": uri,
                                          "disposition": "unavailable", "reason": "JSON-LD Person has no usable name"})
                continue
            author_id = author_id_from_uri(uri)
            prior_uri = author_ids_by_id.get(author_id)
            if prior_uri is not None and prior_uri != uri:
                raise ValueError(f"author stable-ID collision between {prior_uri!r} and {uri!r}")
            author_ids_by_id[author_id] = uri
            existing = authors_by_uri.get(uri)
            if existing and existing["display_name"] != name:
                raise ValueError(f"conflicting names for the same JSON-LD author URI: {uri}")
            if not existing:
                same_as = person.get("same_as", [])
                if not isinstance(same_as, list):
                    same_as = [same_as]
                links = [{"url": value} for value in same_as
                         if isinstance(value, str) and value.startswith(("https://", "http://", "mailto:"))]
                author = {
                    "id": author_id,
                    "type": "author",
                    "schema_version": 1,
                    "display_name": name,
                    "external_links": links,
                    "identity_status": "source_id_verified",
                    "source_ids": [source_id("schema_org_person_uri", uri, uri)],
                    "identifiers": [{"scheme": "schema_org_person_uri", "value": uri, "preferred": True}],
                    "provenance": source_provenance(source.get("source_payload_path")),
                    "legacy": {
                        "wordpress_user_identity_status": "unresolved",
                        "identity_basis": "explicit JSON-LD Person @id; not a WordPress database ID",
                        "graphql_author_projection": (post.get("usr") or {}),
                        "observed_same_as": same_as,
                    },
                }
                authors_by_uri[uri] = author
            person_ids.append(author_id)

        tags = []
        tag_nodes = ((post.get("tags") or {}).get("nodes") or [])
        for node in tag_nodes if isinstance(tag_nodes, list) else []:
            uri = node.get("uri") if isinstance(node, dict) else None
            target = taxonomy_uri.get(normalize_uri(uri)) if isinstance(uri, str) else None
            if target and target["type"] == "tag":
                tags.append(target["id"])
            elif isinstance(uri, str):
                author_exceptions.append({"source_path": source.get("source_payload_path"), "field_path": "post.tags.nodes[].uri",
                                          "locator": uri, "disposition": "unresolved", "reason": "tag URI has no unique canonical taxonomy record"})
        webpage = jsonld_webpage(post)
        seo = canonical_seo(post.get("seo") or {})
        record = {
            "id": record_id,
            "type": "article",
            "schema_version": 1,
            "title": post.get("title") or source.get("title") or key,
            "slug": source.get("slug"),
            "route": source.get("uri"),
            "body_format": "legacy_html",
            "author_ids": sorted(set(person_ids)),
            "tag_ids": sorted(set(tags)),
            "seo": seo,
            "provenance": source_provenance(source.get("source_payload_path")),
            "source_ids": [source_id("gatsby_permalink_key", key, source.get("uri"))],
            "identifiers": [{"scheme": "gatsby_permalink_key", "value": key, "preferred": True}],
            "legacy": {
                "identity_basis": "pinned Build permalinkKey; not a WordPress database primary key",
                "gatsby_context_id": (source.get("page_context") or {}).get("id"),
                "date_projections": {field: post.get(field) for field in ("dt", "ud", "hm", "jd")},
                "comment_count": post.get("cc"),
                "body_content_state": "string" if isinstance(post.get("content"), str) else "unavailable",
                "body_characters": len(post.get("content") or "") if isinstance(post.get("content"), str) else 0,
                "raw_non_body_projection": {field: value for field, value in post.items() if field != "content"},
                "jsonld_date_published": webpage.get("datePublished"),
                "jsonld_date_modified": webpage.get("dateModified"),
            },
        }
        for field, value in (("published_at", webpage.get("datePublished")), ("modified_at", webpage.get("dateModified"))):
            if isinstance(value, str):
                record[field] = value
        record = {key_name: value for key_name, value in record.items() if value is not None}
        validate_record(record, schemas["article-v1.schema.json"], schema_registry, record_id)
        files[f"content/articles/{key}.md"] = markdown_document(record, post.get("content") or "")
        records_by_id[record_id] = record

    for author in authors_by_uri.values():
        validate_record(author, schemas["author-v1.schema.json"], schema_registry, author["id"])
        suffix = author["id"].split(":", 1)[1]
        files[f"content/authors/{suffix}.md"] = markdown_document(author)
        records_by_id[author["id"]] = author

    roots = {}
    for item in discussion_ir.get("relationship_observations", {}).get("status_page_root", []):
        roots[str(item["status_key"])] = str(item["root_key"])
    for entity in discussion_ir["entities"]:
        key = str(entity["permalink_key"])
        record_id = "discussion_entry:" + key
        if key in discussion_ids:
            raise ValueError(f"duplicate discussion permalink key: {key}")
        discussion_ids[key] = record_id
    if set(roots) != set(discussion_ids):
        raise ValueError("discussion root projection coverage does not match the 45 canonical discussion entries")
    if len(roots) != 45 or discussion_ir["summary"].get("root_topic_count") != 31 or discussion_ir["summary"].get("reply_count") != 14:
        raise ValueError("pinned discussion corpus must contain 31 roots and 14 replies")
    for entity in discussion_ir["entities"]:
        key = str(entity["permalink_key"])
        record_id = discussion_ids[key]
        status = next((item for item in entity["observations"] if item.get("projection") == "status"), None)
        if not status:
            raise ValueError(f"discussion {key} has no full status projection")
        source_record = status["record"]
        parent_key = source_record.get("prk")
        root_key = roots.get(key)
        if parent_key and str(parent_key) not in discussion_ids:
            raise ValueError(f"discussion {key} has an unresolved parent key {parent_key}")
        if root_key not in discussion_ids:
            raise ValueError(f"discussion {key} has an unresolved thread root {root_key}")
        if bool(source_record.get("hasParent")) != bool(parent_key):
            raise ValueError(f"discussion {key} has inconsistent hasParent and parent key")
        if parent_key and (roots.get(str(parent_key)) != root_key or root_key == key):
            raise ValueError(f"discussion {key} has inconsistent parent/thread-root evidence")
        if not parent_key and root_key != key:
            raise ValueError(f"root discussion {key} must point to itself")
        author_node = ((source_record.get("usr") or {}).get("node") or {})
        display_name = author_node.get("fn")
        author = {
            "author_id": None,
            "identity_status": "unresolved" if isinstance(display_name, str) and display_name.strip() else "not_exposed",
            "display_name": display_name,
        }
        record = {
            "id": record_id,
            "type": "discussion_entry",
            "schema_version": 1,
            "permalink_key": key,
            "comment_type": source_record.get("ct"),
            "body_format": "legacy_html",
            "parent_id": discussion_ids.get(str(parent_key)) if parent_key else None,
            "parent_permalink_key": parent_key,
            "thread_root_id": discussion_ids.get(roots.get(key, key)),
            "commented_on_id": SPECIAL_CONTAINER_ID,
            "has_parent": source_record.get("hasParent"),
            "reply_count": source_record.get("rc"),
            "comment_count": source_record.get("cc"),
            "moderation_status": "unknown",
            "author": author,
            "provenance": source_provenance(status.get("source")),
            "source_ids": [source_id("build_permalink_key", key, status.get("source"))],
            "identifiers": [{"scheme": "build_permalink_key", "value": key, "preferred": True}],
            "legacy": {
                "identity_basis": "pinned Build permalinkKey; not a WordPress comment database ID",
                "date_projections": {field: source_record.get(field) for field in ("dt", "hm", "jd")},
                "profile_projection": source_record.get("pf"),
                "raw_non_body_projection": {field: value for field, value in source_record.items() if field != "content"},
                "content_state": "available" if isinstance(source_record.get("content"), str) else "unavailable",
                "source_observations": entity.get("source_payload_paths", []),
            },
        }
        record = {key_name: value for key_name, value in record.items() if value is not None}
        validate_record(record, schemas["discussion-entry-v1.schema.json"], schema_registry, record_id)
        files[f"content/discussions/{key}.md"] = markdown_document(record, source_record.get("content") or "")
        records_by_id[record_id] = record

    container = {
        "id": SPECIAL_CONTAINER_ID,
        "type": "source_record",
        "schema_version": 1,
        "title": discussion_ir["summary"].get("container_title") or "Discussion container",
        "role": "discussion_container",
        "uri_locator": discussion_ir["summary"].get("container_uri"),
        "content_state": "unavailable_in_pinned_build",
        "comment_count": discussion_ir["summary"].get("container_comment_count"),
        "provenance": source_provenance("gatsby-site/src/templates/status.js"),
        "source_ids": [source_id("build_permalink_key", SPECIAL_CONTAINER_KEY, discussion_ir["summary"].get("container_uri"))],
        "legacy": {
            "identity_basis": "Build-visible special post key; not a verified WordPress database ID",
            "body": None,
            "body_unavailable_reason": "The pinned Build omitted the special topics post body.",
        },
    }
    validate_record(container, schemas["source-record-v1.schema.json"], schema_registry, SPECIAL_CONTAINER_ID)
    files["content/documents/wp-post-964e.md"] = markdown_document(container)
    records_by_id[SPECIAL_CONTAINER_ID] = container

    build_rows = load_csv(ROOT / "migration/mappings/build-evidence-relationship-ledger.deduplicated.csv")
    membership_rows = load_csv(ROOT / "migration/mappings/build-taxonomy-membership-ledger.csv")
    if len(build_rows) != 467 or len(membership_rows) != 691:
        raise ValueError(f"pinned relationship ledger counts changed: Build={len(build_rows)}, taxonomy-membership={len(membership_rows)}")
    relationships, relationship_exceptions = build_relationships(
        build_rows, membership_rows, article_ids, discussion_ids, taxonomy_uri)

    for relationship in relationships:
        validate_record(relationship, schemas["relationship-v1.schema.json"], schema_registry, relationship["id"])
        suffix = relationship["id"].split(":", 1)[1]
        files[f"relationships/content/{suffix}.md"] = markdown_document(relationship)
        records_by_id[relationship["id"]] = relationship
        source, target = relationship["from"], relationship["to"]
        if relationship["relationship_type"] == "has_article" and source["type"] == "category" and target["type"] == "article":
            article_category_ids[target["id"]].add(source["id"])
        if relationship["relationship_type"] == "tag_reference" and target["type"] == "tag":
            if source["type"] == "article":
                article_tag_ids[source["id"]].add(target["id"])

    # Rebuild article taxonomy fields from the authoritative typed edge set.
    for source in article_ir["records"]:
        article_id = article_ids[str(source["permalink_key"])]
        record = records_by_id[article_id]
        record["category_ids"] = sorted(article_category_ids[article_id])
        record["tag_ids"] = sorted(set(record.get("tag_ids", [])) | article_tag_ids[article_id])
        validate_record(record, schemas["article-v1.schema.json"], schema_registry, article_id)
        files[f"content/articles/{source['permalink_key']}.md"] = markdown_document(record, source["post"].get("content") or "")

    # Check every typed reference against the complete canonical ID/type registry.
    type_by_id = {record_id: record["type"] for record_id, record in records_by_id.items()}
    reference_errors = []
    for record_id, record in records_by_id.items():
        if record["type"] == "article":
            for target_id in record.get("author_ids", []):
                if type_by_id.get(target_id) != "author":
                    reference_errors.append(f"{record_id}: missing/wrong author reference {target_id}")
            for field, expected in (("tag_ids", "tag"), ("category_ids", "category")):
                for target_id in record.get(field, []):
                    if type_by_id.get(target_id) != expected:
                        reference_errors.append(f"{record_id}: missing/wrong {field} reference {target_id}")
        elif record["type"] in {"category", "tag", "topic"}:
            for target_id in record.get("parent_ids", []):
                expected = target_id.split(":", 1)[0]
                if type_by_id.get(target_id) != expected or expected not in {"category", "tag", "topic"}:
                    reference_errors.append(f"{record_id}: missing/wrong taxonomy parent reference {target_id}")
        elif record["type"] == "discussion_entry":
            for field, expected in (("parent_id", "discussion_entry"), ("thread_root_id", "discussion_entry"),
                                    ("commented_on_id", "source_record")):
                target_id = record.get(field)
                if target_id and type_by_id.get(target_id) != expected:
                    reference_errors.append(f"{record_id}: missing/wrong {field} reference {target_id}")
    for relationship in relationships:
        for side in ("from", "to"):
            target = relationship[side]
            if type_by_id.get(target["id"]) != target["type"]:
                reference_errors.append(f"{relationship['id']}: dangling/wrong-type {side} endpoint {target}")
    from generate_build_relationship_records import validate_integrity as validate_relationship_integrity
    endpoint_registry = {(record["type"], record_id): record for record_id, record in records_by_id.items()}
    reference_errors.extend(validate_relationship_integrity(relationships, endpoint_registry))
    if reference_errors:
        raise ValueError("canonical referential-integrity failures: " + "; ".join(reference_errors[:20]))

    forward, reverse, adjacency = defaultdict(list), defaultdict(list), defaultdict(lambda: {"outgoing": [], "incoming": []})
    for relationship in relationships:
        rid = relationship["id"]
        source_id_value, target_id_value = relationship["from"]["id"], relationship["to"]["id"]
        forward[source_id_value].append(rid)
        reverse[target_id_value].append(rid)
        adjacency[source_id_value]["outgoing"].append(rid)
        adjacency[target_id_value]["incoming"].append(rid)
    forward = {key: sorted(value) for key, value in sorted(forward.items())}
    reverse = {key: sorted(value) for key, value in sorted(reverse.items())}
    adjacency = {key: {"outgoing": sorted(value["outgoing"]), "incoming": sorted(value["incoming"])}
                 for key, value in sorted(adjacency.items())}

    taxonomy_forward, taxonomy_reverse = build_taxonomy_membership_indexes(relationships)
    files["generated/relationships/forward-index.json"] = json_bytes(forward)
    files["generated/relationships/reverse-index.json"] = json_bytes(reverse)
    files["generated/relationships/adjacency-index.json"] = json_bytes(adjacency)
    files["generated/relationships/taxonomy-membership-by-source.json"] = json_bytes(taxonomy_forward)
    files["generated/relationships/taxonomy-membership-by-target.json"] = json_bytes(taxonomy_reverse)

    author_field_rows = load_csv(ROOT / "migration/mappings/author-relationship-build-field-map.csv")
    author_candidates = [row for row in author_field_rows if row.get("canonical_entity") == "author_projection"]
    files["migration/reports/author-identity-candidates.jsonl"] = "".join(
        json.dumps({**row, "identity_status": "unresolved_no_stable_wordpress_user_id_in_selected_projection"},
                   ensure_ascii=False, sort_keys=True) + "\n" for row in author_candidates)
    exceptions = relationship_exceptions + author_exceptions
    files["migration/reports/canonical-database-exceptions.jsonl"] = "".join(
        json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in exceptions)
    digests = {path: hashlib.sha256(content.encode("utf-8")).hexdigest() for path, content in sorted(files.items())}
    relationship_counts = dict(sorted(Counter(item["relationship_type"] for item in relationships).items()))
    report = {
        "schema_version": 1,
        "source": {"repository": "p1458/phdnews", "source_commit": SOURCE_COMMIT, "build_commit": BUILD_COMMIT},
        "taxonomy": {"canonical_records": len(taxonomy), "categories": sum(x["record"]["type"] == "category" for x in taxonomy),
                     "tags": sum(x["record"]["type"] == "tag" for x in taxonomy)},
        "articles": {"canonical_records": len(article_ids)},
        "authors": {"canonical_records": len(authors_by_uri), "identity_basis": "explicit JSON-LD Person @id",
                    "wordpress_database_ids_verified": 0, "unresolved_graphql_author_projections": len(author_candidates), "author_candidate_field_rows": len(author_candidates)},
        "discussions": {"canonical_records": len(discussion_ids), "roots": discussion_ir["summary"]["root_topic_count"],
                        "replies": discussion_ir["summary"]["reply_count"], "container_record": 1,
                        "author_ids_linked_by_name": 0},
        "relationships": {"build_ledger_rows": len(build_rows), "membership_ledger_rows": len(membership_rows),
                          "canonical_unique_edges": len(relationships), "relationship_type_counts": relationship_counts,
                          "exceptions": len(relationship_exceptions),
                          "forward_sources": len(forward), "reverse_targets": len(reverse), "adjacency_nodes": len(adjacency)},
        "integrity": {"reference_errors": len(reference_errors), "relationship_endpoint_exceptions": len(relationship_exceptions),
                      "schema_validated_records": len(records_by_id),
                      "canonical_record_count": len(records_by_id),
                      "success": not reference_errors and not relationship_exceptions},
        "outputs": {"file_count": len(files) + 1, "sha256": digests},
        "identity_boundary": "Repository-local IDs are deterministic migration identities. No WordPress database IDs or foreign keys are inferred.",
        "renderer_scope": "website renderer is not part of this database build",
    }
    files["migration/reports/canonical-database-promotion.json"] = json_bytes(report)
    return files, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "migration/intermediate")
    parser.add_argument("--taxonomy-root", type=Path, default=ROOT / "migration/intermediate/markdown-drafts/taxonomies")
    parser.add_argument("--output-root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files, report = promote(args.input_dir, args.taxonomy_root, args.output_root)
    if not report["integrity"]["success"]:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1
    mismatches = []
    for relative, content in files.items():
        target = args.output_root / relative
        if args.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                mismatches.append(relative)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
    if args.check and mismatches:
        print(json.dumps({"success": False, "mismatches": mismatches}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["integrity"]["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
