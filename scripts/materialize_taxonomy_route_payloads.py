#!/usr/bin/env python3
"""Materialize immutable taxonomy route payloads from a pinned source checkout."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION_ROOT = "migration/snapshots/build/taxonomy-route-payloads"


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def safe_join(root: Path, relative: str) -> Path:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"unsafe relative path: {relative}")
    return root / path


def run_materialization(manifest: dict, source_root: Path, repo_root: Path, apply: bool = False) -> dict:
    entries = manifest.get("files", [])
    source_paths = [item.get("source_path") for item in entries]
    destination_paths = [item.get("destination_path") for item in entries]
    duplicates = sorted({value for value in source_paths if source_paths.count(value) > 1 and value})
    duplicates += sorted({value for value in destination_paths if destination_paths.count(value) > 1 and value})
    if duplicates:
        return {
            "success": False,
            "mode": "apply" if apply else "check",
            "errors": [f"duplicate payload identity/path: {value}" for value in duplicates],
            "summary": {"expected": len(entries), "added": 0, "unchanged": 0, "changed": 0,
                        "unavailable": 0, "digest_mismatch": 0, "omissions": 0},
            "files": [],
        }

    results = []
    for item in entries:
        source_path = item["source_path"]
        destination_path = item["destination_path"]
        try:
            source = safe_join(source_root, source_path)
            destination = safe_join(repo_root, destination_path)
        except ValueError as exc:
            results.append({"source_path": source_path, "destination_path": destination_path,
                            "status": "invalid_path", "error": str(exc)})
            continue
        if not source.is_file():
            results.append({"source_path": source_path, "destination_path": destination_path,
                            "status": "unavailable", "source_git_blob_sha": item["source_git_blob_sha"]})
            continue
        source_bytes = source.read_bytes()
        source_sha = git_blob_sha(source_bytes)
        if source_sha != item["source_git_blob_sha"]:
            results.append({"source_path": source_path, "destination_path": destination_path,
                            "status": "source_digest_mismatch", "expected": item["source_git_blob_sha"],
                            "actual": source_sha})
            continue
        if destination.is_file():
            destination_sha = git_blob_sha(destination.read_bytes())
            status = "unchanged" if destination_sha == source_sha else "changed"
        elif apply:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source_bytes)
            destination_sha = git_blob_sha(destination.read_bytes())
            status = "added" if destination_sha == source_sha else "destination_digest_mismatch"
        else:
            destination_sha = None
            status = "missing_destination"
        results.append({"source_path": source_path, "destination_path": destination_path,
                        "source_git_blob_sha": source_sha, "destination_git_blob_sha": destination_sha,
                        "status": status})

    expected = {item["destination_path"] for item in entries}
    destination_root = repo_root / DESTINATION_ROOT
    actual = {path.relative_to(repo_root).as_posix() for path in destination_root.rglob("*.json")} if destination_root.exists() else set()
    omissions = sorted(actual - expected)
    counts = Counter(item["status"] for item in results)
    errors = [item for item in results if item["status"] not in {"added", "unchanged"}]
    success = not errors and not omissions and len(results) == len(entries)
    return {
        "success": success,
        "mode": "apply" if apply else "check",
        "errors": [f"{item['source_path']}: {item['status']}" for item in errors],
        "summary": {"expected": len(entries), "added": counts["added"], "unchanged": counts["unchanged"],
                    "changed": counts["changed"], "unavailable": counts["unavailable"],
                    "digest_mismatch": counts["source_digest_mismatch"] + counts["destination_digest_mismatch"],
                    "omissions": len(omissions)},
        "omitted_destination_paths": omissions,
        "files": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True,
                        help="Checkout root of the pinned source commit")
    parser.add_argument("--manifest", type=Path, default=ROOT / "migration/manifests/taxonomy-route-payload-materialization.json")
    parser.add_argument("--report", type=Path, default=ROOT / "migration/reports/taxonomy-route-payload-materialization-run.json")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true",
                      help="Copy missing source payloads; never overwrite changed destination files")
    mode.add_argument("--check", action="store_true",
                      help="Verify every source and destination digest without writing payload files")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    result = run_materialization(manifest, args.source_root, ROOT, apply=args.apply)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"success": result["success"], "mode": result["mode"],
                      "summary": result["summary"], "errors": result["errors"]},
                     ensure_ascii=False, indent=2))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
