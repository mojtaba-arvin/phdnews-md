#!/usr/bin/env python3
"""Guarded generic create/update operations for canonical PhDNews records.

Every write requires an exact base commit, a clean worktree, and a non-main
feature branch. The caller must open a PR; this module never pushes or commits.
"""
from __future__ import annotations

import copy
import hashlib
import os
import re
import subprocess


RECORD_FOLDERS = {
    "article": "articles",
    "author": "authors",
    "media_asset": "media",
    "discussion_entry": "discussions",
    "category": "taxonomy/categories",
    "tag": "taxonomy/tags",
    "topic": "taxonomy/topics",
    "page_definition": "presentation/page-definitions",
    "menu": "navigation/menus",
    "icon": "design/icons",
    "icon_map": "design/icon-maps",
    "migration_exception": "exceptions",
    "design_token": "design/tokens",
    "theme": "design/themes",
    "responsive_contract": "design/responsive-contracts",
    "site_setting": "site-settings",
    "creative": "advertising/creatives",
    "placement": "advertising/placements",
}
ID_PREFIXES = {"page_definition": "page"}
RELATIONSHIP_FOLDERS = {
    "navigates_to": "navigation",
    "maps_icon": "navigation",
    "uses_design_token": "design",
    "uses_breakpoint": "design",
    "uses_creative": "advertising",
    "uses_font_face": "presentation",
}
RELATIONSHIP_ENDPOINTS = {
    "navigates_to": ("menu", None),
    "maps_icon": ("icon_map", "icon"),
    "uses_design_token": ("theme", "design_token"),
    "uses_breakpoint": ("responsive_contract", "design_token"),
    "uses_creative": ("placement", "creative"),
    "uses_font_face": ("design_token", "media_asset"),
}
IMMUTABLE_FIELDS = {"id", "type", "schema_version", "provenance"}
IMMUTABLE_FIELDS_BY_TYPE = {
    "article": {"slug"},
    "category": {"slug"},
    "tag": {"slug"},
    "topic": {"slug"},
    "page_definition": {"route"},
    "menu": {"location"},
    "icon": {"name"},
    "icon_map": {"name"},
    "design_token": {"token_name"},
    "site_setting": {"key"},
    "placement": {"slot_key"},
    "media_asset": {"asset_path", "checksum"},
    "discussion_entry": {"permalink_key", "parent_id", "thread_root_id", "commented_on_id", "author"},
    "relationship": {"relationship_type", "from", "to"},
}
UNIQUE_FIELDS = {
    "article": {"slug"},
    "category": {"slug"},
    "tag": {"slug"},
    "topic": {"slug"},
    "page_definition": {"route"},
    "menu": {"location"},
    "icon": {"name"},
    "icon_map": {"name"},
    "design_token": {"token_name"},
    "site_setting": {"key"},
    "placement": {"slot_key"},
    "media_asset": {"asset_path"},
    "discussion_entry": {"permalink_key"},
}
SAFE_SUFFIX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
RECORD_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def verify_write_context(content_module, expected_base_sha):
    """Fail closed unless the checkout is clean, exact-base, and non-main."""
    error = content_module.ContentError
    if not isinstance(expected_base_sha, str) or not FULL_SHA.fullmatch(expected_base_sha):
        raise error("expected-base-sha must be a full 40-character lowercase Git commit SHA")

    root = content_module.ROOT.resolve()
    try:
        records_root = content_module.CONTENT.resolve().relative_to(root).as_posix()
        relationships_root = content_module.RELATIONSHIPS.resolve().relative_to(root).as_posix()
    except ValueError as exc:
        raise error("write commands require the canonical repository database roots") from exc

    def git(*args):
        try:
            result = subprocess.run(
                ["git", *args], cwd=root, check=True, capture_output=True, text=True
            )
        except (OSError, subprocess.CalledProcessError) as exc:
            raise error(f"could not verify Git write context: {exc}") from exc
        return result.stdout.strip()

    head = git("rev-parse", "HEAD")
    if head != expected_base_sha:
        raise error(f"stale base: expected {expected_base_sha}, current HEAD is {head}")

    branch = git("branch", "--show-current")
    if not branch or branch in {"main", "master"}:
        raise error("canonical record writes are forbidden on the default/protected branch")

    dirty = git("status", "--porcelain", "--untracked-files=all")
    if dirty:
        raise error("refusing write from a dirty worktree; commit or discard existing changes first")

    return head, branch


def record_path(content_module, kind, record):
    """Return the one canonical path for a typed record; never accept a path."""
    error = content_module.ContentError
    if kind not in content_module.SCHEMA_FILES:
        raise error(f"unsupported record type: {kind}")
    if not isinstance(record, dict) or record.get("type") != kind:
        raise error(f"record.type must equal requested type {kind!r}")

    identity = record.get("id")
    prefix = ID_PREFIXES.get(kind, kind)
    if not isinstance(identity, str) or not identity.startswith(prefix + ":"):
        raise error(f"{kind} stable ID must use the {prefix}: prefix")
    suffix = identity.split(":", 1)[1]
    if not SAFE_SUFFIX.fullmatch(suffix):
        raise error(f"unsafe stable ID suffix for {identity!r}")

    if kind == "relationship":
        relationship_type = record.get("relationship_type")
        folder = RELATIONSHIP_FOLDERS.get(relationship_type)
        endpoints = RELATIONSHIP_ENDPOINTS.get(relationship_type)
        if folder is None or endpoints is None:
            raise error(f"unsupported relationship_type for canonical writes: {relationship_type!r}")
        source, target = record.get("from"), record.get("to")
        if not isinstance(source, dict) or not isinstance(target, dict):
            raise error("relationship writes require typed from and to endpoints")
        for endpoint_name, endpoint in (("from", source), ("to", target)):
            endpoint_type = endpoint.get("type")
            endpoint_id = endpoint.get("id")
            endpoint_prefix = ID_PREFIXES.get(endpoint_type, endpoint_type)
            if endpoint_type not in content_module.SCHEMA_FILES or endpoint_type == "relationship":
                raise error(f"relationship {endpoint_name} endpoint has unsupported type: {endpoint_type!r}")
            if not isinstance(endpoint_id, str) or not endpoint_id.startswith(str(endpoint_prefix) + ":"):
                raise error(f"relationship {endpoint_name} endpoint ID does not match its type")
            if not SAFE_SUFFIX.fullmatch(endpoint_id.split(":", 1)[1]):
                raise error(f"relationship {endpoint_name} endpoint has an unsafe stable ID")
        expected_from, expected_to = endpoints
        if source.get("type") != expected_from:
            raise error(f"{relationship_type} requires from.type={expected_from!r}")
        if expected_to is not None and target.get("type") != expected_to:
            raise error(f"{relationship_type} requires to.type={expected_to!r}")
        if relationship_type == "navigates_to":
            target_type = target.get("type")
            if target_type not in {"article", "category", "tag", "topic", "page_definition"}:
                raise error("navigates_to must target an article, category, tag, topic, or page_definition")
        return content_module.RELATIONSHIPS / folder / f"{suffix}.md"

    folder = RECORD_FOLDERS.get(kind)
    if folder is None:
        raise error(f"no canonical storage mapping for record type: {kind}")
    return content_module.CONTENT / folder / f"{suffix}.md"


def validate_candidate(content_module, record, body, path, existing_id=None):
    """Validate schema, provenance envelope, references, body, and unique keys."""
    schemas, registry = content_module.load_schema_registry()
    errors = content_module.validate_record(record, path, schemas, registry)
    if errors:
        raise content_module.ContentError("\n".join(errors))
    records, load_errors = content_module.load_dataset()
    if load_errors:
        raise content_module.ContentError(
            "dataset cannot be safely indexed:\n" + "\n".join(load_errors[:30])
        )
    identity = record.get("id")
    if identity in records and identity != existing_id:
        errors.append(f"duplicate record ID: {identity}")
    for field in UNIQUE_FIELDS.get(record.get("type"), set()):
        value = record.get(field)
        if value is None:
            continue
        for other_id, (other, _other_path, _other_body) in records.items():
            if other_id != existing_id and other.get(field) == value:
                errors.append(f"duplicate {record.get('type')}.{field}: {value!r} (already used by {other_id})")
                break
    candidate_records = dict(records)
    if existing_id is not None:
        candidate_records[identity] = (record, path, body)
    errors.extend(content_module.validate_references(record, candidate_records, path))
    errors.extend(content_module.validate_body_links(body, candidate_records, path))
    errors.extend(content_module.validate_markdown_body(body, record.get("type", ""), path))
    if errors:
        raise content_module.ContentError("\n".join(errors))
    return records


def command_create(args, content_module):
    head, branch = verify_write_context(content_module, args.expected_base_sha)
    payload = content_module.read_input(args.input)
    record = payload.get("record")
    body = payload.get("body", "")
    if not isinstance(record, dict):
        raise content_module.ContentError("create input requires a record object")
    if not isinstance(body, str):
        raise content_module.ContentError("body must be a string")

    path = record_path(content_module, args.type, record)
    if path.exists():
        raise content_module.ContentError(f"refusing to overwrite existing file: {path}")
    validate_candidate(content_module, record, body, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content_module.serialize_document(record, body), encoding="utf-8", newline="\n")
    print(content_module.json.dumps({
        "action": "created",
        "id": record["id"],
        "path": str(path.relative_to(content_module.ROOT)),
        "expected_base_sha": head,
        "branch": branch,
    }, ensure_ascii=False))


def command_update(args, content_module):
    head, branch = verify_write_context(content_module, args.expected_base_sha)
    payload = content_module.read_input(args.input)
    patch = payload.get("patch")
    if not isinstance(patch, dict):
        raise content_module.ContentError("update input requires a patch object")
    if not patch and "body" not in payload:
        raise content_module.ContentError("update requires a non-empty patch or a body replacement")
    if "body" in payload and not isinstance(payload["body"], str):
        raise content_module.ContentError("body must be a string")

    records, load_errors = content_module.load_dataset()
    if load_errors:
        raise content_module.ContentError(
            "dataset cannot be safely indexed:\n" + "\n".join(load_errors[:30])
        )
    if args.id not in records:
        raise content_module.ContentError(f"record not found: {args.id}")

    existing, path, existing_body = records[args.id]
    kind = existing.get("type")
    canonical_path = record_path(content_module, kind, existing)
    if path.resolve() != canonical_path.resolve():
        raise content_module.ContentError(
            f"record is not stored at its canonical path; refusing implicit move: {path}"
        )

    if args.expected_record_sha256:
        if not RECORD_SHA256.fullmatch(args.expected_record_sha256):
            raise content_module.ContentError("expected-record-sha256 must be 64 lowercase hex characters")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != args.expected_record_sha256:
            raise content_module.ContentError(
                f"stale record: expected {args.expected_record_sha256}, current {actual}"
            )

    immutable = IMMUTABLE_FIELDS | IMMUTABLE_FIELDS_BY_TYPE.get(kind, set())
    changed_immutable = sorted(key for key in patch if key in immutable)
    if changed_immutable:
        raise content_module.ContentError(
            "update cannot change immutable identity/provenance fields: " + ", ".join(changed_immutable)
        )

    updated = copy.deepcopy(existing)
    updated.update(patch)
    body = payload.get("body", existing_body)
    validate_candidate(content_module, updated, body, path, existing_id=args.id)

    path.write_text(content_module.serialize_document(updated, body), encoding="utf-8", newline="\n")
    print(content_module.json.dumps({
        "action": "updated",
        "id": args.id,
        "path": str(path.relative_to(content_module.ROOT)),
        "expected_base_sha": head,
        "branch": branch,
    }, ensure_ascii=False))


def find_inbound_references(content_module, target_id, records=None):
    """Return every typed-record, generic-envelope, and Markdown reference into one target."""
    if records is None:
        records, errors = content_module.load_dataset()
        if errors:
            raise content_module.ContentError(
                "dataset cannot be safely indexed for deletion: " + "; ".join(errors[:30])
            )
    inbound = []
    for source_id, (record, path, body) in records.items():
        if source_id == target_id:
            continue
        for field, referenced_id in content_module.reference_fields(record):
            if referenced_id == target_id:
                inbound.append({
                    "source_id": source_id,
                    "source_path": str(path.relative_to(content_module.ROOT)),
                    "field": field,
                })
        for reference in record.get("references", []) or []:
            if isinstance(reference, dict) and reference.get("target_id") == target_id:
                inbound.append({
                    "source_id": source_id,
                    "source_path": str(path.relative_to(content_module.ROOT)),
                    "field": "references.target_id",
                })
        pattern = re.compile(r'\]\(phdnews://([^ )\s]+)(?:\s+"[^"]*")?\)')
        target_types = {"tag": "tag", "category": "category", "article": "article", "media": "media_asset"}
        for match in pattern.finditer(body or ""):
            parsed = re.fullmatch(
                r"phdnews://([a-z][a-z0-9_-]*)/([A-Za-z0-9._-]+)(?:#[A-Za-z0-9._:-]+)?",
                match.group(1),
            )
            if parsed:
                kind, suffix = parsed.groups()
                expected_type = target_types.get(kind)
                if expected_type and f"{expected_type}:{suffix}" == target_id:
                    inbound.append({
                        "source_id": source_id,
                        "source_path": str(path.relative_to(content_module.ROOT)),
                        "field": "markdown_body.internal_link",
                    })
    return sorted(inbound, key=lambda item: (item["source_id"], item["field"], item["source_path"]))


def command_delete(args, content_module):
    """Archive reversibly or physically delete only an unreferenced, approved record."""
    head, branch = verify_write_context(content_module, args.expected_base_sha)
    payload = content_module.read_input(args.input)
    if not isinstance(payload, dict):
        raise content_module.ContentError("delete input must be an object")
    records, load_errors = content_module.load_dataset()
    if load_errors:
        raise content_module.ContentError(
            "dataset cannot be safely indexed: " + "; ".join(load_errors[:30])
        )
    if args.id not in records:
        raise content_module.ContentError(f"record not found: {args.id}")
    existing, path, body = records[args.id]
    canonical_path = record_path(content_module, existing.get("type"), existing)
    if path.resolve() != canonical_path.resolve():
        raise content_module.ContentError(
            f"record is not stored at its canonical path; refusing implicit move: {path}"
        )
    if not RECORD_SHA256.fullmatch(args.expected_record_sha256):
        raise content_module.ContentError("expected-record-sha256 must be 64 lowercase hex characters")
    actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual_sha != args.expected_record_sha256:
        raise content_module.ContentError(
            f"stale record: expected {args.expected_record_sha256}, current {actual_sha}"
        )

    if args.mode == "logical":
        updated = copy.deepcopy(existing)
        updated["status"] = "archived"
        validate_candidate(content_module, updated, body, path, existing_id=args.id)
        path.write_text(content_module.serialize_document(updated, body), encoding="utf-8", newline="\\n")
        action = "archived"
    else:
        approval = payload.get("approval")
        owner_id = os.environ.get("GITHUB_REPOSITORY_OWNER_ID", "")
        if (
            not isinstance(approval, dict)
            or approval.get("confirm_physical_delete") is not True
            or not approval.get("approval_comment_id")
            or approval.get("request_id") != args.request_id
            or approval.get("payload_sha256") != args.payload_sha256
            or approval.get("expected_base_sha") != args.expected_base_sha
            or not owner_id
            or str(approval.get("approved_by_id", "")) != owner_id
        ):
            raise content_module.ContentError(
                "physical deletion requires a separate owner-authored content-delete-approval:v1 comment"
            )
        inbound = find_inbound_references(content_module, args.id, records)
        if inbound:
            details = "; ".join(
                f"{item['source_id']} ({item['field']})" for item in inbound[:20]
            )
            raise content_module.ContentError(
                "physical deletion is blocked by inbound references: " + details
            )
        path.unlink()
        action = "deleted"

    print(content_module.json.dumps({
        "action": action,
        "id": args.id,
        "request_id": args.request_id,
        "payload_sha256": args.payload_sha256,
        "path": str(path.relative_to(content_module.ROOT)),
        "expected_base_sha": head,
        "branch": branch,
        "record_sha256": actual_sha,
        "inbound_references": 0 if args.mode == "physical" else None,
    }, ensure_ascii=False))


def add_write_commands(subparsers, content_module):
    create = subparsers.add_parser(
        "create", help="Create any supported canonical record on a clean feature branch"
    )
    create.add_argument("--type", required=True, choices=sorted(content_module.SCHEMA_FILES))
    create.add_argument("--expected-base-sha", required=True)
    create.add_argument("--input", required=True, help="JSON file path, or - for stdin")
    create.set_defaults(func=lambda args: command_create(args, content_module))

    update = subparsers.add_parser(
        "update", help="Update a canonical record with identity and provenance protection"
    )
    update.add_argument("--id", required=True)
    update.add_argument("--expected-base-sha", required=True)
    update.add_argument("--expected-record-sha256")
    update.add_argument("--input", required=True, help="JSON patch file path, or - for stdin")
    update.set_defaults(func=lambda args: command_update(args, content_module))

    delete = subparsers.add_parser(
        "delete", help="Archive or guardedly delete a canonical record on a clean feature branch"
    )
    delete.add_argument("--id", required=True)
    delete.add_argument("--expected-base-sha", required=True)
    delete.add_argument("--expected-record-sha256", required=True)
    delete.add_argument("--request-id", required=True)
    delete.add_argument("--payload-sha256", required=True)
    delete.add_argument("--mode", required=True, choices=["logical", "physical"])
    delete.add_argument("--input", required=True, help="JSON approval metadata file")
    delete.set_defaults(func=lambda args: command_delete(args, content_module))
