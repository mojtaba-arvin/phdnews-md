#!/usr/bin/env python3
"""Losslessly migrate canonical media records from schema v1 to v2."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import phdnews_content
from scripts.media_asset_manifest import (
    MANIFEST_KIND,
    MANIFEST_RELATIVE,
    MANIFEST_VERSION,
    load_media_manifest,
    manifest_json,
    migrate_media_record,
    validate_media_manifest,
)


def run(write: bool) -> dict:
    media_root = ROOT / "database" / "records" / "media"
    manifest = load_media_manifest(ROOT)
    assets = dict(manifest.get("assets") or {})
    records = {}
    outputs = {}
    migrated_count = 0

    for path in sorted(media_root.rglob("*.md")):
        record, body = phdnews_content.parse_document(path)
        if record.get("type") != "media_asset":
            continue
        identity = record.get("id")
        if not isinstance(identity, str) or not identity:
            raise ValueError(f"{path}: media asset has no stable ID")
        if identity in records:
            raise ValueError(f"{path}: duplicate media asset ID {identity}")
        if record.get("schema_version") == 1:
            migrated, entry = migrate_media_record(record)
            assets[identity] = entry
            outputs[path] = phdnews_content.serialize_document(migrated, body)
            record = migrated
            migrated_count += 1
        elif record.get("schema_version") == 2:
            if identity not in assets:
                raise ValueError(f"{identity}: schema v2 record has no migration manifest entry")
        else:
            raise ValueError(f"{identity}: unsupported media schema version {record.get('schema_version')!r}")
        records[identity] = (record, path, body)

    result_manifest = {
        "schema_version": MANIFEST_VERSION,
        "kind": MANIFEST_KIND,
        "assets": {key: assets[key] for key in sorted(assets)},
    }
    errors = validate_media_manifest(records, result_manifest)
    if errors:
        raise ValueError("\n".join(errors[:50]))
    schemas, registry = phdnews_content.load_schema_registry()
    for identity, (record, record_path, _body) in records.items():
        schema_errors = phdnews_content.validate_record(record, record_path, schemas, registry)
        if schema_errors:
            raise ValueError(f"{identity}: " + "; ".join(schema_errors[:10]))

    manifest_path = ROOT / MANIFEST_RELATIVE
    expected_manifest = manifest_json(result_manifest)
    if write:
        for path, content in outputs.items():
            path.write_text(content, encoding="utf-8", newline="\n")
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = manifest_path.with_name(manifest_path.name + ".tmp")
        temporary.write_text(expected_manifest, encoding="utf-8", newline="\n")
        os.replace(temporary, manifest_path)
    else:
        if outputs:
            raise ValueError(f"{len(outputs)} canonical media records still require schema v2 migration")
        if not manifest_path.is_file() or manifest_path.read_text(encoding="utf-8") != expected_manifest:
            raise ValueError("media build-input manifest is not the deterministic expected output")

    return {
        "status": "passed",
        "mode": "write" if write else "check",
        "media_records": len(records),
        "migrated_records": migrated_count,
        "manifest_entries": len(result_manifest["assets"]),
        "exact_source_paths": sum(
            len(((entry.get("source_provenance") or {}).get("legacy") or {}).get("exact_source_paths") or [])
            for entry in result_manifest["assets"].values()
        ),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        import json
        print(json.dumps(run(args.write), ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, phdnews_content.ContentError) as exc:
        print(f"media asset contract migration failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
