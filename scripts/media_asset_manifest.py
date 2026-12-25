"""Noncanonical media build-input and source-provenance manifest helpers."""
from __future__ import annotations

import copy
import json
from functools import lru_cache
from pathlib import Path, PurePosixPath

MANIFEST_RELATIVE = Path("migration/manifests/media-asset-build-inputs.json")
MANIFEST_KIND = "phdnews-media-asset-build-inputs"
MANIFEST_VERSION = 1


def _safe_repo_path(value: object) -> bool:
    if not isinstance(value, str) or not value or value.startswith("/") or "\\" in value:
        return False
    parts = PurePosixPath(value).parts
    return bool(parts) and all(part not in {"", ".", ".."} for part in parts)


def build_manifest_entry(record: dict) -> dict:
    """Extract every migration-local locator and exact source path without loss."""
    variants = []
    for index, variant in enumerate(record.get("variants") or []):
        if not isinstance(variant, dict):
            raise ValueError(f"{record.get('id')}: media variant {index} is not an object")
        path = variant.get("asset_path")
        if path is not None and not _safe_repo_path(path):
            raise ValueError(f"{record.get('id')}: unsafe variant build path {path!r}")
        variants.append({
            "index": index,
            "rendition": variant.get("rendition"),
            "path": path,
        })
    primary_path = record.get("asset_path")
    if primary_path is not None and not _safe_repo_path(primary_path):
        raise ValueError(f"{record.get('id')}: unsafe primary build path {primary_path!r}")
    provenance = copy.deepcopy(record.get("provenance") or {})
    legacy_present = "legacy" in record
    legacy = copy.deepcopy(record.get("legacy"))
    return {
        "build_inputs": {
            "primary_path": primary_path,
            "variants": variants,
        },
        "source_provenance": {
            "source_repository": provenance.get("source_repository"),
            "source_commit": provenance.get("source_commit"),
            "source_build_commit": provenance.get("source_build_commit"),
            "source_path_present": "source_path" in provenance,
            "source_path": provenance.get("source_path"),
            "legacy_present": legacy_present,
            "legacy": legacy,
        },
    }


def migrate_media_record(record: dict) -> tuple[dict, dict]:
    """Convert a v1 media record to v2 and return its noncanonical manifest entry."""
    if record.get("type") != "media_asset" or record.get("schema_version") != 1:
        raise ValueError("migration requires a schema_version 1 media_asset record")
    migrated = copy.deepcopy(record)
    entry = build_manifest_entry(record)
    migrated.pop("asset_path", None)
    for variant in migrated.get("variants") or []:
        variant.pop("asset_path", None)
    migrated.pop("legacy", None)
    migrated.get("provenance", {}).pop("source_path", None)
    migrated["schema_version"] = 2
    return migrated, entry


def restore_v1_media_record(record: dict, entry: dict) -> dict:
    """Reconstruct the original v1 media locator/provenance fields for migration checks."""
    if record.get("type") != "media_asset" or record.get("schema_version") != 2:
        raise ValueError("restoration requires a schema_version 2 media_asset record")
    restored = copy.deepcopy(record)
    restored["schema_version"] = 1
    build = entry.get("build_inputs") or {}
    primary_path = build.get("primary_path")
    if primary_path:
        restored["asset_path"] = primary_path
    variant_paths = build.get("variants") or []
    for index, variant in enumerate(restored.get("variants") or []):
        path_entry = next((item for item in variant_paths if item.get("index") == index), None)
        if path_entry and path_entry.get("path"):
            variant["asset_path"] = path_entry["path"]
    provenance = entry.get("source_provenance") or {}
    if provenance.get("source_path_present"):
        restored.setdefault("provenance", {})["source_path"] = copy.deepcopy(provenance.get("source_path"))
    if provenance.get("legacy_present"):
        restored["legacy"] = copy.deepcopy(provenance.get("legacy"))
    return restored


@lru_cache(maxsize=8)
def _load_manifest_cached(path_text: str, mtime_ns: int, size: int) -> dict:
    path = Path(path_text)
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("schema_version") != MANIFEST_VERSION or document.get("kind") != MANIFEST_KIND:
        raise ValueError(f"unsupported media build-input manifest: {path}")
    if not isinstance(document.get("assets"), dict):
        raise ValueError(f"media build-input manifest has no assets object: {path}")
    return document


def load_media_manifest(root: Path) -> dict:
    path = Path(root) / MANIFEST_RELATIVE
    if not path.is_file():
        return {"schema_version": MANIFEST_VERSION, "kind": MANIFEST_KIND, "assets": {}}
    stat = path.stat()
    return _load_manifest_cached(str(path.resolve()), stat.st_mtime_ns, stat.st_size)


def clear_media_manifest_cache() -> None:
    _load_manifest_cached.cache_clear()


def media_build_inputs(root: Path, identity: str, record: dict | None = None) -> dict:
    """Read noncanonical build inputs; schema-v1 fallback is migration compatibility only."""
    entry = load_media_manifest(root)["assets"].get(identity) or {}
    if entry:
        return entry.get("build_inputs") or {}
    if record and record.get("type") == "media_asset" and record.get("schema_version") == 1:
        return build_manifest_entry(record).get("build_inputs") or {}
    return {}


def media_source_provenance(root: Path, identity: str, record: dict | None = None) -> dict:
    entry = load_media_manifest(root)["assets"].get(identity) or {}
    if entry:
        return entry.get("source_provenance") or {}
    if record and record.get("type") == "media_asset" and record.get("schema_version") == 1:
        return build_manifest_entry(record).get("source_provenance") or {}
    return {}


def validate_media_manifest(records: dict, manifest: dict) -> list[str]:
    errors = []
    media_records = {
        identity: record_tuple[0]
        for identity, record_tuple in records.items()
        if record_tuple[0].get("type") == "media_asset"
    }
    assets = manifest.get("assets") or {}
    missing = sorted(set(media_records) - set(assets))
    extra = sorted(set(assets) - set(media_records))
    if missing:
        errors.append("manifest entries missing for: " + ", ".join(missing[:20]))
    if extra:
        errors.append("manifest contains unknown media IDs: " + ", ".join(extra[:20]))
    for identity, record in media_records.items():
        if record.get("schema_version") != 2:
            errors.append(f"{identity}: canonical media record is not schema_version 2")
        if "asset_path" in record or "legacy" in record:
            errors.append(f"{identity}: migration-local fields remain at canonical top level")
        if (record.get("provenance") or {}).get("source_path") is not None:
            errors.append(f"{identity}: provenance.source_path must live in the migration manifest")
        if any("asset_path" in item for item in (record.get("variants") or []) if isinstance(item, dict)):
            errors.append(f"{identity}: variant asset_path remains in canonical record")
        entry = assets.get(identity)
        if not isinstance(entry, dict):
            continue
        build = entry.get("build_inputs") or {}
        paths = [build.get("primary_path")]
        paths.extend(item.get("path") for item in (build.get("variants") or []) if isinstance(item, dict))
        for value in paths:
            if value is not None and not _safe_repo_path(value):
                errors.append(f"{identity}: unsafe migration build input path {value!r}")
        record_variants = record.get("variants") or []
        manifest_variants = build.get("variants") or []
        if len(record_variants) != len(manifest_variants):
            errors.append(f"{identity}: migration manifest variant count does not match canonical metadata")
        for index, variant in enumerate(record_variants):
            path_entry = next((item for item in manifest_variants if item.get("index") == index), None)
            if path_entry is None or path_entry.get("rendition") != variant.get("rendition"):
                errors.append(f"{identity}: migration manifest variant order/identity changed at index {index}")
        provenance = entry.get("source_provenance") or {}
        source_path = provenance.get("source_path")
        if source_path is not None and not _safe_repo_path(source_path):
            errors.append(f"{identity}: unsafe provenance source path {source_path!r}")
        if record.get("provenance", {}).get("source_repository") != provenance.get("source_repository"):
            errors.append(f"{identity}: source repository provenance changed during migration")
        if record.get("provenance", {}).get("source_commit") != provenance.get("source_commit"):
            errors.append(f"{identity}: source commit provenance changed during migration")
        legacy = provenance.get("legacy") or {}
        exact_paths = legacy.get("exact_source_paths") or []
        if not isinstance(exact_paths, list) or any(not _safe_repo_path(item) for item in exact_paths):
            errors.append(f"{identity}: exact source paths are missing or unsafe in the migration manifest")
    return errors


def manifest_json(manifest: dict) -> str:
    return json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
