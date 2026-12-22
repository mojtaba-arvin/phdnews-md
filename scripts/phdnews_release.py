#!/usr/bin/env python3
"""Build and verify deterministic, publication-safe PhDNews database releases."""
from __future__ import annotations

import argparse
import hashlib
import json
import jsonschema
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.phdnews_content as content
from scripts.phdnews_consumer import ConsumerError, canonical_json, project_snapshot

POLICY_PATH = ROOT / "schemas/phdnews/publication-policy-v1.json"
CONTRACT_PATH = ROOT / "schemas/phdnews/consumer-contract-v1.json"
ARTIFACT_NAME = "phdnews-database.json"
MANIFEST_SCHEMA_PATH = ROOT / "schemas/phdnews/database-release-manifest-v1.schema.json"
MANIFEST_FORMAT = "phdnews-database-release-manifest"


class ReleaseError(ValueError):
    pass


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseError(f"cannot read JSON file {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ReleaseError(f"JSON file must contain an object: {path}")
    return value


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def is_record_public(record: dict[str, Any], policy: dict[str, Any], eligible_media_ids: set[str] | None = None) -> bool:
    kind = record.get("type")
    if kind == "media_asset":
        rights = record.get("rights")
        permission = rights.get("permission_status") if isinstance(rights, dict) else None
        return permission in policy["media_asset"]["allowed_permission_statuses"]
    media_ids = record.get("media_ids", [])
    if media_ids and (
        not isinstance(media_ids, list)
        or eligible_media_ids is None
        or any(identity not in eligible_media_ids for identity in media_ids)
    ):
        return False
    if kind == "article":
        return record.get("status") in policy["article"]["allowed_statuses"]
    if kind == "discussion_entry":
        return record.get("moderation_status") in policy["discussion"]["allowed_moderation_statuses"]

    status = record.get("status")
    if status is not None and status not in policy["default"]["allowed_statuses"]:
        return False
    if kind in policy.get("always_excluded_types", []):
        return False
    return True


def _relationship_endpoints(record: dict[str, Any]) -> list[str]:
    endpoints = []
    for field in ("from", "to", "source", "target"):
        value = record.get(field)
        if isinstance(value, dict) and isinstance(value.get("id"), str):
            endpoints.append(value["id"])
    return endpoints


def validate_manifest_schema(manifest: dict[str, Any]) -> None:
    schema = load_json(MANIFEST_SCHEMA_PATH)
    try:
        jsonschema.validate(instance=manifest, schema=schema)
    except jsonschema.ValidationError as exc:
        raise ReleaseError(f"release manifest does not satisfy v1 schema: {exc.message}") from exc


def build_release_documents(
    records: dict[str, tuple[dict[str, Any], Path, str]],
    source_sha: str,
    policy: dict[str, Any],
    contract: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    if not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ReleaseError("source SHA must be a full lowercase 40-character Git commit SHA")

    eligible_media_ids = {
        identity for identity, value in records.items()
        if value[0].get("type") == "media_asset" and is_record_public(value[0], policy)
    }
    eligible = {
        identity: value for identity, value in records.items()
        if value[0].get("type") not in {"relationship", "media_asset"}
        and is_record_public(value[0], policy, eligible_media_ids)
    }
    eligible.update({
        identity: value for identity, value in records.items()
        if value[0].get("type") == "media_asset" and identity in eligible_media_ids
    })
    eligible_ids = set(eligible)
    for identity, value in records.items():
        record = value[0]
        if record.get("type") != "relationship" or not is_record_public(record, policy):
            continue
        endpoints = _relationship_endpoints(record)
        if endpoints and all(endpoint in eligible_ids for endpoint in endpoints):
            eligible[identity] = value

    exported = []
    type_counts: dict[str, int] = {}
    schemas: set[tuple[str, int]] = set()
    grammars: set[int] = set()
    for identity in sorted(eligible):
        record, path, body = eligible[identity]
        kind = record.get("type")
        if not isinstance(kind, str):
            raise ReleaseError(f"record has no valid type: {identity}")
        type_counts[kind] = type_counts.get(kind, 0) + 1
        version = record.get("schema_version")
        if type(version) is not int:
            raise ReleaseError(f"record has no integer schema version: {identity}")
        schemas.add((kind, version))
        grammar = record.get("body_grammar_version")
        if grammar is not None:
            if type(grammar) is not int:
                raise ReleaseError(f"invalid body grammar version: {identity}")
            grammars.add(grammar)
        exported.append({
            "id": identity,
            "path": str(path.relative_to(ROOT)) if path.is_absolute() and path.is_relative_to(ROOT) else str(path),
            "record": record,
            "body": body,
        })

    article_count = type_counts.get("article", 0)
    snapshot = {
        "format": "phdnews-markdown-database-export",
        "format_version": 1,
        "source_commit_sha": source_sha,
        "record_count": len(exported),
        "record_type_counts": {key: type_counts[key] for key in sorted(type_counts)},
        "schema_versions": [
            {"record_type": kind, "schema_version": version}
            for kind, version in sorted(schemas)
        ],
        "body_grammar_versions": sorted(grammars),
        "records": exported,
    }
    artifact_bytes = canonical_json(snapshot)
    manifest = {
        "manifest_format": MANIFEST_FORMAT,
        "manifest_version": 1,
        "release_id": f"phdnews-db-{source_sha}",
        "source_commit_sha": source_sha,
        "database_schema_version": 1,
        "export_format": snapshot["format"],
        "export_format_version": snapshot["format_version"],
        "consumer_contract_version": contract["contract_version"],
        "publication_policy_version": policy["policy_version"],
        "publication_state": "validated",
        "artifact": {
            "name": ARTIFACT_NAME,
            "path": ARTIFACT_NAME,
            "media_type": "application/json",
            "sha256": sha256(artifact_bytes),
            "size_bytes": len(artifact_bytes),
        },
        "record_count": len(exported),
        "record_type_counts": snapshot["record_type_counts"],
        "schema_versions": snapshot["schema_versions"],
        "body_grammar_versions": snapshot["body_grammar_versions"],
        "publication": {
            "eligible_article_count": article_count,
            "production_eligible": article_count > 0,
            "drafts_excluded": True,
            "non_publishable_records_excluded": True,
            "policy": "schemas/phdnews/publication-policy-v1.json",
            "media_rights_policy": "only verified or not_applicable permission_status",
        },
        "integrity": {
            "algorithm": "sha256",
            "artifact_sha256": sha256(artifact_bytes),
        },
    }
    validate_manifest_schema(manifest)
    return snapshot, manifest


def require_clean_checkout(source_sha: str) -> None:
    try:
        actual = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all", "--",
             "database/records", "database/relationships", "schemas/phdnews"],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ReleaseError(f"cannot verify the canonical checkout: {exc}") from exc
    if actual != source_sha:
        raise ReleaseError(f"source SHA mismatch: requested {source_sha}, checked out {actual}")
    if dirty:
        raise ReleaseError("canonical database or schema inputs are uncommitted or untracked")


def build(args: argparse.Namespace) -> int:
    require_clean_checkout(args.source_sha)
    errors = content.validate_dataset()
    if errors:
        raise ReleaseError("canonical database validation failed:\n" + "\n".join(errors[:30]))
    records, errors = content.load_dataset()
    if errors:
        raise ReleaseError("canonical database cannot be loaded:\n" + "\n".join(errors[:30]))
    policy = load_json(POLICY_PATH)
    contract = load_json(CONTRACT_PATH)
    snapshot, manifest = build_release_documents(records, args.source_sha, policy, contract)
    artifact_bytes = canonical_json(snapshot)
    manifest_bytes = canonical_json(manifest)
    artifact_path = Path(args.artifact).expanduser().resolve()
    manifest_path = Path(args.manifest).expanduser().resolve()
    if artifact_path == manifest_path:
        raise ReleaseError("artifact and manifest paths must be different")
    for path in (artifact_path, manifest_path):
        path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_bytes(artifact_bytes)
    manifest_path.write_bytes(manifest_bytes)
    print(json.dumps({
        "release_id": manifest["release_id"],
        "source_commit_sha": args.source_sha,
        "artifact_sha256": manifest["artifact"]["sha256"],
        "record_count": manifest["record_count"],
        "eligible_article_count": manifest["publication"]["eligible_article_count"],
        "production_eligible": manifest["publication"]["production_eligible"],
    }, sort_keys=True))
    return 0


def verify(args: argparse.Namespace) -> int:
    artifact_path = Path(args.artifact).expanduser().resolve()
    manifest_path = Path(args.manifest).expanduser().resolve()
    try:
        artifact_bytes = artifact_path.read_bytes()
    except OSError as exc:
        raise ReleaseError(f"cannot read release artifact: {exc}") from exc
    manifest = load_json(manifest_path)
    snapshot = load_json(artifact_path)
    if manifest.get("manifest_format") != MANIFEST_FORMAT or manifest.get("manifest_version") != 1:
        raise ReleaseError("unsupported release manifest format/version")
    validate_manifest_schema(manifest)
    source_sha = manifest.get("source_commit_sha")
    if args.expected_source_sha and source_sha != args.expected_source_sha:
        raise ReleaseError("manifest source SHA does not match the requested source SHA")
    if snapshot.get("source_commit_sha") != source_sha:
        raise ReleaseError("artifact source SHA does not match manifest")
    digest = sha256(artifact_bytes)
    if manifest.get("artifact", {}).get("sha256") != digest:
        raise ReleaseError("artifact SHA-256 does not match manifest")
    if manifest.get("integrity", {}).get("artifact_sha256") != digest:
        raise ReleaseError("integrity digest does not match manifest")
    if manifest.get("artifact", {}).get("size_bytes") != len(artifact_bytes):
        raise ReleaseError("artifact size does not match manifest")
    if manifest.get("record_count") != snapshot.get("record_count"):
        raise ReleaseError("manifest record count does not match artifact")
    if manifest.get("record_type_counts") != snapshot.get("record_type_counts"):
        raise ReleaseError("manifest type counts do not match artifact")
    if manifest.get("schema_versions") != snapshot.get("schema_versions"):
        raise ReleaseError("manifest schema declarations do not match artifact")
    if manifest.get("body_grammar_versions") != snapshot.get("body_grammar_versions"):
        raise ReleaseError("manifest body grammar declarations do not match artifact")
    try:
        project_snapshot(snapshot, load_json(CONTRACT_PATH))
    except ConsumerError as exc:
        raise ReleaseError(f"consumer compatibility validation failed: {exc}") from exc
    print(json.dumps({
        "release_id": manifest.get("release_id"),
        "source_commit_sha": source_sha,
        "artifact_sha256": digest,
        "record_count": snapshot["record_count"],
        "production_eligible": manifest.get("publication", {}).get("production_eligible") is True,
        "status": "verified",
    }, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build_parser = sub.add_parser("build", help="build a validated deterministic release")
    build_parser.add_argument("--source-sha", required=True)
    build_parser.add_argument("--artifact", default=ARTIFACT_NAME)
    build_parser.add_argument("--manifest", default="manifest.json")
    build_parser.set_defaults(func=build)
    verify_parser = sub.add_parser("verify", help="verify a release artifact and manifest")
    verify_parser.add_argument("--artifact", required=True)
    verify_parser.add_argument("--manifest", required=True)
    verify_parser.add_argument("--expected-source-sha")
    verify_parser.set_defaults(func=verify)
    args = parser.parse_args()
    try:
        return args.func(args)
    except (ReleaseError, content.ContentError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
