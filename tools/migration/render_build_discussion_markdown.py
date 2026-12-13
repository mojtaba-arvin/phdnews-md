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

SAFE_KEY = re.compile(r"[a-f0-9]{6}\\Z")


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
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    ir = json.loads(args.ir.read_text(encoding="utf-8"))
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
        if mismatches:
            print("\n".join(mismatches), file=sys.stderr)
            return 1
        print(f"verified {len(documents)} discussion Markdown drafts")
    else:
        print(f"rendered {len(documents)} discussion Markdown drafts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
