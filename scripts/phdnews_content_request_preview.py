from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

START_PREFIX = "<!-- phdnews-content-preview:v1 payload_sha256="
END_MARKER = "<!-- /phdnews-content-preview:v1 -->"
BLOCK_PATTERN = re.compile(
    r"<!-- phdnews-content-preview:v1 payload_sha256=[0-9a-f]{64} -->\n.*?\n"
    + re.escape(END_MARKER),
    re.DOTALL,
)
INTERNAL_FIELDS = {
    "id",
    "request_id",
    "expected_base_sha",
    "expected_record_sha256",
    "payload_sha256",
    "git_blob_sha1",
    "sha256",
    "legacy",
}
HIDDEN_TECHNICAL_FIELDS = {"asset_path", "byte_size"}
REFERENCE_LIST_FIELDS = {"author_ids", "category_ids", "tag_ids", "topic_ids", "media_ids"}
REFERENCE_SINGLE_FIELDS = {
    "featured_media_id",
    "profile_media_id",
    "image_id",
    "media_id",
    "parent_id",
}
EXPECTED_REFERENCE_TYPES = {
    "author_ids": "author",
    "category_ids": "category",
    "tag_ids": "tag",
    "topic_ids": "topic",
    "media_ids": "media_asset",
    "featured_media_id": "media_asset",
    "profile_media_id": "media_asset",
    "image_id": "media_asset",
    "media_id": "media_asset",
}


class PreviewError(Exception):
    pass


def canonical_payload_sha256(request: dict[str, Any]) -> str:
    encoded = json.dumps(
        request,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def record_label(record: dict[str, Any]) -> str:
    for key in ("title", "display_name", "name", "original_filename", "key", "slug", "alt_text"):
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    if record.get("type") == "relationship":
        relation = str(record.get("relationship_type") or "relationship")
        return f"{relation} relationship"
    raise PreviewError(
        "A target or referenced record has no human-readable title or name. "
        "Add a readable label before submitting the request."
    )


def resolve_reference(
    record_id: Any,
    records: dict[str, Any],
    field: str,
    expected_type: str | None = None,
) -> str:
    if field == "author_ids":
        guidance = "Choose an existing author by display name."
    elif field in {"category_ids", "tag_ids", "topic_ids"}:
        guidance = "Choose an existing category, tag, or topic by name."
    elif field in {"media_ids", "featured_media_id", "profile_media_id", "image_id", "media_id"}:
        guidance = "Choose an existing media asset by URL or readable filename."
    else:
        guidance = "Choose an existing related record by title or public URL."
    if not isinstance(record_id, str) or record_id not in records:
        raise PreviewError(
            f"A {field.replace('_', ' ')} reference is missing from the canonical database. {guidance}"
        )
    entry = records[record_id]
    record = entry[0] if isinstance(entry, tuple) else entry
    actual_type = record.get("type")
    if expected_type and actual_type != expected_type:
        raise PreviewError(
            f"A {field.replace('_', ' ')} reference points to {actual_type or 'an unknown type'}, "
            f"but {expected_type} is required. {guidance}"
        )
    return record_label(record)


def project_value(key: str | None, value: Any, records: dict[str, Any]) -> Any:
    if value is None:
        return None
    if key == "source_ids" and isinstance(value, list):
        return [
            {name: item[name] for name in ("source", "namespace", "value", "locator") if name in item}
            for item in value if isinstance(item, dict)
        ]
    if key == "references" and isinstance(value, list):
        projected_references = []
        for reference in value:
            if not isinstance(reference, dict):
                continue
            target_id = reference.get("target_id")
            target_type = reference.get("target_type")
            item = {"type": target_type}
            if reference.get("external") is True:
                item["external_reference"] = target_id
            elif isinstance(target_id, str):
                item["record"] = resolve_reference(target_id, records, "references", target_type)
            for name in ("role", "position", "locale", "external"):
                if name in reference:
                    item[name] = reference[name]
            projected_references.append(item)
        return projected_references
    if key in INTERNAL_FIELDS or key in HIDDEN_TECHNICAL_FIELDS:
        return None
    if key and key.endswith("_id") and key not in REFERENCE_SINGLE_FIELDS:
        return None
    if key and key.endswith("_ids") and key not in REFERENCE_LIST_FIELDS:
        return None
    if key in REFERENCE_LIST_FIELDS:
        if not isinstance(value, list):
            raise PreviewError(f"{key.replace('_', ' ')} must be a list of existing records.")
        return [resolve_reference(item, records, key, EXPECTED_REFERENCE_TYPES.get(key)) for item in value]
    if key in REFERENCE_SINGLE_FIELDS:
        return resolve_reference(value, records, key, EXPECTED_REFERENCE_TYPES.get(key))
    if key in {"from", "to"} and isinstance(value, dict):
        return {
            "record": resolve_reference(value.get("id"), records, key, value.get("type")),
            "type": value.get("type"),
        }
    if isinstance(value, dict):
        projected: dict[str, Any] = {}
        for child_key in sorted(value):
            child = project_value(str(child_key), value[child_key], records)
            if child is not None:
                projected[str(child_key)] = child
        return projected
    if isinstance(value, list):
        return [
            item
            for item in (project_value(None, child, records) for child in value)
            if item is not None
        ]
    return value


def _inline(value: Any) -> str:
    return str(value or "").replace("\r", " ").replace("\n", " ").replace("|", "\\|").replace(chr(96), "\\" + chr(96)).strip()


def render_preview(request: dict[str, Any], records: dict[str, Any]) -> str:
    from scripts import phdnews_content_request_validation as request_validation

    validation_rows, validation_errors = request_validation.build_link_media_validation_rows(request, records)
    if validation_errors:
        report = request_validation.format_link_media_validation_report(validation_rows, validation_errors)
        raise PreviewError(
            "Link/media validation failed before branch creation. Correct the named field/reference "
            "and submit a new request_id for the corrected payload. External http(s) links are "
            "syntax-checked only; they are not fetched.\n\n"
            + report
        )
    operation = request.get("operation")
    record_type = request.get("type")
    if operation == "create":
        target_record = request.get("record") or {}
        target = record_label(target_record)
        projection = project_value("record", target_record, records)
    else:
        target_id = request.get("id")
        entry = records.get(target_id) if isinstance(target_id, str) else None
        if entry is None:
            raise PreviewError(
                "The requested existing record could not be resolved. "
                "Use its current public URL or exact title and submit again."
            )
        current_record = entry[0] if isinstance(entry, tuple) else entry
        target = record_label(current_record)
        projection = project_value("patch", request.get("patch") or {}, records)

    preview_data: dict[str, Any] = {"record": projection}
    if request.get("body"):
        body = str(request["body"])
        preview_data["markdown_body"] = {
            "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            "characters": len(body),
            "note": "The complete Markdown body is shown in the submitted Issue form above.",
        }
    payload_yaml = yaml.safe_dump(
        preview_data,
        allow_unicode=True,
        sort_keys=True,
        width=1000,
    ).rstrip()
    fence = chr(96) * 3
    lines = [
        f"{START_PREFIX}{canonical_payload_sha256(request)} -->",
        "### Canonical content preview",
        "",
        f"- Operation: {operation}",
        f"- Record type: {record_type}",
        f"- Target: {target}",
    ]
    if request.get("request_summary"):
        lines.append(f"- Request summary: {_inline(request['request_summary'])}")
    if request.get("reason"):
        lines.append(f"- Reason: {_inline(request['reason'])}")
    if request.get("publication_intent"):
        lines.append(f"- Publication intent: {_inline(request['publication_intent'])}")
    if request.get("existing_reference"):
        lines.append(f"- Existing reference: {_inline(request['existing_reference'])}")
    lines.extend(["", fence + "yaml", payload_yaml, fence, "", "### Link and media validation", ""])
    if validation_rows:
        lines.extend([
            "| Kind | Field | Reference | Status | Detail |",
            "| --- | --- | --- | --- | --- |",
        ])
        for row in validation_rows:
            cells = [
                str(row.get("kind", "")),
                str(row.get("field", "")),
                str(row.get("reference", "")),
                str(row.get("status", "")),
                str(row.get("detail", "")),
            ]
            lines.append("| " + " | ".join(value.replace("|", "\\|").replace("\n", " ") for value in cells) + " |")
    else:
        lines.append("No links or media references to validate.")
    lines.extend(["", END_MARKER])
    return "\n".join(lines)


def replace_preview_block(issue_body: str, preview: str) -> str:
    body = issue_body or ""
    while START_PREFIX in body:
        start = body.find(START_PREFIX)
        end = body.find(END_MARKER, start)
        if end < 0:
            raise PreviewError(
                "The Issue contains an incomplete generated preview block. "
                "Remove the incomplete block and retry the request."
            )
        body = body[:start] + body[end + len(END_MARKER):]
    return body.rstrip() + "\n\n" + preview + "\n"


def verify_preview_block(
    issue_body: str, request: dict[str, Any], records: dict[str, Any], *, require_form: bool = False
) -> None:
    from scripts import phdnews_content_request_validation as request_validation

    form_errors = request_validation.validate_issue_form_payload(
        issue_body or "", request, records, require_form=require_form
    )
    validation_rows, validation_errors = request_validation.build_link_media_validation_rows(request, records)
    if form_errors or validation_errors:
        details = "\n".join(f"- {error}" for error in form_errors[:8])
        report = request_validation.format_link_media_validation_report(validation_rows, validation_errors)
        raise PreviewError(
            "Issue Form or link/media validation failed during preview read-back. "
            "Correct the form or payload and submit a new request_id before writing.\n"
            + details
            + "\n\n"
            + report
        )
    matches = BLOCK_PATTERN.findall(issue_body or "")
    if len(matches) != 1:
        raise PreviewError("The Issue must contain exactly one canonical content preview block.")
    expected = render_preview(request, records)
    if matches[0] != expected:
        raise PreviewError(
            "The generated Issue preview does not match the machine request payload. "
            "Regenerate the preview from the current payload and retry."
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render or verify the human preview for a content-write:v1 request."
    )
    parser.add_argument("--request-file", required=True, help="Path to the strict content-write request JSON.")
    parser.add_argument("--issue-body-file", help="Optional Issue body file to verify against the generated preview.")
    args = parser.parse_args()
    try:
        from scripts import phdnews_content as content_module

        request = json.loads(Path(args.request_file).read_text(encoding="utf-8"))
        records, errors = content_module.load_dataset()
        if errors:
            raise PreviewError(
                "The canonical database cannot resolve preview references: " + "; ".join(errors[:10])
            )
        preview = render_preview(request, records)
        if args.issue_body_file:
            issue_body = Path(args.issue_body_file).read_text(encoding="utf-8")
            verify_preview_block(issue_body, request, records)
            print("canonical preview matches request payload")
        else:
            print(preview)
        return 0
    except (OSError, json.JSONDecodeError, PreviewError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
