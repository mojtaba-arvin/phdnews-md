#!/usr/bin/env python3
"""Validate source-backed same-identity media rendition fallbacks."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def validate(report: dict, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    entries = report.get("fallbacks", [])
    if sum(item.get("occurrences", 0) for item in entries) != report.get("summary", {}).get("affected_url_occurrences"):
        errors.append("fallback occurrence total does not match summary")
    for item in entries:
        missing = Path(item["missing_source_path"])
        fallback = Path(item["fallback_source_path"])
        if len(missing.parts) < 5 or len(fallback.parts) < 5:
            errors.append(f"{missing}: path is too short to establish media identity")
            continue
        if missing.parts[2] != item["media_id"] or fallback.parts[2] != item["media_id"]:
            errors.append(f"{missing}: media UUID does not match fallback")
        if missing.parts[3] != item["rendition"] or fallback.parts[3] != item["rendition"]:
            errors.append(f"{missing}: rendition dimensions do not match fallback")
        if missing.stem != fallback.stem:
            errors.append(f"{missing}: filename stem does not match fallback")
        if item.get("source_blob_sha") != item.get("destination_blob_sha"):
            errors.append(f"{missing}: source and destination blob SHAs differ")
        destination = root / item["fallback_destination_path"]
        if not destination.is_file():
            errors.append(f"{missing}: destination fallback file is absent")
            continue
        actual = git_blob_sha(destination.read_bytes())
        if actual != item["destination_blob_sha"]:
            errors.append(f"{missing}: destination Git blob SHA mismatch ({actual})")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=ROOT / "migration/reports/content-media-format-fallbacks.json")
    args = parser.parse_args()
    report = json.loads(args.report.read_text(encoding="utf-8"))
    errors = validate(report)
    print(json.dumps({"fallbacks": len(report.get("fallbacks", [])), "errors": errors, "success": not errors},
                     ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
