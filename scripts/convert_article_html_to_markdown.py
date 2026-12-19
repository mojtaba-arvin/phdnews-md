#!/usr/bin/env python3
"""Stage clean Markdown article records from the extracted legacy HTML records."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from urllib.parse import quote, urlsplit
from collections import Counter
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.convert_taxonomy_html_descriptions import (  # noqa: E402
    SOURCE_BUILD_COMMIT,
    SOURCE_COMMIT,
    SOURCE_REPOSITORY,
    LinkResolver,
    build_media_map,
    build_route_map,
    canonical_taxonomy_id,
    convert_html_description,
    load_csv,
    load_media_records,
    normalize_media_url,
    normalize_route,
)

ARTICLE_CONVERTER_VERSION = "article-html-to-markdown/0.2.0"
ARTICLE_MAPPING_RULE_VERSION = "article-canonicalization/2"
RECORDED_AT = "2026-12-18T00:00:00Z"
EXTRACTION_RUN = "phdnews-article-clean-db-20261218-batch-001"


def read_frontmatter(path: Path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n([\s\S]*?)\n---(?:\n|$)", text)
    if not match:
        raise ValueError(f"invalid JSON/YAML frontmatter: {path}")
    return json.loads(match.group(1)), text[match.end():].lstrip("\n")


def serialize_record(record: dict, body: str = "") -> str:
    frontmatter = yaml.safe_dump(
        record,
        allow_unicode=True,
        sort_keys=False,
        width=1000,
        default_flow_style=False,
    )
    if body:
        return "---\n" + frontmatter + "---\n\n" + body.rstrip() + "\n"
    return "---\n" + frontmatter + "---\n"


def source_relative_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def build_category_id_map(category_files: list[Path]) -> dict:
    mapping = {}
    for path in sorted(category_files):
        record, _body = read_frontmatter(path)
        old_id = record.get("id")
        uri = record.get("uri_locator")
        if not old_id or not uri:
            raise ValueError(f"category record lacks id or uri_locator: {path}")
        new_id = canonical_taxonomy_id({"term_type": "category", "term_uri": uri})
        if old_id in mapping and mapping[old_id] != new_id:
            raise ValueError(f"category ID maps to multiple canonical IDs: {old_id}")
        mapping[old_id] = new_id
    return mapping


def build_tag_id_map(tag_files: list[Path]) -> dict:
    mapping = {}
    for path in sorted(tag_files):
        front, _body = read_frontmatter(path)
        old_id = front.get("id")
        uri = front.get("uri_locator")
        if not isinstance(old_id, str) or not old_id.startswith("tag:") or not uri:
            raise ValueError(f"tag record lacks a stable tag ID or uri_locator: {path}")
        new_id = canonical_taxonomy_id({"term_type": "hashtag", "term_uri": uri})
        if old_id in mapping and mapping[old_id] != new_id:
            raise ValueError(f"extracted tag ID maps to multiple canonical IDs: {old_id}")
        mapping[old_id] = new_id
    return mapping


def build_author_id_map(author_fronts: list[dict]) -> dict:
    mapping = {}
    for front in author_fronts:
        canonical_id = front.get("id", "")
        if not canonical_id.startswith("author:"):
            raise ValueError(f"unexpected author identity: {canonical_id!r}")
        mapping[canonical_id] = canonical_id
        for source_id in front.get("source_ids", []):
            if source_id.get("namespace") != "schema_org_person_uri":
                continue
            value = str(source_id.get("value", ""))
            match = re.search(r"/person/([0-9a-f]{32})$", value)
            if not match:
                continue
            legacy_alias = "author:jsonld-" + match.group(1)
            if legacy_alias in mapping and mapping[legacy_alias] != canonical_id:
                raise ValueError(
                    f"author source URI maps to multiple canonical records: {legacy_alias}"
                )
            mapping[legacy_alias] = canonical_id
    return mapping


def map_relationship_ids(values: list[str], mapping: dict, owner: str, kind: str) -> list[str]:
    result = []
    for value in values:
        if value not in mapping:
            raise ValueError(f"unmapped {kind} reference {value!r} in {owner}")
        canonical = mapping[value]
        if canonical not in result:
            result.append(canonical)
    return result


def extract_dates(front: dict) -> dict:
    raw = (
        front.get("legacy", {})
        .get("raw_non_body_projection", {})
        .get("seo", {})
        .get("sc", {})
        .get("raw")
    )
    if not raw:
        return {}
    try:
        structured = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, json.JSONDecodeError):
        return {}
    graph = structured.get("@graph", []) if isinstance(structured, dict) else []
    dates = {}
    for node in graph:
        if not isinstance(node, dict):
            continue
        if node.get("@type") in {"WebPage", "Article", "NewsArticle"}:
            if node.get("datePublished") and "published_at" not in dates:
                dates["published_at"] = node["datePublished"]
            if node.get("dateModified") and "modified_at" not in dates:
                dates["modified_at"] = node["dateModified"]
    return dates



def neutralize_unmapped_remote_images(markdown: str) -> str:
    """Keep unresolved remote image URLs as links, never automatic embeds."""
    linked_image = re.compile(
        r"\[!\[([^\]\n]*)\]\((https?://[^)\s]+)\)\]\((https?://[^)\s]+)\)"
    )
    markdown = linked_image.sub(
        lambda match: f"[{match.group(1)}]({match.group(3)}) ([image source]({match.group(2)}))",
        markdown,
    )
    remote_image = re.compile(r"!\[([^\]\n]*)\]\((https?://[^)\s]+)\)")
    return remote_image.sub(lambda match: f"[{match.group(1)}]({match.group(2)})", markdown)


def media_id_for_url(value: str, media_urls: dict):
    if not isinstance(value, str) or not value:
        return None
    return media_urls.get(normalize_media_url(value))


def normalize_seo_url(value: str):
    if not isinstance(value, str) or not value.strip():
        return None
    value = value.strip()
    parsed = urlsplit(value)
    if parsed.scheme and parsed.scheme.lower() not in {"http", "https"}:
        return None
    if parsed.scheme and not parsed.netloc:
        return None
    return quote(value, safe=":/?#[]@!$&'()*+,;=%")


def validate_schema_org_graph(raw: str) -> list[str]:
    try:
        payload = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return [f"invalid JSON: {exc}"]
    schema_path = ROOT / "schemas/phdnews/schema-org-jsonld-graph-v1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [
        f"{error.message} at {list(error.absolute_path)}"
        for error in sorted(
            validator.iter_errors(payload),
            key=lambda item: (str(list(item.absolute_path)), item.message),
        )
    ]
    if errors:
        return errors
    graph = payload["@graph"]
    identifiers = [node["@id"] for node in graph]
    if len(identifiers) != len(set(identifiers)):
        errors.append("duplicate @id values in @graph")
    return errors

def build_seo(front: dict, media_urls: dict, owner: str):
    source = front.get("seo", {}) or {}
    legacy = (front.get("legacy", {}) or {}).get("raw_non_body_projection", {}) or {}
    legacy_seo = legacy.get("seo", {}) or {}
    seo = {}
    exceptions = []

    for target, keys in (
        ("title", ("title",)),
        ("meta_description", ("meta_description", "md")),
        ("canonical_url", ("canonical_url", "ca")),
    ):
        value = next((source.get(key) for key in keys if source.get(key) is not None), None)
        if value is None:
            value = next((legacy_seo.get(key) for key in keys if legacy_seo.get(key) is not None), None)
        if isinstance(value, str) and value.strip():
            if target == "canonical_url":
                normalized = normalize_seo_url(value)
                if normalized is None:
                    exceptions.append({
                        "kind": "invalid_canonical_url", "owner": owner,
                        "field": target, "value": value,
                    })
                else:
                    seo[target] = normalized
            else:
                seo[target] = value

    for target, title_alias, description_alias, image_alias in (
        ("open_graph", "ot", "od", "oi"),
        ("twitter", "tt", "td", "ti"),
    ):
        nested = source.get(target) if isinstance(source.get(target), dict) else {}
        legacy_image = legacy_seo.get(image_alias)
        title = nested.get("title") or source.get(title_alias) or legacy_seo.get(title_alias)
        description = nested.get("description") or source.get(description_alias) or legacy_seo.get(description_alias)
        image = (
            nested.get("image_id") or nested.get("image_url") or nested.get("image")
            or source.get(image_alias) or legacy_image
        )
        projection = {}
        if isinstance(title, str) and title.strip():
            projection["title"] = title
        if isinstance(description, str) and description.strip():
            projection["description"] = description
        image_url = None
        image_id = None
        if isinstance(image, dict):
            image_id = image.get("image_id")
            image_url = image.get("url") or image.get("source_url") or image.get("su")
        elif isinstance(image, str):
            if image.startswith("media_asset:"):
                image_id = image
            else:
                image_url = image
        if isinstance(image_id, str) and image_id.startswith("media_asset:"):
            projection["image_id"] = image_id
        elif isinstance(image_url, str) and image_url.strip():
            media_id = media_id_for_url(image_url, media_urls)
            if media_id:
                projection["image_id"] = "media_asset:" + media_id
            else:
                exceptions.append({
                    "kind": "unmapped_seo_media_reference",
                    "owner": owner,
                    "value": image_url,
                    "field": target + ".image_id",
                })
        if projection:
            seo[target] = projection

    raw = source.get("structured_data_raw")
    if raw is None:
        raw = ((source.get("sc") or {}).get("raw")
               or (legacy_seo.get("sc") or {}).get("raw"))
    if isinstance(raw, str) and raw.strip():
        graph_errors = validate_schema_org_graph(raw)
        if graph_errors:
            exceptions.append({
                "kind": "invalid_schema_org_graph",
                "owner": owner,
                "field": "structured_data_raw",
                "reasons": graph_errors,
            })
        else:
            seo["structured_data_raw"] = raw

    breadcrumbs = source.get("breadcrumbs")
    if breadcrumbs is None:
        breadcrumbs = source.get("bc") or legacy_seo.get("bc")
    if isinstance(breadcrumbs, list):
        normalized_breadcrumbs = []
        for index, item in enumerate(breadcrumbs):
            if not isinstance(item, dict):
                exceptions.append({
                    "kind": "invalid_breadcrumb",
                    "owner": owner,
                    "field": f"breadcrumbs[{index}]",
                })
                continue
            label = item.get("label") or item.get("text")
            url = item.get("url")
            if isinstance(label, str) and label.strip() and isinstance(url, str) and url.strip():
                normalized_breadcrumbs.append({"label": label, "url": url})
            else:
                exceptions.append({
                    "kind": "invalid_breadcrumb",
                    "owner": owner,
                    "field": f"breadcrumbs[{index}]",
                })
        if normalized_breadcrumbs:
            seo["breadcrumbs"] = normalized_breadcrumbs
    return seo, exceptions

def collect_media_ids(front: dict, body: str, media_urls: dict) -> list[str]:
    ids = set()
    raw = front.get("legacy", {}).get("raw_non_body_projection", {})
    for field in ("vs", "hs", "ss"):
        rendition_group = raw.get(field, {})
        if isinstance(rendition_group, dict):
            for value in rendition_group.values():
                media_id = media_id_for_url(value, media_urls)
                if media_id:
                    ids.add("media_asset:" + media_id)
    for field in ("oi", "ti"):
        value = (front.get("seo", {}) or {}).get(field)
        media_id = media_id_for_url(value, media_urls)
        if media_id:
            ids.add("media_asset:" + media_id)
    for match in re.finditer(r"phdnews://media/([A-Za-z0-9._-]+)", body):
        ids.add("media_asset:" + match.group(1))
    return sorted(ids)


def build_article_record(
    front: dict,
    body: str,
    source_path: str,
    category_id_map: dict,
    tag_id_map: dict,
    author_id_map: dict,
    media_urls: dict,
):
    identity = front.get("id", "")
    if not identity.startswith("article:"):
        raise ValueError(f"unexpected article identity: {identity!r}")
    key = identity.split(":", 1)[1]
    if not re.fullmatch(r"[A-Za-z0-9._-]+", key):
        raise ValueError(f"unsafe article permalink key: {key!r}")

    author_refs = map_relationship_ids(
        list(front.get("author_ids", [])), author_id_map, identity, "author"
    )

    categories = map_relationship_ids(
        list(front.get("category_ids", [])), category_id_map, identity, "category"
    )
    tags = map_relationship_ids(
        list(front.get("tag_ids", [])), tag_id_map, identity, "tag"
    )
    dates = extract_dates(front)
    seo, seo_exceptions = build_seo(front, media_urls, identity)
    media_ids = collect_media_ids(front, body, media_urls)

    legacy = front.get("legacy", {})
    raw = legacy.get("raw_non_body_projection", {})
    excerpt = raw.get("sb", {}).get("st")
    if not isinstance(excerpt, str) or not excerpt.strip():
        excerpt = None

    provenance = {
        "origin": "legacy_migration",
        "recorded_at": RECORDED_AT,
        "extraction_run": EXTRACTION_RUN,
        "source_repository": SOURCE_REPOSITORY,
        "source_commit": SOURCE_COMMIT,
        "source_build_commit": SOURCE_BUILD_COMMIT,
        "source_path": source_path,
        "extractor_version": ARTICLE_CONVERTER_VERSION,
        "mapping_rule_version": ARTICLE_MAPPING_RULE_VERSION,
    }

    record = {
        "id": identity,
        "type": "article",
        "schema_version": 1,
        "status": "draft",
        "locale": "fa-IR",
        "title": front["title"],
        "slug": front["slug"],
        "route": front["route"],
        "body_format": "markdown",
        "body_grammar_version": 1,
        "author_ids": author_refs,
        "category_ids": categories,
        "tag_ids": tags,
        "media_ids": media_ids,
        "source_ids": [{
            "source": SOURCE_REPOSITORY,
            "namespace": "build_permalink_key",
            "value": key,
            "locator": source_path,
        }],
        "identifiers": [{
            "scheme": "build_permalink_key",
            "value": key,
            "preferred": True,
        }],
        "provenance": provenance,
        "extensions": {
            "migration": {
                "source_body_format": "legacy_html",
                "conversion_state": "staged_pending_review",
                "source_publication_state": "published" if dates.get("published_at") else "unknown",
                "legacy_projection_excluded": True,
                "raw_schema_org_graph_excluded": False,
                "raw_schema_org_graph_promoted_to_seo": True,
                "tag_mapping_basis": "ordered tag_ids paired with legacy tags.nodes URI",
                "category_mapping_basis": "extracted category record uri_locator",
                "media_mapping_basis": "media rendition index plus extracted media record URLs",
            }
        },
    }
    if excerpt:
        record["excerpt"] = excerpt
    record.update(dates)
    if dates.get("published_at"):
        record["created_at"] = dates["published_at"]
    if dates.get("modified_at"):
        record["updated_at"] = dates["modified_at"]
    if seo:
        record["seo"] = seo
    return record, seo_exceptions


def clean_author_record(front: dict, source_path: str) -> dict:
    record = {key: value for key, value in front.items() if key != "legacy"}
    if not record.get("id", "").startswith("author:"):
        raise ValueError(f"unexpected author identity: {record.get('id')!r}")
    if not record.get("display_name"):
        raise ValueError(f"author lacks display_name: {source_path}")
    source_provenance = record.get("provenance", {}) or {}
    allowed = {
        "origin", "recorded_at", "extraction_run", "source_repository",
        "source_commit", "source_build_commit", "source_snapshot_digest",
        "source_path", "source_table", "source_key", "extractor_version",
        "mapping_rule_version", "notes",
    }
    provenance = {
        key: value for key, value in source_provenance.items() if key in allowed
    }
    provenance.setdefault("origin", "legacy_migration")
    provenance.setdefault("recorded_at", RECORDED_AT)
    provenance.setdefault("extraction_run", EXTRACTION_RUN)
    provenance.setdefault("source_repository", SOURCE_REPOSITORY)
    provenance.setdefault("source_commit", SOURCE_COMMIT)
    provenance.setdefault("source_build_commit", SOURCE_BUILD_COMMIT)
    provenance.setdefault("source_path", source_path)
    provenance.setdefault("extractor_version", ARTICLE_CONVERTER_VERSION)
    provenance.setdefault("mapping_rule_version", ARTICLE_MAPPING_RULE_VERSION)
    record["provenance"] = provenance
    return record


def convert_all(
    article_files,
    category_files,
    tag_files,
    author_files,
    article_rows,
    taxonomy_rows,
    media_rows,
    media_records,
    base_url,
):
    article_fronts = []
    article_sources = {}
    for path in article_files:
        front, body = read_frontmatter(path)
        if front.get("body_format") != "legacy_html":
            raise ValueError(f"article is not a legacy HTML source record: {path}")
        article_fronts.append(front)
        article_sources[front["id"]] = (path, body)

    article_index = {row["permalink_key"]: row for row in article_rows}
    file_keys = {front["id"].split(":", 1)[1] for front in article_fronts}
    if file_keys != set(article_index):
        raise ValueError(
            "article files and pinned article index differ: "
            f"files_only={sorted(file_keys - set(article_index))}, "
            f"index_only={sorted(set(article_index) - file_keys)}"
        )

    category_id_map = build_category_id_map(category_files)

    taxonomy_routes = {normalize_route(row["term_uri"])[0] for row in taxonomy_rows}
    tag_id_map = build_tag_id_map(tag_files)

    author_fronts = []
    author_outputs = {}
    for path in author_files:
        front, _body = read_frontmatter(path)
        author_fronts.append(front)
        clean = clean_author_record(front, source_relative_path(path))
        author_id = clean["id"]
        suffix = author_id.split(":", 1)[1]
        author_outputs[f"{suffix}.md"] = serialize_record(clean)
    author_id_map = build_author_id_map(author_fronts)

    routes = build_route_map(taxonomy_rows, article_rows)
    media_mapping_exceptions = []
    media_urls = build_media_map(media_rows, media_records, media_mapping_exceptions)
    resolver = LinkResolver(routes, base_url, media_urls)

    article_outputs = {}
    record_report = []
    parser_exceptions = []
    relationship_totals = Counter()

    for front in sorted(article_fronts, key=lambda item: item["id"]):
        path, html_body = article_sources[front["id"]]
        identity = front["id"]
        markdown, exceptions = convert_html_description(html_body, resolver, identity)
        markdown = neutralize_unmapped_remote_images(markdown)
        if not markdown.strip():
            raise ValueError(f"article body converted to empty Markdown: {identity}")
        parser_exceptions.extend(exceptions)
        source_path = source_relative_path(path)
        record, seo_exceptions = build_article_record(
            front,
            markdown,
            source_path,
            category_id_map,
            tag_id_map,
            author_id_map,
            media_urls,
        )
        parser_exceptions.extend(seo_exceptions)
        key = identity.split(":", 1)[1]
        article_outputs[f"{key}.md"] = serialize_record(record, markdown)
        relationship_totals["author_references"] += len(record.get("author_ids", []))
        relationship_totals["category_references"] += len(record.get("category_ids", []))
        relationship_totals["tag_references"] += len(record.get("tag_ids", []))
        relationship_totals["media_references"] += len(record.get("media_ids", []))
        seo_record = record.get("seo", {}) or {}
        structured_graph_nodes = 0
        if isinstance(seo_record.get("structured_data_raw"), str):
            structured_graph_nodes = len(json.loads(seo_record["structured_data_raw"])["@graph"])
        record_report.append({
            "id": identity,
            "source_path": source_path,
            "output_path": f"articles/{key}.md",
            "source_body_characters": len(html_body),
            "markdown_body_characters": len(markdown),
            "author_count": len(record.get("author_ids", [])),
            "category_count": len(record.get("category_ids", [])),
            "tag_count": len(record.get("tag_ids", [])),
            "media_ids": record.get("media_ids", []),
            "seo_fields": sorted(seo_record),
            "structured_data_graph_nodes": structured_graph_nodes,
            "breadcrumb_count": len(seo_record.get("breadcrumbs", [])),
            "body_sha256": hashlib.sha256(markdown.encode("utf-8")).hexdigest(),
        })

    exceptions = resolver.exceptions + parser_exceptions + media_mapping_exceptions
    exceptions.sort(key=lambda item: (
        item.get("kind", ""),
        item.get("owner", ""),
        item.get("value", ""),
        item.get("field", ""),
    ))
    exception_counts = dict(sorted(Counter(item["kind"] for item in exceptions).items()))
    report = {
        "schema_version": 1,
        "status": "staged_pending_taxonomy_media_and_content_review",
        "converter_version": ARTICLE_CONVERTER_VERSION,
        "mapping_rule_version": ARTICLE_MAPPING_RULE_VERSION,
        "source": {
            "repository": SOURCE_REPOSITORY,
            "source_commit": SOURCE_COMMIT,
            "source_build_commit": SOURCE_BUILD_COMMIT,
            "article_index_path": "migration/intermediate/build-article-entity-index.csv",
            "taxonomy_index_path": "migration/intermediate/build-taxonomy-entity-index.csv",
            "media_index_path": "migration/mappings/content-media-asset-index.csv",
            "article_source_dir": "content/articles",
            "category_source_dir": "content/taxonomies/categories",
            "author_source_dir": "content/authors",
            "media_records_dir": "content/media-assets",
        },
        "inventory": {
            "article_records": len(article_outputs),
            "author_records": len(author_outputs),
            "category_source_records": len(category_id_map),
            "tag_source_records": len(tag_id_map),
            "legacy_tag_ids_mapped": len(tag_id_map),
            "author_id_aliases_mapped": len(author_id_map) - len(author_fronts),
            "media_url_mappings": len(media_urls),
            "media_asset_ids_mapped": len(set(media_urls.values())),
        },
        "relationships": dict(sorted(relationship_totals.items())),
        "seo_metadata": {
            "records_with_title": sum("title" in (item.get("seo_fields") or []) for item in record_report),
            "records_with_meta_description": sum("meta_description" in (item.get("seo_fields") or []) for item in record_report),
            "records_with_canonical_url": sum("canonical_url" in (item.get("seo_fields") or []) for item in record_report),
            "records_with_open_graph": sum("open_graph" in (item.get("seo_fields") or []) for item in record_report),
            "records_with_twitter": sum("twitter" in (item.get("seo_fields") or []) for item in record_report),
            "records_with_breadcrumbs": sum("breadcrumbs" in (item.get("seo_fields") or []) for item in record_report),
            "records_with_validated_structured_data": sum("structured_data_raw" in (item.get("seo_fields") or []) for item in record_report),
            "structured_data_graph_nodes": sum(item.get("structured_data_graph_nodes", 0) for item in record_report),
            "validation_schema": "schemas/phdnews/schema-org-jsonld-graph-v1.schema.json",
        },
        "conversion": {
            "article_output_files": len(article_outputs),
            "author_output_files": len(author_outputs),
            "link_counts": dict(sorted(resolver.counts.items())),
            "exception_counts": exception_counts,
            "exceptions": exceptions,
        },
        "records": sorted(record_report, key=lambda item: item["id"]),
        "authors": sorted(
            [{"id": "author:" + key[:-3], "output_path": f"authors/{key}"} for key in author_outputs],
            key=lambda item: item["id"],
        ),
    }
    return article_outputs, author_outputs, report


def resolve_path(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def digest_paths(paths) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--article-dir", default="content/articles")
    parser.add_argument("--category-dir", default="content/taxonomies/categories")
    parser.add_argument("--author-dir", default="content/authors")
    parser.add_argument("--article-index", default="migration/intermediate/build-article-entity-index.csv")
    parser.add_argument("--taxonomy-index", default="migration/intermediate/build-taxonomy-entity-index.csv")
    parser.add_argument("--media-index", default="migration/mappings/content-media-asset-index.csv")
    parser.add_argument("--media-records-dir", default="content/media-assets")
    parser.add_argument("--output-dir", default="migration/intermediate/markdown-converted/articles")
    parser.add_argument("--author-output-dir", default="migration/intermediate/markdown-converted/authors")
    parser.add_argument("--report", default="migration/reconciliation/article-html-conversion-report.json")
    parser.add_argument("--base-url", default="https://phdnews.ir/")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="write staging Markdown records and report")
    mode.add_argument("--check", action="store_true", help="verify deterministic staging outputs")
    args = parser.parse_args(argv)

    article_dir = resolve_path(ROOT, args.article_dir)
    category_dir = resolve_path(ROOT, args.category_dir)
    author_dir = resolve_path(ROOT, args.author_dir)
    article_index_path = resolve_path(ROOT, args.article_index)
    taxonomy_index_path = resolve_path(ROOT, args.taxonomy_index)
    media_index_path = resolve_path(ROOT, args.media_index)
    media_records_dir = resolve_path(ROOT, args.media_records_dir)
    output_dir = resolve_path(ROOT, args.output_dir)
    author_output_dir = resolve_path(ROOT, args.author_output_dir)
    report_path = resolve_path(ROOT, args.report)

    article_files = sorted(article_dir.glob("*.md"))
    category_files = sorted(category_dir.glob("*.md"))
    tag_dir = resolve_path(ROOT, "content/taxonomies/tags")
    tag_files = sorted(tag_dir.glob("*.md"))
    author_files = sorted(author_dir.glob("*.md"))
    article_rows = load_csv(article_index_path)
    taxonomy_rows = load_csv(taxonomy_index_path)
    media_rows = load_csv(media_index_path)
    media_records = load_media_records(media_records_dir)

    article_outputs, author_outputs, report = convert_all(
        article_files,
        category_files,
        tag_files,
        author_files,
        article_rows,
        taxonomy_rows,
        media_rows,
        media_records,
        args.base_url,
    )
    report["source"]["article_index_sha256"] = hashlib.sha256(article_index_path.read_bytes()).hexdigest()
    report["source"]["taxonomy_index_sha256"] = hashlib.sha256(taxonomy_index_path.read_bytes()).hexdigest()
    report["source"]["media_index_sha256"] = hashlib.sha256(media_index_path.read_bytes()).hexdigest()
    report["source"]["article_files_sha256"] = digest_paths(article_files)
    report["source"]["category_files_sha256"] = digest_paths(category_files)
    report["source"]["tag_files_sha256"] = digest_paths(tag_files)
    report["source"]["author_files_sha256"] = digest_paths(author_files)
    report["source"]["media_records_sha256"] = digest_paths(sorted(media_records_dir.glob("*.md")))
    report_text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"

    if args.write:
        for relative, content in sorted(article_outputs.items()):
            destination = output_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(content)
        for relative, content in sorted(author_outputs.items()):
            destination = author_output_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(content)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with report_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(report_text)
    elif args.check:
        errors = []
        expected_articles = {output_dir / name for name in article_outputs}
        expected_authors = {author_output_dir / name for name in author_outputs}
        for relative, content in article_outputs.items():
            path = output_dir / relative
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                errors.append(f"article staging output differs: {path}")
        for relative, content in author_outputs.items():
            path = author_output_dir / relative
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                errors.append(f"author staging output differs: {path}")
        if output_dir.exists():
            errors.extend(
                f"stale article staging output: {path}"
                for path in sorted(set(output_dir.rglob("*.md")) - expected_articles)
            )
        if author_output_dir.exists():
            errors.extend(
                f"stale author staging output: {path}"
                for path in sorted(set(author_output_dir.rglob("*.md")) - expected_authors)
            )
        if not report_path.exists() or report_path.read_text(encoding="utf-8") != report_text:
            errors.append(f"article conversion report differs: {report_path}")
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1

    print(json.dumps({
        "article_output_files": len(article_outputs),
        "author_output_files": len(author_outputs),
        "exception_counts": report["conversion"]["exception_counts"],
        "link_counts": report["conversion"]["link_counts"],
        "status": report["status"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
