#!/usr/bin/env python3
"""Deterministically inventory and normalize Gatsby page-data JSON from a pinned checkout.

The script writes generated data only to a caller-selected local directory. It never
commits source content, credentials, or personal data to the migration repository.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def classify(path: str) -> str:
    parts = Path(path).parts
    try:
        idx = parts.index("page-data")
        route = parts[idx + 1 :]
    except ValueError:
        route = parts
    if route == ("app-data.json",):
        return "runtime-app-metadata"
    if route and route[0] == "shared":
        return "article-route"
    if route and route[0] == "status":
        return "discussion-route"
    if route and route[0] == "channels":
        return "channel-route"
    if route and route[0] == "hashtags":
        return "hashtag-route"
    if route and route[0] == "topics":
        return "topics-index"
    if route and route[0] in {"404", "404.html"}:
        return "error-route"
    return "other"


def atomic_write(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True,
                        help="Path to the pinned Gatsby public/page-data directory")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()

    root = args.source_root.resolve()
    files = sorted(root.rglob("*.json"), key=lambda p: p.relative_to(root).as_posix())
    records: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        try:
            document = json.loads(raw)
            if not isinstance(document, dict):
                raise ValueError("top-level JSON value must be an object")
            result = document.get("result")
            data = result.get("data") if isinstance(result, dict) else None
            record = {
                "source": {
                    "repository": "p1458/phdnews",
                    "commit": args.source_commit,
                    "path": relative,
                    "git_blob_sha1": git_blob_sha(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "bytes": len(raw),
                    "surface": "gatsby-public-page-data",
                    "kind": classify(relative),
                },
                "route": document.get("path"),
                "component_chunk": document.get("componentChunkName"),
                "data_keys": sorted(data.keys()) if isinstance(data, dict) else [],
                "payload": data,
            }
            records.append(record)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            errors.append({"path": relative, "error": str(exc)})

    records.sort(key=lambda item: item["source"]["path"])
    errors.sort(key=lambda item: item["path"])
    output = args.output_dir.resolve()
    jsonl = "".join(json.dumps(item, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":")) + "\n" for item in records)
    report = {
        "source_commit": args.source_commit,
        "source_root": str(root),
        "discovered_json_files": len(files),
        "valid_objects": len(records),
        "invalid_objects": len(errors),
        "classification_counts": {
            kind: sum(1 for item in records if item["source"]["kind"] == kind)
            for kind in sorted({item["source"]["kind"] for item in records})
        },
        "errors": errors,
    }
    atomic_write(output / "page-data.ir.jsonl", jsonl)
    atomic_write(output / "page-data-extraction-report.json",
                 json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: report[k] for k in (
        "source_commit", "discovered_json_files", "valid_objects",
        "invalid_objects", "classification_counts")}, ensure_ascii=False, sort_keys=True))
    return 0 if not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
