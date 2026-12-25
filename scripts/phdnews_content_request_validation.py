"""Field parity and explicit link/media validation for GitHub content-request forms."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from scripts import content_security
from scripts import phdnews_content as content_module
from scripts import phdnews_content_request_preview as content_preview
from scripts import media_asset_manifest


FORM_FIELDS = {
    "operation": "Content operation",
    "entity": "Content type",
    "content_title": "Human-readable title or name",
    "locale": "Locale",
    "summary": "Summary and intended outcome",
    "markdown_body": "Complete Markdown content",
    "author": "Author",
    "taxonomy": "Categories, tags, and topics",
    "related_content": "Related content",
    "media": "Media, captions, alt text, and provenance",
    "sources": "External sources",
    "seo": "SEO metadata",
    "publication_intent": "Publication intent",
    "existing_reference": "Existing record reference",
    "validation_expectation": "Special validation or acceptance notes",
}
FIELD_ORDER = tuple(FORM_FIELDS)
REQUIRED_FIELDS = {"operation", "entity", "content_title", "summary", "publication_intent"}
OPERATION_LABELS = {
    "create": "Create",
    "update": "Update",
    "repair": "Repair",
    "archive": "Archive (logical deletion)",
}
ENTITY_LABELS = {
    "article": "Article",
    "author": "Author",
    "media_asset": "Media asset",
    "category": "Category, tag, or topic",
    "tag": "Category, tag, or topic",
    "topic": "Category, tag, or topic",
    "discussion_entry": "Discussion entry",
    "relationship": "Relationship",
    "page_definition": "Site or presentation configuration",
    "menu": "Site or presentation configuration",
    "icon": "Site or presentation configuration",
    "icon_map": "Site or presentation configuration",
    "migration_exception": "Site or presentation configuration",
    "design_token": "Site or presentation configuration",
    "theme": "Site or presentation configuration",
    "responsive_contract": "Site or presentation configuration",
    "site_setting": "Site or presentation configuration",
    "creative": "Site or presentation configuration",
    "placement": "Site or presentation configuration",
}
PUBLICATION_INTENTS = {
    "draft": "Draft",
    "ready_for_publication": "Ready for publication",
    "update_existing_publication": "Update existing publication",
    "archive": "Archive",
}
MULTI_FIELDS = {"author", "taxonomy", "related_content", "media", "sources"}
INTERNAL_RECORD_ID = re.compile(
    r"(?<![A-Za-z0-9_/:?&=])(?:article|author|media_asset|category|tag|topic|discussion_entry|relationship|"
    r"page_definition|menu|icon|icon_map|migration_exception|design_token|theme|"
    r"responsive_contract|site_setting|creative|placement|source_record):[A-Za-z0-9._-]+(?![A-Za-z0-9._/-])"
)


def _normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value or "").casefold().split())


def _normalize_text(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value or "").split())


def _normalize_markdown(value: str) -> str:
    return unicodedata.normalize("NFKC", value or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def _clean_form_value(value: str) -> str:
    value = (value or "").strip()
    if re.fullmatch(r"_?no response_?", value, re.IGNORECASE):
        return ""
    return value


def parse_issue_form_fields(body: str) -> tuple[dict[str, str] | None, list[str]]:
    """Parse known form headings while preserving ordinary Markdown headings."""
    cleaned = re.sub(
        r"(?ms)^<!-- phdnews-content-preview:v1 payload_sha256=[0-9a-f]{64} -->"
        r".*?^<!-- /phdnews-content-preview:v1 -->\s*",
        "",
        body or "",
    )
    labels = {label: key for key, label in FORM_FIELDS.items()}
    pattern = re.compile(
        r"(?m)^### (?:" + "|".join(re.escape(label) for label in labels) + r")\s*$"
    )
    matches = list(pattern.finditer(cleaned))
    if not matches:
        return None, []

    errors: list[str] = []
    fields: dict[str, str] = {}
    ordered_keys: list[str] = []
    for index, match in enumerate(matches):
        heading = match.group(0)[4:].strip()
        key = labels[heading]
        ordered_keys.append(key)
        if key in fields:
            errors.append(
                f"{FORM_FIELDS[key]} appears more than once. A Markdown body heading "
                "must not exactly reuse an Issue Form field heading; use a different "
                "heading level or wording."
            )
            continue
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(cleaned)
        fields[key] = _clean_form_value(cleaned[start:end])

    if ordered_keys != sorted(ordered_keys, key=FIELD_ORDER.index):
        errors.append("Issue Form sections are out of order; recreate the request from the current content-request template.")
    missing = [key for key in FIELD_ORDER if key not in fields]
    if missing:
        labels_text = ", ".join(FORM_FIELDS[key] for key in missing)
        errors.append(f"Current content-request form is incomplete; missing sections: {labels_text}.")
    for key in REQUIRED_FIELDS:
        if key in fields and not fields[key]:
            errors.append(f"{FORM_FIELDS[key]} is required.")
    return fields, errors


def _entry_values(value: str) -> list[str]:
    entries = []
    for raw in (value or "").splitlines():
        line = re.sub(r"^\s*[-*]\s+", "", raw).strip()
        if not line:
            continue
        if "://" not in line and "," in line:
            entries.extend(part.strip() for part in line.split(",") if part.strip())
        else:
            entries.append(line)
    return entries


def _record_entry(records: dict, record_id: str):
    entry = records.get(record_id)
    if not entry:
        return None, ""
    if isinstance(entry, tuple):
        return entry[0], entry[2] if len(entry) > 2 else ""
    return entry, ""


def _effective_record(request: dict, records: dict):
    operation = request.get("operation")
    if operation == "create":
        return dict(request.get("record") or {}), None, request.get("body") or ""
    current, current_body = _record_entry(records, request.get("id", ""))
    if current is None:
        return {}, None, ""
    target = dict(current)
    target.update(request.get("patch") or {})
    body = request.get("body") if "body" in request else current_body
    return target, current, body or ""


def _aliases(record: dict) -> list[str]:
    values = []
    for key in (
        "title", "display_name", "name", "slug", "route", "url",
        "public_url", "canonical_url", "permalink", "original_filename",
        "source_url", "uri_locator", "alt_text", "caption", "credit",
    ):
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            values.append(value.strip())
    rights = record.get("rights") if isinstance(record.get("rights"), dict) else {}
    permission = rights.get("permission_status")
    if isinstance(permission, str) and permission.strip():
        values.append(permission.strip())
    label = content_preview.record_label(record)
    if label:
        values.insert(0, label)
    return list(dict.fromkeys(values))


def _reference_group(record_id: str, expected_type: str, field: str, records: dict):
    try:
        label = content_preview.resolve_reference(record_id, records, field, expected_type)
    except content_preview.PreviewError as exc:
        return [], str(exc)
    record, _ = _record_entry(records, record_id)
    if record is None:
        return [], f"{field}: unresolved reference {record_id!r}"
    return _aliases(record) or [label], None


def _seo_expected(record: dict, records: dict):
    seo = record.get("seo") or {}
    if not isinstance(seo, dict):
        return {}
    expected = {}
    for key in ("title", "meta_description", "canonical_url"):
        value = seo.get(key)
        if isinstance(value, str) and value.strip():
            expected[key] = value.strip()
    for group in ("open_graph", "twitter"):
        nested = seo.get(group) or {}
        if not isinstance(nested, dict):
            continue
        for key in ("title", "description"):
            value = nested.get(key)
            if isinstance(value, str) and value.strip():
                expected[f"{group}.{key}"] = value.strip()
        image_id = nested.get("image_id")
        if isinstance(image_id, str) and image_id:
            aliases, error = _reference_group(image_id, "media_asset", f"seo.{group}.image_id", records)
            expected[f"{group}.image"] = f"UNRESOLVED:{image_id}" if error else aliases[0]
    breadcrumbs = seo.get("breadcrumbs") or []
    if breadcrumbs:
        expected["breadcrumbs"] = " | ".join(
            f"{item.get('label', '')} — {item.get('url', '')}"
            for item in breadcrumbs if isinstance(item, dict)
        )
    return expected


def _expected_groups(record: dict, records: dict, body: str):
    groups: dict[str, list[list[str]]] = {key: [] for key in MULTI_FIELDS}
    errors: list[str] = []
    prefix_fields = {
        "author": "author",
        "category": "taxonomy",
        "tag": "taxonomy",
        "topic": "taxonomy",
        "media_asset": "media",
        "source_record": "sources",
        "article": "related_content",
        "discussion_entry": "related_content",
        "relationship": "related_content",
        "design_token": "related_content",
        "icon": "related_content",
        "icon_map": "related_content",
        "creative": "related_content",
        "campaign": "related_content",
        "page_definition": "related_content",
        "menu": "related_content",
        "migration_exception": "related_content",
        "theme": "related_content",
        "responsive_contract": "related_content",
        "site_setting": "related_content",
        "placement": "related_content",
    }

    for field, target_id in content_module.reference_fields(record):
        if not isinstance(target_id, str) or ":" not in target_id:
            continue
        prefix = target_id.split(":", 1)[0]
        destination = prefix_fields.get(prefix)
        if not destination:
            errors.append(f"{field}: unsupported canonical reference type {prefix!r}.")
            continue
        aliases, error = _reference_group(target_id, prefix, field, records)
        if error:
            errors.append(error)
        else:
            groups[destination].append(aliases)

    for index, item in enumerate(record.get("references") or []):
        if not isinstance(item, dict):
            errors.append(f"references[{index}]: expected an object")
            continue
        target_id = item.get("target_id")
        target_type = item.get("target_type")
        if not isinstance(target_id, str):
            errors.append(f"references[{index}]: target_id must be a string")
            continue
        if item.get("external") is True:
            destination = "sources" if target_type in {"source", "source_record", "external_source"} else "related_content"
            groups[destination].append([target_id])
            continue
        destination = prefix_fields.get(target_type)
        if not destination:
            errors.append(f"references[{index}]: unsupported target_type {target_type!r}.")
            continue
        aliases, error = _reference_group(target_id, target_type, f"references[{index}]", records)
        if error:
            errors.append(error)
        else:
            groups[destination].append(aliases)

    for match in re.finditer(r"phdnews://media/([A-Za-z0-9._-]+)", body or ""):
        media_id = f"media_asset:{match.group(1)}"
        aliases, error = _reference_group(media_id, "media_asset", "markdown_body", records)
        if error:
            errors.append(error)
        else:
            groups["media"].append(aliases)

    for source_id in record.get("source_ids") or []:
        if isinstance(source_id, dict):
            aliases = [
                str(source_id[key]).strip()
                for key in ("locator", "value", "namespace", "source")
                if source_id.get(key) is not None and str(source_id[key]).strip()
            ]
            if aliases:
                groups["sources"].append(aliases)
        elif isinstance(source_id, str) and source_id.strip():
            groups["sources"].append([source_id.strip()])

    provenance = record.get("provenance") or {}
    if isinstance(provenance, dict):
        for key in ("source_url", "source_urls"):
            value = provenance.get(key)
            if isinstance(value, str) and value.strip():
                groups["sources"].append([value.strip()])
            elif isinstance(value, list):
                groups["sources"].extend(
                    [[item.strip()] for item in value if isinstance(item, str) and item.strip()]
                )

    if record.get("type") == "media_asset":
        aliases = _aliases(record)
        if aliases:
            groups["media"].append(aliases)

    for key in groups:
        unique = []
        seen = set()
        for group in groups[key]:
            marker = tuple(_normalize(value) for value in group)
            if marker not in seen:
                seen.add(marker)
                unique.append(group)
        groups[key] = unique
    return groups, errors

def _simple_expected(request: dict, record: dict, body: str):
    operation = request.get("operation")
    record_type = request.get("type")
    existing_reference = request.get("existing_reference") or ""
    if operation == "create":
        existing_reference = ""
    return {
        "operation": OPERATION_LABELS.get(operation, ""),
        "entity": ENTITY_LABELS.get(record_type, ""),
        "content_title": content_preview.record_label(record),
        "locale": record.get("locale") or "",
        "summary": request.get("request_summary") or "",
        "markdown_body": request.get("body") or "" if "body" in request else "",
        "publication_intent": PUBLICATION_INTENTS.get(request.get("publication_intent"), ""),
        "existing_reference": existing_reference,
        "validation_expectation": request.get("reason") or "",
    }


def _validate_multi_field(key: str, value: str, groups: list[list[str]], errors: list[str]):
    heading = FORM_FIELDS[key]
    entries = _entry_values(value)
    if not groups and not entries:
        return
    if groups and not entries:
        errors.append(f"{heading} is empty, but the machine payload contains references for this field.")
        return
    if entries and not groups:
        errors.append(f"{heading} contains values that are absent from the machine payload.")
        return
    normalized_text = _normalize(value)
    all_aliases = [_normalize(alias) for group in groups for alias in group if alias]
    for index, group in enumerate(groups):
        aliases = [_normalize(alias) for alias in group if alias]
        if aliases and not any(alias in normalized_text for alias in aliases):
            errors.append(
                f"{heading} is missing canonical reference #{index + 1} ({group[0]}). "
                "Add its canonical ID to the request payload or correct the form field."
            )
    for entry in entries:
        normalized_entry = _normalize(entry)
        if not any(alias and alias in normalized_entry for alias in all_aliases):
            errors.append(
                f"{heading} contains {entry!r}, which does not match a canonical payload value. "
                "Use the resolved record name, URL, filename, or metadata from the payload."
            )
    expected_urls = {
        _normalize(alias)
        for group in groups for alias in group
        if isinstance(alias, str) and re.match(r"^https?://", alias, re.IGNORECASE)
    }
    for url in re.findall(r"https?://[^\s<>()]+", value or "", re.IGNORECASE):
        if _normalize(url.rstrip(".,;")) not in expected_urls:
            errors.append(
                f"{heading} contains URL {url!r} that is not present in the canonical payload. "
                "Correct the URL or add the matching canonical source/reference."
            )


def validate_issue_form_payload(
    issue_body: str, request: dict, records: dict, *, require_form: bool = False
) -> list[str]:
    """Return field-level parity errors; legacy non-form issues are not reinterpreted."""
    fields, errors = parse_issue_form_fields(issue_body)
    if fields is None:
        if require_form:
            return [
                "This content: Issue is missing the current Issue Form fields. "
                "Recreate it from .github/ISSUE_TEMPLATE/content_request.yml before submitting a write request."
            ]
        return []
    if errors:
        return errors
    for key, value in fields.items():
        if key == "markdown_body":
            continue
        if INTERNAL_RECORD_ID.search(value or ""):
            errors.append(
                f"{FORM_FIELDS[key]} contains an internal record ID. Use a readable title, URL, filename, or canonical label instead."
            )
    if errors:
        return errors

    record, current, body = _effective_record(request, records)
    if not record:
        return ["The request target could not be resolved for Issue Form reconciliation."]
    simple = _simple_expected(request, record, body)
    for key in (
        "operation", "entity", "content_title", "locale", "summary", "markdown_body",
        "publication_intent", "existing_reference", "validation_expectation",
    ):
        if key in {"operation", "entity", "publication_intent"}:
            supplied = _normalize(fields.get(key, ""))
            expected = _normalize(str(simple.get(key, "")))
        elif key == "markdown_body":
            supplied = _normalize_markdown(fields.get(key, ""))
            expected = _normalize_markdown(str(simple.get(key, "")))
        else:
            supplied = _normalize_text(fields.get(key, ""))
            expected = _normalize_text(str(simple.get(key, "")))
        if supplied != expected:
            errors.append(
                f"{FORM_FIELDS[key]} does not match the machine payload "
                f"(form={fields.get(key, '')!r}, payload={simple.get(key, '')!r}). "
                "Correct the Issue Form value or the corresponding request field."
            )

    groups, group_errors = _expected_groups(record, records, body)
    errors.extend(group_errors)
    for key in MULTI_FIELDS:
        _validate_multi_field(key, fields.get(key, ""), groups.get(key, []), errors)

    seo_expected = _seo_expected(record, records)
    seo_text = fields.get("seo", "")
    seo_lines = [line.strip().lstrip("-* ").strip() for line in seo_text.splitlines() if line.strip()]
    if seo_expected and not seo_lines:
        errors.append("SEO metadata is empty, but the machine payload contains SEO values.")
    if seo_lines and not seo_expected:
        errors.append("SEO metadata contains values absent from the machine payload.")
    aliases = {
        "description": "meta_description",
        "canonical": "canonical_url",
        "canonical_url": "canonical_url",
        "og_title": "open_graph.title",
        "open_graph_title": "open_graph.title",
        "og_description": "open_graph.description",
        "open_graph_description": "open_graph.description",
        "twitter_title": "twitter.title",
        "twitter_description": "twitter.description",
        "og_image": "open_graph.image",
        "twitter_image": "twitter.image",
    }
    seen_seo_keys = set()
    for line in seo_lines:
        key, separator, value = line.partition(":")
        normalized_key = key.strip().casefold().replace(" ", "_")
        normalized_key = aliases.get(normalized_key, normalized_key)
        if not separator or normalized_key not in seo_expected:
            errors.append(
                f"SEO metadata line {line!r} has an unknown key. Use title, description, "
                "canonical_url, open_graph.title/description/image, or twitter.title/description/image."
            )
            continue
        seen_seo_keys.add(normalized_key)
        if _normalize_text(value) != _normalize_text(seo_expected[normalized_key]):
            errors.append(
                f"SEO metadata key {key!r} does not match the canonical payload value. "
                "Correct the key/value pair or update the request seo object."
            )
    for key in seo_expected:
        if key not in seen_seo_keys:
            errors.append(f"SEO metadata is missing {key} from the machine payload.")

    operation = request.get("operation")
    if operation in {"update", "repair", "archive"} and not request.get("existing_reference"):
        errors.append("existing_reference is required for update, repair, and archive form requests.")
    if operation in {"update", "repair", "archive"} and current:
        allowed_existing = {_normalize(value) for value in _aliases(current)}
        if _normalize(request.get("existing_reference") or "") not in allowed_existing:
            errors.append(
                "existing_reference does not identify the canonical target record. "
                "Use its current title, slug, route, or public URL."
            )
    if operation == "create" and request.get("existing_reference"):
        errors.append("existing_reference must be empty for create requests.")
    if operation == "archive" and request.get("publication_intent") != "archive":
        errors.append("Archive requests must use publication_intent=archive.")
    if operation in {"update", "repair"} and request.get("publication_intent") == "archive":
        errors.append("Update/repair requests cannot use publication_intent=archive.")
    if operation == "create" and request.get("publication_intent") == "update_existing_publication":
        errors.append("Create requests cannot use publication_intent=update_existing_publication.")
    return errors


def _markdown_destinations(body: str):
    source = content_security._without_code(body or "")
    definitions = {}
    image_labels = {label.casefold() for label in content_security.IMAGE_REFERENCE.findall(source)}
    for match in content_security.REFERENCE_DEFINITION.finditer(source):
        definitions[match.group(1).casefold()] = match.group(2) or match.group(3) or ""
    destinations = []
    for match in content_security.INLINE_LINK.finditer(source):
        destinations.append((match.group(2) or match.group(3) or "", bool(match.group(1))))
    for match in content_security.IMAGE_REFERENCE.finditer(source):
        destination = definitions.get(match.group(1).casefold())
        if destination:
            destinations.append((destination, True))
    for match in content_security.AUTOLINK.finditer(source):
        destinations.append((match.group(1), False))
    for match in content_security.REFERENCE_DEFINITION.finditer(source):
        label = match.group(1).casefold()
        destinations.append((match.group(2) or match.group(3) or "", label in image_labels))
    seen = set()
    for destination, is_image in destinations:
        marker = (destination, is_image)
        if destination and marker not in seen:
            seen.add(marker)
            yield destination, is_image


def _add_row(rows: list[dict], seen: set, row: dict):
    marker = (row.get("kind"), row.get("field"), row.get("reference"), row.get("status"))
    if marker not in seen:
        seen.add(marker)
        rows.append(row)


def _iter_url_values(value, prefix="record"):
    url_keys = {"url", "source_url", "source_urls", "canonical_url", "uri_locator", "href", "image_url", "external_url", "locator"}
    if isinstance(value, dict):
        for key, child in value.items():
            path = f"{prefix}.{key}"
            if key.casefold() in url_keys and isinstance(child, str) and re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", child):
                yield path, child
            elif key.casefold() == "source_urls" and isinstance(child, list):
                for index, item in enumerate(child):
                    if isinstance(item, str) and re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", item):
                        yield f"{path}[{index}]", item
            else:
                yield from _iter_url_values(child, path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _iter_url_values(child, f"{prefix}[{index}]")


def _url_validation_reason(url: str, user_generated: bool = False):
    try:
        return content_security.validate_url_destination(url, user_generated=user_generated)
    except (TypeError, ValueError) as exc:
        return f"invalid URL syntax: {exc}"


def _validate_media_file(asset: dict, field: str, rows: list[dict], seen: set, errors: set):
    root = Path(content_module.ROOT).resolve()
    identity = asset.get("id")
    build_inputs = media_asset_manifest.media_build_inputs(root, identity, asset) if identity else {}
    candidates = []
    primary_path = build_inputs.get("primary_path")
    if primary_path:
        candidates.append((field, primary_path, asset))
    variant_paths = build_inputs.get("variants") or []
    for index, variant in enumerate(asset.get("variants") or []):
        if not isinstance(variant, dict):
            continue
        path_entry = next((item for item in variant_paths if item.get("index") == index), None)
        if path_entry and path_entry.get("path"):
            candidates.append((f"{field}.variants[{index}]", path_entry["path"], variant))

    if not candidates:
        if asset.get("source_url"):
            _add_row(rows, seen, {
                "kind": "media", "field": f"{field}.local_build_input",
                "reference": content_preview.record_label(asset),
                "status": "warning",
                "detail": "external-only media; source URL syntax is checked but reachability is not fetched",
            })
        else:
            errors.add(f"{field} media record has neither a local build input nor a source_url.")
            _add_row(rows, seen, {
                "kind": "media", "field": f"{field}.local_build_input",
                "reference": content_preview.record_label(asset),
                "status": "error",
                "detail": "no local build input or public source URL is available",
            })
        return

    for candidate_field, relative, metadata in candidates:
        candidate = (root / relative).resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            errors.add(f"{candidate_field} build input {relative!r} escapes the repository root.")
            _add_row(rows, seen, {
                "kind": "media", "field": f"{candidate_field}.local_build_input",
                "reference": relative, "status": "error",
                "detail": "path escapes repository root",
            })
            continue
        if not candidate.is_file():
            errors.add(f"{candidate_field} build input {relative!r} does not exist in the repository.")
            _add_row(rows, seen, {
                "kind": "media", "field": f"{candidate_field}.local_build_input",
                "reference": relative, "status": "error",
                "detail": "file is missing",
            })
            continue
        try:
            data = candidate.read_bytes()
        except OSError as exc:
            errors.add(f"{candidate_field} build input {relative!r} cannot be read ({exc}).")
            _add_row(rows, seen, {
                "kind": "media", "field": f"{candidate_field}.local_build_input",
                "reference": relative, "status": "error",
                "detail": "file cannot be read",
            })
            continue
        checks = []
        if metadata.get("byte_size") is not None and metadata["byte_size"] != len(data):
            checks.append("byte_size mismatch")
        if metadata.get("sha256") and metadata["sha256"] != hashlib.sha256(data).hexdigest():
            checks.append("sha256 mismatch")
        if metadata.get("git_blob_sha1"):
            blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
            if metadata["git_blob_sha1"] != hashlib.sha1(blob).hexdigest():
                checks.append("git_blob_sha1 mismatch")
        if checks:
            errors.add(f"{candidate_field} build input {relative!r} failed integrity checks: {', '.join(checks)}.")
            status = "error"
        else:
            status = "resolved"
        _add_row(rows, seen, {
            "kind": "media", "field": f"{candidate_field}.local_build_input",
            "reference": relative, "status": status,
            "detail": f"{len(data)} bytes; SHA-256 and Git blob checks passed when declared"
            if status == "resolved" else ", ".join(checks),
        })


def _validate_url_field(field: str, url: str, rows: list[dict], seen: set, errors: set, records: dict):
    reason = _url_validation_reason(url)
    detail = "External reachability is not checked by this workflow."
    if reason:
        errors.add(f"{field} URL {url!r} is invalid ({reason}).")
        status = "error"
    elif url.startswith("phdnews://"):
        path = url.split("://", 1)[1].split("#", 1)[0]
        kind, _, identifier = path.partition("/")
        expected_type = {"media": "media_asset"}.get(kind, kind)
        aliases, error = _reference_group(f"{expected_type}:{identifier}", expected_type, field, records)
        if error:
            errors.add(f"{field} typed reference {url!r} does not resolve.")
            status = "error"
        elif "image" in field.casefold() and kind != "media":
            errors.add(f"{field} image reference must target a media_asset.")
            status = "error"
        else:
            status = "resolved"
            detail = aliases[0]
    else:
        try:
            scheme = urlsplit(url).scheme
        except ValueError:
            scheme = ""
        status = "syntax-valid; not fetched" if scheme in {"http", "https"} else "syntax-valid"
    _add_row(rows, seen, {
        "kind": "media" if "image" in field.casefold() else (
            "source" if "source" in field.casefold() or "locator" in field.casefold() else "link"
        ),
        "field": field,
        "reference": url,
        "status": status,
        "detail": detail,
    })


def build_link_media_validation_rows(request: dict, records: dict):
    """Return per-link/per-media rows and fail-closed errors before any branch is created."""
    record, _, body = _effective_record(request, records)
    record_type = request.get("type") or record.get("type") or ""
    rows: list[dict] = []
    errors: set[str] = set()
    seen = set()

    try:
        body_errors = content_security.validate_markdown_body(body, record_type, "markdown_body")
    except (TypeError, ValueError) as exc:
        body_errors = [f"Markdown URL parsing failed: {exc}"]
    for error in body_errors:
        errors.add(error + " Correct the destination or use a typed canonical reference.")
    try:
        reference_errors = content_module.validate_body_links(body, records, "markdown_body")
    except (TypeError, ValueError) as exc:
        reference_errors = [f"Typed-reference parsing failed: {exc}"]
    for error in reference_errors:
        errors.add(error + " Resolve the target record or correct the typed reference.")

    for destination, is_image in _markdown_destinations(body):
        reason = _url_validation_reason(
            destination, user_generated=record_type == "discussion_entry"
        )
        if reason:
            _add_row(rows, seen, {
                "kind": "media" if is_image else "link",
                "field": "markdown_body",
                "reference": destination,
                "status": "error",
                "detail": reason,
            })
            errors.add(
                f"markdown_body reference {destination!r} is invalid ({reason}). "
                "Use a safe http(s) URL or a resolvable phdnews:// typed reference."
            )
            continue
        if destination.startswith("phdnews://"):
            path = destination.split("://", 1)[1].split("#", 1)[0]
            kind, _, identifier = path.partition("/")
            expected_type = {"media": "media_asset"}.get(kind, kind)
            target_id = f"{expected_type}:{identifier}"
            aliases, error = _reference_group(target_id, expected_type, "markdown_body", records)
            if error:
                _add_row(rows, seen, {
                    "kind": "media" if kind == "media" or is_image else "link",
                    "field": "markdown_body",
                    "reference": destination,
                    "status": "error",
                    "detail": "unresolved typed reference",
                })
                errors.add(
                    f"markdown_body typed reference {destination!r} does not resolve. "
                    "Add the target record or correct the ID."
                )
            elif is_image and kind != "media":
                errors.add(
                    f"markdown_body image {destination!r} must target a media_asset via phdnews://media/<id>."
                )
            else:
                _add_row(rows, seen, {
                    "kind": "media" if kind == "media" else "link",
                    "field": "markdown_body",
                    "reference": aliases[0],
                    "status": "resolved",
                    "detail": destination,
                })
        else:
            try:
                scheme = urlsplit(destination).scheme
            except ValueError:
                scheme = ""
            if is_image:
                status = "error"
                detail = "Markdown images must use a resolvable phdnews://media/<id> reference."
                errors.add(
                    f"markdown_body image {destination!r} is not a typed media reference. "
                    "Use phdnews://media/<id>."
                )
            else:
                status = "syntax-valid; not fetched" if scheme in {"http", "https"} else "syntax-valid"
                detail = "External reachability is not checked by this workflow."
            _add_row(rows, seen, {
                "kind": "media" if is_image else "link",
                "field": "markdown_body",
                "reference": destination,
                "status": status,
                "detail": detail,
            })

    media_references = []
    for field, target_id in content_module.reference_fields(record):
        if str(target_id).startswith("media_asset:"):
            media_references.append((field, target_id))
    for index, item in enumerate(record.get("references") or []):
        if isinstance(item, dict) and item.get("target_type") == "media_asset":
            media_references.append((f"references[{index}]", item.get("target_id")))
    for match in re.finditer(r"phdnews://media/([A-Za-z0-9._-]+)", body or ""):
        media_references.append(("markdown_body", f"media_asset:{match.group(1)}"))

    for field, media_id in media_references:
        asset, _ = _record_entry(records, media_id)
        if asset is None or asset.get("type") != "media_asset":
            errors.add(f"{field} media reference {media_id!r} does not resolve to a media_asset record.")
            _add_row(rows, seen, {
                "kind": "media", "field": field, "reference": str(media_id),
                "status": "error", "detail": "missing or wrong record type",
            })
            continue
        _validate_media_file(asset, field, rows, seen, errors)
        rights = asset.get("rights") if isinstance(asset.get("rights"), dict) else {}
        permission = (rights.get("permission_status") or "unknown").casefold()
        if permission in {"restricted", "prohibited", "denied"}:
            status = "error"
            errors.add(
                f"{field} media asset {content_preview.record_label(asset)!r} has restricted rights; "
                "replace it or resolve the permission status before publication."
            )
        elif permission not in {"verified", "cleared", "permitted", "licensed", "approved", "not_applicable"}:
            status = "warning"
        else:
            status = "resolved"
        _add_row(rows, seen, {
            "kind": "media",
            "field": field,
            "reference": content_preview.record_label(asset),
            "status": status,
            "detail": f"rights={permission}; local build input is recorded in the migration manifest",
        })
        for url_field, url in _iter_url_values(asset, prefix=field):
            _validate_url_field(url_field, url, rows, seen, errors, records)

    for index, item in enumerate(record.get("references") or []):
        if not isinstance(item, dict):
            continue
        if item.get("external") is True and isinstance(item.get("target_id"), str):
            _validate_url_field(
                f"references[{index}].target_id", item["target_id"], rows, seen, errors, records
            )
            continue
        target_type = item.get("target_type")
        target_id = item.get("target_id")
        if target_type in {"article", "author", "category", "tag", "topic", "discussion_entry", "relationship"}:
            aliases, error = _reference_group(target_id, target_type, f"references[{index}]", records)
            if error:
                errors.add(error)
                _add_row(rows, seen, {
                    "kind": "link", "field": f"references[{index}]",
                    "reference": str(target_id), "status": "error",
                    "detail": f"unresolved {target_type} reference",
                })
            else:
                _add_row(rows, seen, {
                    "kind": "link", "field": f"references[{index}]",
                    "reference": aliases[0], "status": "resolved",
                    "detail": f"{target_type} reference",
                })
            continue
        if target_type != "source_record":
            if target_type != "media_asset":
                errors.add(f"references[{index}]: unsupported target_type {target_type!r}.")
            continue
        source_id = item.get("target_id")
        aliases, error = _reference_group(source_id, "source_record", f"references[{index}]", records)
        if error:
            errors.add(error)
            _add_row(rows, seen, {
                "kind": "source", "field": f"references[{index}]", "reference": str(source_id),
                "status": "error", "detail": "unresolved source record",
            })
            continue
        source_record, _ = _record_entry(records, source_id)
        _add_row(rows, seen, {
            "kind": "source", "field": f"references[{index}]", "reference": aliases[0],
            "status": "resolved", "detail": source_id,
        })
        for url_field, url in _iter_url_values(source_record, prefix=f"references[{index}]"):
            _validate_url_field(url_field, url, rows, seen, errors, records)

    for url_field, url in _iter_url_values(record):
        _validate_url_field(url_field, url, rows, seen, errors, records)

    if record_type == "media_asset":
        _validate_media_file(record, "record", rows, seen, errors)
        rights = record.get("rights") if isinstance(record.get("rights"), dict) else {}
        permission = (rights.get("permission_status") or "unknown").casefold()
        status = "error" if permission in {"restricted", "prohibited", "denied"} else (
            "resolved" if permission in {"verified", "cleared", "permitted", "licensed", "approved", "not_applicable"} else "warning"
        )
        if status == "error":
            errors.add("The media asset being created has restricted rights; resolve permission before publication.")
        _add_row(rows, seen, {
            "kind": "media", "field": "record",
            "reference": content_preview.record_label(record),
            "status": status,
            "detail": f"rights={permission}; local build input is recorded in the migration manifest",
        })

    return rows, sorted(errors)


def format_link_media_validation_report(rows: list[dict], errors: list[str], *, max_rows: int = 20, max_errors: int = 12) -> str:
    """Format actionable validation evidence for a failed pre-write result comment."""
    lines = ["### Link and media validation", ""]
    if rows:
        lines.extend([
            "| Kind | Field | Reference | Status | Detail |",
            "| --- | --- | --- | --- | --- |",
        ])
        for row in rows[:max_rows]:
            cells = [
                str(row.get("kind", "")),
                str(row.get("field", "")),
                str(row.get("reference", "")),
                str(row.get("status", "")),
                str(row.get("detail", "")),
            ]
            lines.append("| " + " | ".join(
                value.replace("|", "\\|").replace("\n", " ") for value in cells
            ) + " |")
        if len(rows) > max_rows:
            lines.append(f"| … | … | … | … | {len(rows) - max_rows} additional rows omitted |")
    else:
        lines.append("No link or media references were found.")
    if errors:
        lines.extend(["", "Validation errors:"])
        lines.extend(f"- {error}" for error in errors[:max_errors])
        if len(errors) > max_errors:
            lines.append(f"- {len(errors) - max_errors} additional errors omitted.")
    return "\n".join(lines)
