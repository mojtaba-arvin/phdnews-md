#!/usr/bin/env python3
"""Validate staged Markdown articles and authors against canonical schemas and references."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from scripts.convert_article_html_to_markdown import canonical_taxonomy_id
from scripts.phdnews_content import (
    ROOT,
    load_schema_registry,
    parse_document,
    validate_body_links,
    validate_references,
    validate_record,
)


def resolve(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def add_record(records: dict, record: dict, path: Path, body: str):
    identity = record.get("id")
    if not isinstance(identity, str) or not identity:
        raise ValueError(f"{path}: missing stable record ID")
    if identity in records:
        raise ValueError(f"{path}: duplicate stable ID {identity}; first seen at {records[identity][1]}")
    records[identity] = (record, path, body)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--article-dir", default="migration/intermediate/markdown-converted/articles")
    parser.add_argument("--author-dir", default="migration/intermediate/markdown-converted/authors")
    parser.add_argument("--tag-dir", default="content/taxonomies/tags")
    parser.add_argument("--category-dir", default="content/taxonomies/categories")
    parser.add_argument("--media-dir", default="content/media-assets")
    parser.add_argument("--report", default="migration/reconciliation/article-staging-validation.json")
    args = parser.parse_args(argv)

    article_dir = resolve(args.article_dir)
    author_dir = resolve(args.author_dir)
    tag_dir = resolve(args.tag_dir)
    category_dir = resolve(args.category_dir)
    media_dir = resolve(args.media_dir)
    report_path = resolve(args.report)

    schemas, registry = load_schema_registry()
    schemas["author"] = json.loads((ROOT / "schemas/phdnews/author-v1.schema.json").read_text(encoding="utf-8"))
    schemas["media_asset"] = json.loads((ROOT / "schemas/phdnews/media-asset-v1.schema.json").read_text(encoding="utf-8"))

    records = {}
    taxonomy_count = 0
    media_count = 0
    for kind, directory, term_type in (
        ("tag", tag_dir, "hashtag"),
        ("category", category_dir, "category"),
    ):
        for path in sorted(directory.glob("*.md")):
            record, body = parse_document(path)
            if record.get("type") != kind or not record.get("uri_locator"):
                raise ValueError(f"{path}: expected extracted {kind} record with uri_locator")
            canonical = dict(record)
            canonical["id"] = canonical_taxonomy_id({
                "term_type": term_type,
                "term_uri": record["uri_locator"],
            })
            add_record(records, canonical, path, body)
            taxonomy_count += 1

    media_validator = Draft202012Validator(
        schemas["media_asset"], registry=registry, format_checker=FormatChecker()
    )
    schema_errors = []
    for path in sorted(media_dir.glob("*.md")):
        record, body = parse_document(path)
        add_record(records, record, path, body)
        schema_errors.extend(
            f"{path}: {error.message} at {list(error.absolute_path)}"
            for error in media_validator.iter_errors(record)
        )
        media_count += 1

    staged_authors = []
    for path in sorted(author_dir.glob("*.md")):
        record, body = parse_document(path)
        add_record(records, record, path, body)
        staged_authors.append((record, path, body))

    staged_articles = []
    for path in sorted(article_dir.glob("*.md")):
        record, body = parse_document(path)
        add_record(records, record, path, body)
        staged_articles.append((record, path, body))

    reference_errors = []
    body_link_errors = []
    for record, path, body in staged_authors + staged_articles:
        schema_errors.extend(validate_record(record, path, schemas, registry))
        reference_errors.extend(validate_references(record, records, path))
        body_link_errors.extend(validate_body_links(body, records, path))

    report = {
        "schema_version": 1,
        "status": "passed" if not (schema_errors or reference_errors or body_link_errors) else "failed",
        "source_roots": {
            "articles": args.article_dir,
            "authors": args.author_dir,
            "tags": args.tag_dir,
            "categories": args.category_dir,
            "media_assets": args.media_dir,
        },
        "counts": {
            "articles": len(staged_articles),
            "authors": len(staged_authors),
            "taxonomy_reference_records": taxonomy_count,
            "media_reference_records": media_count,
            "schema_validated_staged_records": len(staged_articles) + len(staged_authors) + media_count,
        },
        "schema_errors": schema_errors,
        "reference_errors": reference_errors,
        "body_link_errors": body_link_errors,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({
        "status": report["status"],
        "articles": len(staged_articles),
        "authors": len(staged_authors),
        "media_assets": media_count,
        "schema_errors": len(schema_errors),
        "reference_errors": len(reference_errors),
        "body_link_errors": len(body_link_errors),
        "report": report_path.relative_to(ROOT).as_posix(),
    }, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
