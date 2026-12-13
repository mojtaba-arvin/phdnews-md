#!/usr/bin/env python3
"""Extract pinned Gatsby page-data JSON into a provenance-preserving local IR."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any


MANIFEST_ENTRY = re.compile(
    r'^\s*- path: "([^"]+)"\s*\n\s+git_blob_sha: "([0-9a-f]{40})"',
    re.MULTILINE,
)


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\\0".encode() + data).hexdigest()


def classify(path: str) -> str:
    parts = Path(path).parts
    # The source root is normally .../public/page-data, so paths are relative.
    # Also accept paths prefixed with page-data/ or the full repository path.
    if "page-data" in parts:
        parts = parts[parts.index("page-data") + 1 :]
    if parts == ("app-data.json",):
        return "runtime-app-metadata"
    if parts and parts[0] == "shared":
        return "article-route"
    if parts and parts[0] == "status":
        return "discussion-route"
    if parts and parts[0] == "channels":
        return "channel-route"
    if parts and parts[0] == "hashtags":
        return "hashtag-route"
    if parts and parts[0] == "topics":
        return "topics-index"
    if parts and parts[0] in {"404", "404.html"}:
        return "error-route"
    return "other"


def load_manifest(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    entries = MANIFEST_ENTRY.findall(text)
    if not entries:
        raise ValueError(f"no path/git_blob_sha entries found in manifest: {path}")
    expected: dict[str, str] = {}
    prefix = "gatsby-site/public/page-data/"
    for source_path, blob_sha in entries:
        if source_path.startswith(prefix):
            relative = source_path[len(prefix):]
        elif source_path.startswith("page-data/"):
            relative = source_path[len("page-data/"):]
        else:
            raise ValueError(f"manifest path is outside page-data root: {source_path}")
        if relative in expected:
            raise ValueError(f"duplicate manifest path: {relative}")
        expected[relative] = blob_sha
    return expected


def atomic_write(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\\n") as stream:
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
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--manifest", type=Path,
                        help="Pinned public-page-data-manifest.yaml")
    args = parser.parse_args()

    root = args.source_root.resolve()
    files = sorted(root.rglob("*.json"), key=lambda p: p.relative_to(root).as_posix())
    records: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    actual_hashes: dict[str, str] = {}

    for path in files:
        relative = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        blob_sha = git_blob_sha(raw)
        actual_hashes[relative] = blob_sha
        try:
            document = json.loads(raw)
            if not isinstance(document, dict):
                raise ValueError("top-level JSON value must be an object")
            result = document.get("result")
            data = result.get("data") if isinstance(result, dict) else None
            records.append({
                "source": {
                    "repository": "p1458/phdnews",
                    "commit": args.source_commit,
                    "path": relative,
                    "git_blob_sha1": blob_sha,
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "bytes": len(raw),
                    "surface": "gatsby-public-page-data",
                    "kind": classify(relative),
                },
                "route": document.get("path"),
                "component_chunk": document.get("componentChunkName"),
                "data_keys": sorted(data.keys()) if isinstance(data, dict) else [],
                "payload": data,
            })
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            errors.append({"path": relative, "error": str(exc)})

    records.sort(key=lambda item: item["source"]["path"])
    errors.sort(key=lambda item: item["path"])
    reconciliation: dict[str, Any] | None = None
    if args.manifest:
        expected = load_manifest(args.manifest)
        missing = sorted(set(expected) - set(actual_hashes))
        unexpected = sorted(set(actual_hashes) - set(expected))
        mismatches = sorted(
            path for path in set(expected) & set(actual_hashes)
            if expected[path] != actual_hashes[path]
        )
        reconciliation = {
            "manifest_files": len(expected),
            "source_files": len(actual_hashes),
            "missing_source_paths": missing,
            "unexpected_source_paths": unexpected,
            "blob_sha_mismatches": [
                {"path": path, "expected": expected[path], "actual": actual_hashes[path]}
                for path in mismatches
            ],
        }

    output = args.output_dir.resolve()
    jsonl = "".join(
        json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\\n"
        for item in records
    )
    report = {
        "source_commit": args.source_commit,
        "discovered_json_files": len(files),
        "valid_objects": len(records),
        "invalid_objects": len(errors),
        "classification_counts": {
            kind: sum(1 for item in records if item["source"]["kind"] == kind)
            for kind in sorted({item["source"]["kind"] for item in records})
        },
        "manifest_reconciliation": reconciliation,
        "errors": errors,
    }
    atomic_write(output / "page-data.ir.jsonl", jsonl)
    atomic_write(
        output / "page-data-extraction-report.json",
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\\n",
    )
    print(json.dumps({
        key: report[key] for key in (
            "source_commit", "discovered_json_files", "valid_objects",
            "invalid_objects", "classification_counts", "manifest_reconciliation",
        )
    }, ensure_ascii=False, sort_keys=True))
    reconciliation_failed = bool(reconciliation and any((
        reconciliation["missing_source_paths"],
        reconciliation["unexpected_source_paths"],
        reconciliation["blob_sha_mismatches"],
    )))
    return 0 if not errors and not reconciliation_failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
