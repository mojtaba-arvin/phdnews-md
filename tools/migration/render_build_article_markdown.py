#!/usr/bin/env python3
"""Render provisional Markdown records from pinned Gatsby Build article projections."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _scalar(value: object) -> str:
    return json.dumps(value, ensure_ascii=False)


def render_record(record: dict) -> tuple[str, str]:
    post = record.get("post")
    if not isinstance(post, dict):
        raise ValueError("record.post must be an object")

    permalink_key = record.get("permalink_key")
    if not isinstance(permalink_key, str) or not KEY_RE.fullmatch(permalink_key):
        raise ValueError(f"unsafe or missing permalink_key: {permalink_key!r}")

    raw_fields = {key: value for key, value in post.items() if key != "content"}
    raw_json = json.dumps(raw_fields, ensure_ascii=False, indent=2)
    raw_block = "\n".join("  " + line for line in raw_json.splitlines())
    context = record.get("page_context") or {}
    body = post.get("content")
    if body is None:
        body = ""
    if not isinstance(body, str):
        raise ValueError(f"article {permalink_key}: post.content must be a string or null")

    lines = [
        "---",
        "schema: phdnews-build-article-draft/v1",
        "record_type: article",
        "canonical_status: provisional_build_projection",
        "field_disposition_status: pending_database_reconciliation",
        "source:",
        f"  repository: {_scalar(record.get('source_repository', 'p1458/phdnews'))}",
        f"  source_commit: {_scalar(record.get('source_commit'))}",
        f"  build_commit: {_scalar(record.get('build_commit'))}",
        f"  payload_path: {_scalar(record.get('source_payload_path'))}",
        f"  gatsby_context_id: {_scalar(context.get('id'))}",
        "identity:",
        f"  permalink_key: {_scalar(permalink_key)}",
        f"  slug: {_scalar(record.get('slug'))}",
        f"  uri: {_scalar(record.get('uri'))}",
        f"title: {_scalar(post.get('title'))}",
        "dates:",
        f"  date_projection_dt: {_scalar(post.get('dt'))}",
        f"  date_projection_ud: {_scalar(post.get('ud'))}",
        f"  date_projection_hm: {_scalar(post.get('hm'))}",
        f"  jalali_date: {_scalar(post.get('jd'))}",
        f"comment_count: {_scalar(post.get('cc'))}",
        "content_format: html",
        f"content_state: {'null' if post.get('content') is None else 'string'}",
        f"content_characters: {len(body)}",
        "raw_non_body_projection_json: |",
        raw_block,
        "---",
        "",
    ]
    return f"{permalink_key}.md", "\n".join(lines) + body


def render_records(records: list[dict]) -> dict[str, str]:
    rendered: dict[str, str] = {}
    for record in records:
        filename, content = render_record(record)
        if filename in rendered:
            raise ValueError(f"duplicate article permalink key: {filename[:-3]}")
        rendered[filename] = content
    return rendered


def run(input_path: Path, output_dir: Path, check: bool = False) -> int:
    source = json.loads(input_path.read_text(encoding="utf-8"))
    records = source.get("records")
    if not isinstance(records, list):
        raise ValueError("input must contain a records array")
    rendered = render_records(records)

    if check:
        mismatches = [
            filename
            for filename, expected in rendered.items()
            if not (output_dir / filename).is_file()
            or (output_dir / filename).read_text(encoding="utf-8") != expected
        ]
        if mismatches:
            print(f"{len(mismatches)} article Markdown draft(s) missing or out of date", file=sys.stderr)
            return 1
        print(f"verified {len(rendered)} article Markdown drafts")
        return 0

    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, content in rendered.items():
        target = output_dir / filename
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output_dir, delete=False) as handle:
            handle.write(content)
            temporary = Path(handle.name)
        temporary.replace(target)
    print(f"rendered {len(rendered)} article Markdown drafts")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("migration/intermediate/build-article-records.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("migration/intermediate/markdown-drafts/articles"))
    parser.add_argument("--check", action="store_true", help="verify generated files without writing")
    args = parser.parse_args()
    return run(args.input, args.output_dir, args.check)


if __name__ == "__main__":
    raise SystemExit(main())
