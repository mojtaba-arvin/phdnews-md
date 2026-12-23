#!/usr/bin/env python3
"""Deterministic dependency, fingerprint, and cache validation helpers for MDP."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath

try:
    from scripts import phdnews_content
except ModuleNotFoundError:
    import phdnews_content


CACHE_SCHEMA_VERSION = 2
DEPENDENCY_GRAPH_VERSION = 2
BODY_LINK = re.compile(r"\]\(phdnews://([a-z][a-z0-9_-]*)/([A-Za-z0-9._-]+)(?:#[A-Za-z0-9._:-]+)?")
BODY_LINK_TYPES = {"article": "article", "category": "category", "tag": "tag", "media": "media_asset"}


def _stable_json(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def fingerprint(value) -> str:
    return hashlib.sha256(_stable_json(value)).hexdigest()


def _hash_files(root: Path, paths) -> str:
    digest = hashlib.sha256()
    for path in sorted({Path(p) for p in paths}, key=lambda p: p.as_posix()):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def schema_digest(root: Path) -> str:
    schema_root = root / "schemas" / "phdnews"
    return _hash_files(root, schema_root.rglob("*.json"))


def toolchain_digest(root: Path, python_version: str) -> str:
    requirements = root / "requirements-preview.txt"
    if not requirements.is_file():
        requirements = Path(__file__).resolve().parents[1] / "requirements-preview.txt"
    return fingerprint({
        "python": python_version,
        "requirements_sha256": hashlib.sha256(requirements.read_bytes()).hexdigest(),
    })


def config_fingerprint(root: Path, renderer_version: str, python_version: str) -> tuple[str, str, str]:
    files = [
        root / "scripts" / "phdnews_preview.py",
        root / "scripts" / "phdnews_preview_families.py",
        root / "scripts" / "phdnews_preview_incremental.py",
        root / "scripts" / "phdnews_content.py",
        root / "scripts" / "content_security.py",
        root / "requirements-preview.txt",
        root / "Makefile",
    ]
    files.extend((root / "schemas" / "phdnews").rglob("*.json"))
    schemas = schema_digest(root)
    toolchain = toolchain_digest(root, python_version)
    code = _hash_files(root, files)
    config = fingerprint({
        "renderer_version": renderer_version,
        "dependency_graph_version": DEPENDENCY_GRAPH_VERSION,
        "cache_schema_version": CACHE_SCHEMA_VERSION,
        "code_digest": code,
        "schema_digest": schemas,
        "toolchain_digest": toolchain,
    })
    return config, schemas, toolchain


def asset_digest(root: Path) -> str:
    asset_roots = [
        root / "assets" / "fonts" / "vazir",
        root / "assets" / "media",
        root / "migration" / "assets" / "legacy" / "phdnews-m",
    ]
    paths = []
    for base in asset_roots:
        if base.exists():
            paths.extend(path for path in base.rglob("*") if path.is_file())
    return _hash_files(root, paths)


def preview_reference_fields(record: dict, body: str, records: dict, parse_blocks_fn) -> list[tuple[str, str]]:
    """Return all existing record IDs that can affect this record's rendered page."""
    refs: list[tuple[str, str]] = list(phdnews_content.reference_fields(record))

    def add(field: str, value):
        if isinstance(value, str):
            refs.append((field, value))

    record_type = record.get("type")

    def walk(value, prefix="record"):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {"legacy", "relationship_metadata"}:
                    continue
                if record_type == "menu" and key == "parent_id":
                    continue
                field = f"{prefix}.{key}"
                if key.endswith("_id"):
                    add(field, child)
                elif key.endswith("_ids") and isinstance(child, list):
                    for index, target in enumerate(child):
                        add(f"{field}[{index}]", target)
                else:
                    walk(child, field)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{prefix}[{index}]")

    walk(record)
    for match in BODY_LINK.finditer(body or ""):
        kind, suffix = match.groups()
        record_type = BODY_LINK_TYPES.get(kind)
        if record_type:
            add("body.typed_link", f"{record_type}:{suffix}")

    try:
        segments, _ = parse_blocks_fn(body or "", str(record.get("id") or "record"))
    except Exception:
        segments = []
    for segment in segments:
        if not segment or segment[0] != "block":
            continue
        kind, props = segment[1], segment[2]
        if not isinstance(props, dict):
            continue
        if kind == "image":
            add("body.image.media_id", props.get("media_id"))
        elif kind == "gallery":
            for item in props.get("items") or []:
                if isinstance(item, dict):
                    add("body.gallery.media_id", item.get("media_id"))
        elif kind == "related_content":
            for target in props.get("items") or []:
                add("body.related_content", target)

    unique = []
    seen = set()
    for field, target in refs:
        pair = (str(field), target)
        if pair not in seen:
            seen.add(pair)
            unique.append(pair)
    return unique


def build_reverse_references(records: dict, parse_blocks_fn) -> dict[str, list[tuple[str, str]]]:
    grouped: dict[str, dict[str, set[str]]] = {}
    for source_id, (record, _path, body) in records.items():
        for field, target_id in preview_reference_fields(record, body, records, parse_blocks_fn):
            if target_id in records:
                grouped.setdefault(target_id, {}).setdefault(source_id, set()).add(field)
    return {
        target_id: [
            (source_id, ", ".join(sorted(fields)))
            for source_id, fields in sorted(sources.items())
        ]
        for target_id, sources in grouped.items()
    }


def build_page_dependencies(records: dict, reverse: dict, families: dict, type_family: dict, route_fn, parse_blocks_fn) -> dict[str, list[str]]:
    dependencies: dict[str, list[str]] = {}
    icon_map_ids = {
        identity for identity, entry in records.items()
        if entry[0].get("type") == "icon_map"
    }
    for identity, (record, _path, body) in records.items():
        outgoing = {target for _field, target in preview_reference_fields(record, body, records, parse_blocks_fn)}
        incoming = {source_id for source_id, _field in reverse.get(identity, []) if source_id in records}
        references_icon = any(
            target in records and records[target][0].get("type") == "icon"
            for target in outgoing
        )
        if record.get("type") in {"icon", "menu"} or references_icon:
            outgoing.update(icon_map_ids)
        dependencies[route_fn(record).as_posix()] = sorted({identity, *outgoing, *incoming})

    effective_families = dict(families)
    unknown_types = sorted({entry[0].get("type") for entry in records.values()} - set(type_family))
    if unknown_types:
        effective_families["other-records"] = tuple(unknown_types)
    for family, kinds in effective_families.items():
        member_ids = {
            identity for identity, entry in records.items()
            if entry[0].get("type") in kinds
        }
        family_dependencies = set(member_ids)
        if family == "icons":
            family_dependencies.update(icon_map_ids)
        dependencies[(PurePosixPath(family) / "index.html").as_posix()] = sorted(family_dependencies)
    dependencies["index.html"] = sorted(records)
    dependencies["diagnostics/index.html"] = sorted(records)
    dependencies["404.html"] = []
    return dependencies


def record_page_fingerprint(identity: str, entry, dependency_ids: list[str], records: dict, config: str, media_fingerprints=None) -> str:
    record, _path, body = entry
    # Referenced pages consume linked-record metadata (titles, labels, and IDs),
    # not their body payloads. The source page's own body is fingerprinted below.
    dependency_records = {
        dep: records[dep][0]
        for dep in sorted(dependency_ids)
        if dep in records and dep != identity
    }
    media_dependencies = {
        dep: (media_fingerprints or {})[dep]
        for dep in sorted({identity, *dependency_ids})
        if dep in (media_fingerprints or {})
    }
    return fingerprint({
        "page_type": "record",
        "identity": identity,
        "record": record,
        "body": body,
        "dependency_ids": sorted(set(dependency_ids)),
        "dependencies": dependency_records,
        "media_assets": media_dependencies,
        "config_fingerprint": config,
    })


def family_page_fingerprint(family: str, kinds, records: dict, config: str, dependency_ids=None) -> str:
    members = [
        (identity, entry[0])
        for identity, entry in records.items()
        if entry[0].get("type") in kinds
    ]
    members.sort(key=lambda pair: pair[0])
    member_ids = {identity for identity, _record in members}
    dependency_records = {
        dep: records[dep][0]
        for dep in sorted(set(dependency_ids or []))
        if dep in records and dep not in member_ids
    }
    return fingerprint({
        "page_type": "family",
        "family": family,
        "records": members,
        "dependency_ids": sorted(set(dependency_ids or [])),
        "dependencies": dependency_records,
        "config_fingerprint": config,
    })


def global_page_fingerprint(page_type: str, source_sha: str, config: str, payload=None) -> str:
    return fingerprint({
        "page_type": page_type,
        "source_sha": source_sha,
        "payload": payload,
        "config_fingerprint": config,
    })


def safe_page_path(out: Path, relative: str) -> Path:
    posix = PurePosixPath(relative)
    if posix.is_absolute() or not posix.parts or any(part in {"", ".", ".."} for part in posix.parts):
        raise ValueError(f"unsafe cached page path: {relative!r}")
    target = out.joinpath(*posix.parts)
    if target.is_symlink():
        raise ValueError(f"cached page is a symlink: {relative}")
    resolved = target.resolve(strict=True)
    resolved.relative_to(out.resolve())
    if not resolved.is_file():
        raise ValueError(f"cached page is not a regular file: {relative}")
    return resolved


def validate_previous_state(out: Path, state_dir: Path, expected: dict) -> tuple[dict | None, str | None]:
    if out.is_symlink() or state_dir.is_symlink() or not out.is_dir() or not state_dir.is_dir():
        return None, "cache output/state directory missing or unsafe"
    manifest_path = state_dir / "manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        return None, "cache manifest missing or unsafe"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None, "cache manifest is malformed"
    for key, value in expected.items():
        if manifest.get(key) != value:
            return None, f"cache compatibility mismatch: {key}"
    page_entries = manifest.get("pages")
    fingerprints = manifest.get("page_fingerprints")
    page_warnings = manifest.get("page_warnings")
    if not isinstance(page_entries, list) or not isinstance(fingerprints, dict) or not isinstance(page_warnings, dict):
        return None, "cache manifest lacks page digests, fingerprints, or warnings"
    source_sha = manifest.get("source_sha")
    if not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        return None, "cache manifest source SHA is invalid"
    if not isinstance(manifest.get("warnings"), list) or not all(isinstance(item, str) for item in manifest["warnings"]):
        return None, "cache manifest warnings are malformed"
    if not isinstance(manifest.get("global_warnings"), list) or not all(isinstance(item, str) for item in manifest["global_warnings"]):
        return None, "cache manifest global warnings are malformed"
    page_paths = set()
    try:
        for page in page_entries:
            if not isinstance(page, dict):
                return None, "cache manifest page entry is malformed"
            relative = page.get("path")
            digest = page.get("sha256")
            if (
                not isinstance(relative, str)
                or not relative.endswith(".html")
                or relative.startswith("assets/")
                or relative in page_paths
                or not isinstance(digest, str)
                or not re.fullmatch(r"[0-9a-f]{64}", digest)
            ):
                return None, "cache manifest has duplicate or malformed page entries"
            page_paths.add(relative)
            target = safe_page_path(out, relative)
            if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                return None, f"cache page digest mismatch: {relative}"
        actual_html_paths = set()
        for path in out.rglob("*"):
            if path.is_symlink():
                return None, "cache contains a symlink"
            if path.is_file():
                relative = path.relative_to(out).as_posix()
                path.resolve(strict=True).relative_to(out.resolve())
                if relative.endswith(".html"):
                    actual_html_paths.add(relative)
                elif relative not in {"robots.txt", ".nojekyll"} and not relative.startswith("assets/"):
                    return None, f"cache contains an unexpected output file: {relative}"
        if actual_html_paths != page_paths:
            return None, "cache HTML inventory does not match manifest"
        for path in state_dir.rglob("*"):
            if path.is_symlink():
                return None, "cache state directory contains a symlink"
        state_files = {
            path.relative_to(state_dir).as_posix()
            for path in state_dir.rglob("*")
            if path.is_file()
        }
        if state_files != {"manifest.json"}:
            return None, "cache state directory contains unexpected files"
    except (KeyError, OSError, TypeError, ValueError):
        return None, "cache contains an unsafe path or invalid page"
    if page_paths != set(fingerprints) or page_paths != set(page_warnings):
        return None, "cache page fingerprints/warnings do not match page inventory"
    for path, metadata in fingerprints.items():
        if (
            not isinstance(metadata, dict)
            or not isinstance(metadata.get("fingerprint"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", metadata["fingerprint"])
            or not isinstance(metadata.get("dependencies"), list)
            or not all(isinstance(item, str) for item in metadata["dependencies"])
        ):
            return None, f"cache page fingerprint is malformed: {path}"
    if not all(isinstance(items, list) and all(isinstance(item, str) for item in items) for items in page_warnings.values()):
        return None, "cache page warnings are malformed"
    return manifest, None


def classify_changed_paths(paths: list[str] | None) -> tuple[str, str | None]:
    if paths is None:
        return "full", "changed paths unavailable"
    if not paths:
        return "incremental", None
    data_only = True
    asset_only = True
    for raw in paths:
        path = PurePosixPath(raw)
        value = path.as_posix()
        if value.startswith(("database/records/", "database/relationships/")) and value.endswith(".md"):
            asset_only = False
            continue
        data_only = False
        if value.startswith(("assets/fonts/vazir/", "assets/media/")):
            continue
        asset_only = False
        return "full", f"non-incremental input changed: {value}"
    return ("asset-only", None) if asset_only else ("incremental", None)
