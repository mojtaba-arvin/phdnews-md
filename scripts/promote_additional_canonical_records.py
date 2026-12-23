#!/usr/bin/env python3
"""Promote navigation, advertising, media, icon, site-setting, and design data."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import mimetypes
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from promote_build_markdown_records import (
    json_bytes, load_schema_registry, markdown_document, normalize_uri,
    parse_frontmatter, source_provenance, validate_record,
)
from validate_content_media_fallbacks import validate as validate_media_fallbacks


SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"
BUILD_COMMIT = "31e75b2f20d89b7b19db34a005246ea83cd8fae3"
MEDIA_COMMIT = "6584e2c43e3fb81e7c1d1195af5d415eee057870"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def stable_suffix(value: str, length: int = 20) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:length]


def slug(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return value or stable_suffix(str(value), 12)


def git_blob_sha1(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def build_vazir_font_records(root: Path, manifest: dict) -> tuple[list[dict], dict[str, dict], list[str]]:
    errors: list[str] = []
    source = manifest.get("source", {})
    license_info = manifest.get("license", {})
    license_path = root / str(license_info.get("file", ""))
    if source.get("repository") != "rastikerdar/vazirmatn" or source.get("tag_signature") != "unsigned":
        errors.append("Vazir source pin or unsigned-tag status is missing")
    if not license_path.is_file():
        errors.append("Vazir OFL license file is missing")
    else:
        license_text = license_path.read_text(encoding="utf-8")
        if "SIL OPEN FONT LICENSE Version 1.1" not in license_text or license_info.get("name") != "SIL Open Font License 1.1":
            errors.append("Vazir OFL 1.1 license text does not match the manifest")
    sums_path = root / str(manifest.get("sha256_manifest", ""))
    expected_sums = {}
    if not sums_path.is_file():
        errors.append("Vazir SHA-256 manifest is missing")
    else:
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            parts = line.split(maxsplit=1)
            if len(parts) == 2:
                expected_sums[parts[1].strip()] = parts[0]
    records: list[dict] = []
    files_by_name: dict[str, dict] = {}
    for face in manifest.get("faces", []):
        variants = []
        for item in face.get("files", []):
            relative_path = item.get("path", "")
            path = root / relative_path
            if not path.is_file():
                errors.append(f"Vazir font file is missing: {relative_path}")
                continue
            data = path.read_bytes()
            actual_sha256 = hashlib.sha256(data).hexdigest()
            actual_blob_sha1 = git_blob_sha1(path)
            if len(data) != item.get("byte_size"):
                errors.append(f"Vazir font byte-size mismatch: {relative_path}")
            if actual_sha256 != item.get("sha256") or expected_sums.get(path.name) != actual_sha256:
                errors.append(f"Vazir font SHA-256 mismatch: {relative_path}")
            if actual_blob_sha1 != item.get("git_blob_sha1"):
                errors.append(f"Vazir font Git blob SHA-1 mismatch: {relative_path}")
            variants.append({
                "rendition": item.get("format"),
                "asset_path": relative_path,
                "mime_type": item.get("mime_type"),
                "byte_size": len(data),
                "git_blob_sha1": actual_blob_sha1,
                "sha256": actual_sha256,
            })
            files_by_name[path.name] = {
                **item,
                "asset_path": relative_path,
                "media_asset_id": face.get("media_asset_id"),
                "face_name": face.get("name"),
            }
        primary = next((item for item in face.get("files", []) if item.get("format") == "woff2"), None)
        if not primary:
            errors.append(f"Vazir face has no preferred WOFF2 rendition: {face.get('name')}")
            continue
        records.append({
            "id": face["media_asset_id"],
            "type": "media_asset",
            "schema_version": 1,
            "media_type": "font",
            "asset_path": primary["path"],
            "original_filename": Path(primary["path"]).name,
            "mime_type": primary["mime_type"],
            "byte_size": primary["byte_size"],
            "git_blob_sha1": primary["git_blob_sha1"],
            "sha256": primary["sha256"],
            "source_url": primary["source_url"],
            "variants": variants,
            "rights": {
                "license": license_info["name"],
                "owner": license_info["copyright"],
                "permission_status": "verified",
                "notes": "Unmodified OFL-licensed font binaries. Exact license text is included with the assets; the upstream tag is unsigned and the source commit plus file digests are pinned.",
            },
            "provenance": {
                "origin": "editorial",
                "recorded_at": manifest["recorded_at"],
                "source_repository": source["repository"],
                "source_commit": source["commit"],
                "source_path": "dist/" + Path(primary["path"]).name,
                "extractor_version": "phdnews-font-asset-vendor/1",
                "mapping_rule_version": "font-family-to-media-asset/1",
                "notes": [
                    "Upstream tag: v30.1.0; tag signature is unsigned.",
                    "All four variants match upstream Git blob SHA-1 values and independently verified SHA-256 digests.",
                    "Only the Regular and Bold faces are referenced by the preserved site configuration.",
                ],
            },
        })
    if len(records) != 2 or len(files_by_name) != 8:
        errors.append(f"Vazir manifest must produce two faces and eight binary variants; found {len(records)} faces and {len(files_by_name)} files")
    return records, files_by_name, errors


def media_type_for_mime(mime_type: str | None) -> str:
    value = (mime_type or "").lower()
    if value.startswith("image/"):
        return "image"
    if value.startswith("video/"):
        return "video"
    if value.startswith("audio/"):
        return "audio"
    if "font" in value or value in {"application/x-font-ttf", "application/vnd.ms-fontobject"}:
        return "font"
    if value in {"application/pdf", "application/epub+zip"}:
        return "document"
    return "other"


def dimension_from_path(path: str) -> tuple[int | None, int | None, str | None]:
    match = re.search(r"/(\d{2,5})x(\d{2,5})/", path)
    if not match:
        return None, None, None
    return int(match.group(1)), int(match.group(2)), match.group(1) + "x" + match.group(2)


def resolve_js_value(expression: str, constants: dict[str, str], seen: set[str] | None = None):
    raw = expression.strip().rstrip(",").strip()
    seen = seen or set()
    if raw in seen:
        return raw
    if raw in constants:
        return resolve_js_value(constants[raw], constants, seen | {raw})
    if "process.env.SITE_URL" in raw:
        template = re.search(re.escape(chr(96)) + r"(.*?)" + re.escape(chr(96)), raw)
        if template:
            value = template.group(1)
            for name in re.findall(r"\$\{([A-Za-z0-9_]+)\}", value):
                placeholder = "$" + "{" + name + "}"
                value = value.replace(placeholder, str(resolve_js_value(name, constants, seen)))
            return value
    if raw.startswith(chr(96)) and raw.endswith(chr(96)):
        value = raw[1:-1]
        for name in re.findall(r"\$\{([A-Za-z0-9_]+)\}", value):
            placeholder = "$" + "{" + name + "}"
            value = value.replace(placeholder, str(resolve_js_value(name, constants, seen)))
        return value
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in {"'", '"'}:
        return raw[1:-1]
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    if re.fullmatch(r"-?\d+\.\d+", raw):
        return float(raw)
    if raw in {"true", "false"}:
        return raw == "true"
    return raw


def parse_site_metadata(config: str) -> tuple[dict, dict]:
    constants = {
        name: value.strip()
        for name, value in re.findall(r"(?m)^\s*const\s+([A-Za-z0-9_]+)\s*=\s*(.+?);\s*$", config)
    }
    block = re.search(r"siteMetadata\s*:\s*\{(.*?)\n\s*\}\s*,", config, re.S)
    if not block:
        raise ValueError("gatsby-config.js has no parseable siteMetadata object")
    settings, expressions = {}, {}
    for line in block.group(1).splitlines():
        match = re.match(r"\s*([A-Za-z0-9_]+)\s*:\s*(.+?)\s*,?\s*$", line)
        if not match:
            continue
        key, expression = match.groups()
        expressions[key] = expression
        settings[key] = resolve_js_value(expression, constants)
    return settings, {"constants": constants, "expressions": expressions}


def token_category(name: str, value: str) -> str:
    n, v = name.lower(), value.lower()
    if "breakpoint" in n:
        return "breakpoint"
    if "z-index" in n or "z_index" in n:
        return "z_index"
    if "shadow" in n:
        return "shadow"
    if "radius" in n:
        return "radius"
    if "border" in n:
        return "border"
    if any(x in n for x in ("color", "background", "foreground")) or re.search(r"#[0-9a-f]{3,8}\b|rgba?\(|hsla?\(", v):
        return "color"
    if any(x in n for x in ("font", "fs-", "fw-", "line-height")):
        return "typography"
    if any(x in n for x in ("margin", "padding", "gap", "spacing")):
        return "spacing"
    if any(x in n for x in ("width", "height", "size", "container")):
        return "sizing"
    return "other"


def token_value_type(name: str, value: str, category: str) -> str:
    n, v = name.lower(), value.lower()
    if "font-family" in n or n.startswith("font-family"):
        return "font_family"
    if "font-weight" in n or ".fw-" in n or n.startswith("fw-"):
        return "font_weight"
    if "font-size" in n or ".fs-" in n or n.startswith("fs-"):
        return "font_size"
    if category == "breakpoint" or re.fullmatch(r"-?\d+(?:\.\d+)?(?:px|rem|em|vh|vw|%)", v):
        return "length"
    if category == "color":
        return "color"
    if re.fullmatch(r"-?\d+(?:\.\d+)?", v):
        return "number"
    if category == "shadow":
        return "shadow"
    return "string"


def extract_design_tokens() -> tuple[list[dict], list[str], int, int]:
    files = []
    for part in ("styles-part-001.json", "styles-part-002.json", "styles-part-003.json"):
        files.extend(load_json(ROOT / "migration/snapshots/source" / part).get("files", []))
    unique_files = {item["path"]: item for item in files}
    collected: dict[str, dict] = {}

    def add(name: str, value: str, source_path: str, line: int, selector: str, kind: str):
        category = token_category(name, value)
        value_type = token_value_type(name, value, category)
        token_name = re.sub(r"[^a-zA-Z0-9_.-]+", "-", name).strip("-").lower()
        token_name = token_name or "unnamed-" + stable_suffix(source_path + selector, 12)
        existing = collected.get(token_name)
        if existing and existing["value"] != value:
            token_name += "-" + stable_suffix(source_path + ":" + str(line) + ":" + value, 8)
            existing = collected.get(token_name)
        if existing:
            existing["legacy"]["source_locations"].append(
                {"source_path": source_path, "line": line, "selector": selector, "kind": kind}
            )
            return
        collected[token_name] = {
            "id": "design_token:" + token_name,
            "type": "design_token",
            "schema_version": 1,
            "token_name": token_name,
            "category": category,
            "value_type": value_type,
            "value": value,
            "source_selector": selector,
            "provenance": source_provenance(source_path),
            "legacy": {
                "source_locations": [{"source_path": source_path, "line": line, "selector": selector, "kind": kind}],
                "extraction_rule": kind,
            },
        }

    breakpoints = set()
    application_files = {
        path: item for path, item in unique_files.items()
        if "/fontawesome6/" not in path and "/ico/" not in path
    }
    for path, item in sorted(application_files.items()):
        content = item.get("content") or ""
        for line_no, line in enumerate(content.splitlines(), 1):
            stripped = line.lstrip()
            if stripped.startswith(("//", "/*", "*")):
                continue
            sass = re.match(r"\s*\$([A-Za-z0-9_-]+)\s*:\s*([^;]+);", line)
            if sass:
                add("sass." + sass.group(1), sass.group(2).strip(), path, line_no, "$" + sass.group(1), "sass_variable")
            css_var = re.match(r"\s*--([A-Za-z0-9_-]+)\s*:\s*([^;]+);", line)
            if css_var:
                add("css." + css_var.group(1), css_var.group(2).strip(), path, line_no, "--" + css_var.group(1), "css_custom_property")
            for mode, number, unit in re.findall(r"\b(max|min)-width\s*:\s*([0-9]+(?:\.[0-9]+)?)(px|rem|em)\b", line):
                breakpoint = f"{mode}-width-{number}{unit}"
                breakpoints.add(breakpoint)
                add("breakpoint." + breakpoint, number + unit, path, line_no, "@media " + mode + "-width", "media_query_breakpoint")
            for family in re.findall(r"font-family\s*:\s*([^;{}]+);", line):
                value = family.strip().strip("'\"")
                if value:
                    add("font-family." + slug(value), value, path, line_no, "font-family", "font_family")
    return [collected[key] for key in sorted(collected)], sorted(breakpoints), len(unique_files), len(application_files)


def load_core_registry() -> tuple[dict[str, dict], dict[str, dict]]:
    records_by_id, route_map = {}, {}
    for path in (ROOT / "content").rglob("*.md"):
        record, _ = parse_frontmatter(path)
        record_id = record.get("id")
        if not isinstance(record_id, str):
            continue
        records_by_id[record_id] = record
        kind = record.get("type")
        if kind in {"category", "tag"} and record.get("uri_locator"):
            route_map[normalize_uri(record["uri_locator"])] = {"id": record_id, "type": kind}
            for alias in record.get("aliases", []):
                if isinstance(alias, str) and alias.startswith("/"):
                    route_map[normalize_uri(alias)] = {"id": record_id, "type": kind}
        elif kind == "article" and record.get("route"):
            route_map[normalize_uri(record["route"])] = {"id": record_id, "type": kind}
        elif kind == "discussion_entry" and record.get("permalink_key"):
            route_map[normalize_uri("/status/" + str(record["permalink_key"]) + "/")] = {"id": record_id, "type": kind}
        elif kind == "source_record" and record.get("uri_locator"):
            route_map[normalize_uri(record["uri_locator"])] = {"id": record_id, "type": kind}
        elif kind == "page_definition" and record.get("route"):
            route_map[normalize_uri(record["route"])] = {"id": record_id, "type": kind}
    return records_by_id, route_map


def build_content_media_records(fallback_report: dict, remote_report: dict) -> tuple[list[dict], dict, list[str], dict]:
    batches_dir = ROOT / "migration/reports/content-media-batches"
    occurrences: dict[str, dict] = {}
    for batch_path in sorted(batches_dir.glob("batch-*.json")):
        batch = load_json(batch_path)
        for item in batch.get("assets", []):
            source_path = item.get("source_repo_path")
            if not source_path:
                continue
            prior = occurrences.get(source_path)
            if prior and prior.get("source_path_status") != item.get("source_path_status"):
                raise ValueError(f"conflicting source media status for {source_path}")
            occurrences.setdefault(source_path, item)

    fallback_by_missing: dict[str, list[dict]] = defaultdict(list)
    for fallback in fallback_report.get("fallbacks", []):
        missing_source_path = fallback.get("missing_source_path")
        if isinstance(missing_source_path, str) and missing_source_path:
            fallback_by_missing[missing_source_path].append(fallback)
    grouped: dict[str, dict] = defaultdict(lambda: {"exact": [], "missing": []})
    errors = []
    for source_path, item in occurrences.items():
        match = re.search(r"docs/i/([^/]+)/", source_path)
        media_id = match.group(1) if match else "path-" + stable_suffix(source_path, 16)
        group = grouped[media_id]
        status = item.get("source_path_status")
        if status == "found":
            destination = ROOT / "migration/assets/legacy/phdnews-m" / source_path
            if not destination.is_file():
                errors.append(f"missing destination media file: {destination.relative_to(ROOT)}")
                continue
            actual_sha = git_blob_sha1(destination)
            expected_sha = item.get("source_git_blob_sha")
            if not expected_sha or actual_sha != expected_sha:
                errors.append(f"source/destination Git blob mismatch: {source_path}")
                continue
            width, height, rendition = dimension_from_path(source_path)
            group["exact"].append({
                "source_path": source_path, "asset_path": str(destination.relative_to(ROOT)),
                "source_url": item.get("url"),
                "mime_type": mimetypes.guess_type(source_path)[0] or "application/octet-stream",
                "byte_size": destination.stat().st_size, "git_blob_sha1": actual_sha,
                "width": width, "height": height, "rendition": rendition or "original",
            })
        elif status == "missing":
            fallback_options = fallback_by_missing.get(source_path, [])
            if not fallback_options:
                errors.append(f"missing media path has no documented fallback: {source_path}")
                continue
            verified_options = []
            for fallback in fallback_options:
                destination = ROOT / fallback["fallback_destination_path"]
                if not destination.is_file() or git_blob_sha1(destination) != fallback["destination_blob_sha"]:
                    errors.append(f"fallback Git blob mismatch: {fallback['fallback_destination_path']}")
                    continue
                width, height, rendition = dimension_from_path(source_path)
                verified_options.append({
                    **fallback, "width": width, "height": height,
                    "rendition": rendition or fallback.get("rendition"),
                })
            if len(verified_options) != len(fallback_options):
                continue
            base_options = [
                item for item in verified_options
                if item.get("disposition") != "generated_jpeg_derivative"
            ]
            generated_options = [
                item for item in verified_options
                if item.get("disposition") == "generated_jpeg_derivative"
            ]
            if len(base_options) != 1 or len(generated_options) > 1:
                errors.append(
                    f"expected one same-identity fallback and at most one generated JPEG derivative: {source_path}"
                )
                continue
            base = base_options[0]
            generated = generated_options[0] if generated_options else None
            if generated and (
                generated.get("fallback_source_path") != base.get("fallback_source_path")
                or generated.get("source_blob_sha") != base.get("destination_blob_sha")
                or generated.get("browser_coverage") != "all_browsers"
                or generated.get("mime_type") != "image/jpeg"
                or generated.get("width") != width
                or generated.get("height") != height
                or generated.get("disposition") != "generated_jpeg_derivative"
            ):
                errors.append(f"generated JPEG derivative does not match its WebP source fallback: {source_path}")
                continue
            group["missing"].append({
                "base": base,
                "generated": generated,
                "missing_source_path": source_path,
                "occurrences": base["occurrences"],
                "fallback_source_path": base["fallback_source_path"],
                "width": width,
                "height": height,
                "rendition": base["rendition"],
            })
        else:
            errors.append(f"unknown source media path status {status!r}: {source_path}")

    records, url_to_id = [], {}
    for media_id, group in sorted(grouped.items()):
        exact = sorted(group["exact"], key=lambda x: (x["rendition"], x["asset_path"]))
        missing = sorted(group["missing"], key=lambda x: x["missing_source_path"])
        if not exact and not missing:
            continue
        variants = []
        for item in exact:
            variants.append({
                "rendition": item["rendition"], "asset_path": item["asset_path"],
                "mime_type": item["mime_type"], "byte_size": item["byte_size"],
                "git_blob_sha1": item["git_blob_sha1"],
                **({"width": item["width"]} if item["width"] else {}),
                **({"height": item["height"]} if item["height"] else {}),
            })
            if item.get("source_url"):
                url_to_id[item["source_url"]] = "media_asset:" + media_id
        for item in missing:
            base = item["base"]
            fallback_path = base["fallback_destination_path"]
            variants.append({
                "rendition": item["rendition"] + "-same-identity-fallback",
                "asset_path": fallback_path,
                "mime_type": mimetypes.guess_type(fallback_path)[0] or "application/octet-stream",
                "byte_size": base["size_bytes"], "git_blob_sha1": base["destination_blob_sha"],
                **({"width": item["width"]} if item["width"] else {}),
                **({"height": item["height"]} if item["height"] else {}),
            })
            generated = item["generated"]
            if generated:
                generated_path = generated["fallback_destination_path"]
                variants.append({
                    "rendition": item["rendition"] + "-generated-jpeg-fallback",
                    "asset_path": generated_path,
                    "mime_type": generated.get("mime_type") or mimetypes.guess_type(generated_path)[0] or "application/octet-stream",
                    "byte_size": generated["size_bytes"],
                    "git_blob_sha1": generated["destination_blob_sha"],
                    "sha256": generated["destination_sha256"],
                    "width": generated["width"],
                    "height": generated["height"],
                })
        primary = next((x for x in exact if x["rendition"] in {"1280x720", "1280x1280", "640x360"} and x["mime_type"] == "image/jpeg"), None)
        primary = primary or next((x for x in exact if x["mime_type"] == "image/jpeg"), None) or (exact[0] if exact else None)
        if primary is None:
            fallback_group = next((item for item in missing if item["generated"]), missing[0])
            fallback = fallback_group["generated"] or fallback_group["base"]
            primary_path, primary_sha, primary_size = fallback["fallback_destination_path"], fallback["destination_blob_sha"], fallback["size_bytes"]
            primary_mime = fallback.get("mime_type") or mimetypes.guess_type(primary_path)[0] or "application/octet-stream"
            primary_url = "https://phdnews.github.io/m/" + fallback_group["fallback_source_path"].removeprefix("docs/")
            primary_width, primary_height = fallback_group["width"], fallback_group["height"]
        else:
            primary_path, primary_sha = primary["asset_path"], primary["git_blob_sha1"]
            primary_size, primary_mime, primary_url = primary["byte_size"], primary["mime_type"], primary["source_url"]
            primary_width, primary_height = primary["width"], primary["height"]
        source_paths = [x["source_path"] for x in exact]
        missing_paths = []
        for item in missing:
            base = item["base"]
            missing_record = {
                "source_path": item["missing_source_path"],
                "occurrences": item["occurrences"],
                "fallback_source_path": base["fallback_source_path"],
                "fallback_asset_path": base["fallback_destination_path"],
                "fallback_blob_sha1": base["destination_blob_sha"],
                "browser_coverage": base["browser_coverage"],
                "disposition": base["disposition"],
            }
            generated = item["generated"]
            if generated:
                missing_record["generated_fallback"] = {
                    "asset_path": generated["fallback_destination_path"],
                    "mime_type": generated.get("mime_type") or "image/jpeg",
                    "byte_size": generated["size_bytes"],
                    "sha256": generated["destination_sha256"],
                    "git_blob_sha1": generated["destination_blob_sha"],
                    "width": generated["width"],
                    "height": generated["height"],
                    "source_asset_path": base["fallback_destination_path"],
                    "source_sha256": generated["source_sha256"],
                    "source_git_blob_sha1": generated["source_blob_sha"],
                    "source_size_bytes": generated["source_size_bytes"],
                    "encoder": generated["encoder"],
                    "browser_coverage": generated["browser_coverage"],
                    "disposition": generated["disposition"],
                }
                missing_record["resolution_status"] = "resolved_with_generated_jpeg_and_webp_fallbacks"
            missing_paths.append(missing_record)
        record = {
            "id": "media_asset:" + media_id, "type": "media_asset", "schema_version": 1,
            "media_type": "image", "asset_path": primary_path, "original_filename": Path(primary_path).name,
            "mime_type": primary_mime, "byte_size": primary_size, "git_blob_sha1": primary_sha,
            "source_url": primary_url, "variants": variants, "rights": {"permission_status": "unknown"},
            "provenance": source_provenance(source_paths[0] if source_paths else missing[0]["missing_source_path"]),
            "legacy": {
                "source_repository": "phdnews/m", "source_commit": MEDIA_COMMIT,
                "source_path_identity": media_id,
                "source_media_uuid": media_id if re.fullmatch(r"[0-9a-fA-F-]{36}", media_id) else None,
                "exact_source_paths": sorted(source_paths), "missing_exact_variants": missing_paths,
                "source_identity_basis": "media UUID in source path" if re.fullmatch(r"[0-9a-fA-F-]{36}", media_id) else "stable source repository path; no media UUID exposed",
            },
        }
        if primary_width:
            record["width"] = primary_width
        if primary_height:
            record["height"] = primary_height
        records.append(record)

    remote_ids = {}
    for asset in remote_report.get("assets", []):
        destination = ROOT / asset["destination_path"]
        if not destination.is_file():
            errors.append(f"missing remote creative asset: {asset['destination_path']}")
            continue
        actual_sha = git_blob_sha1(destination)
        if actual_sha != asset.get("source_git_blob_sha") or actual_sha != asset.get("destination_git_blob_sha"):
            errors.append(f"remote asset Git blob mismatch: {asset['source_path']}")
            continue
        asset_id = "media_asset:remote-" + stable_suffix(asset["source_repository"] + ":" + asset["source_path"], 20)
        mime_type = asset.get("mime_type") or mimetypes.guess_type(asset["destination_path"])[0] or "application/octet-stream"
        record = {
            "id": asset_id, "type": "media_asset", "schema_version": 1,
            "media_type": media_type_for_mime(mime_type), "asset_path": asset["destination_path"],
            "original_filename": Path(asset["destination_path"]).name, "mime_type": mime_type,
            "byte_size": asset["size_bytes"], "git_blob_sha1": actual_sha,
            "rights": {"permission_status": "unknown"}, "provenance": source_provenance(asset["source_path"]),
            "legacy": {
                "source_repository": asset["source_repository"], "source_commit": asset["source_commit"],
                "source_path": asset["source_path"], "asset_family": asset["asset_family"],
                "copy_integrity": asset["copy_integrity"],
            },
        }
        if asset.get("source_url"):
            record["source_url"] = asset["source_url"]
        records.append(record)
        if asset.get("source_url"):
            remote_ids[asset["source_url"]] = asset_id
    url_to_id.update(remote_ids)
    exact_count = sum(item.get("source_path_status") == "found" for item in occurrences.values())
    missing_count = sum(item.get("source_path_status") == "missing" for item in occurrences.values())
    return records, url_to_id, errors, {
        "content_media_source_paths": len(occurrences),
        "exact_content_paths": exact_count,
        "missing_exact_content_paths": missing_count,
        "remote_assets": len(remote_report.get("assets", [])),
    }


def extract_icon_records(icon_csv: Path, icon_font_asset_id: str | None) -> tuple[list[dict], dict]:
    rows = load_csv(icon_csv)
    records, mappings = [], []
    seen_classes, seen_codepoints = set(), set()
    for row in rows:
        icon_class, codepoint, glyph = row["icon_class"].strip(), row["codepoint"].strip(), row["glyph"]
        if icon_class in seen_classes or codepoint in seen_codepoints:
            raise ValueError(f"duplicate icon class or codepoint: {icon_class} / {codepoint}")
        seen_classes.add(icon_class)
        seen_codepoints.add(codepoint)
        occurrences = int(row.get("source_occurrences") or 0)
        record = {
            "id": "icon:" + icon_class, "type": "icon", "schema_version": 1,
            "name": icon_class, "source_kind": "icon_font", "glyph": glyph,
            "provenance": source_provenance("migration/inventory/assets/icon-font-glyph-map.csv"),
            "legacy": {
                "css_class": icon_class, "codepoint": codepoint,
                "source_occurrences": occurrences, "icon_font_asset_id": icon_font_asset_id,
            },
        }
        records.append(record)
        mappings.append({
            "semantic_key": "legacy-css-class:" + icon_class,
            "icon_id": record["id"],
            "context": "legacy CSS icon-font class to private-use glyph",
        })
    icon_map = {
        "id": "icon_map:legacy-css-font", "type": "icon_map", "schema_version": 1,
        "mappings": mappings,
        "provenance": source_provenance("migration/inventory/assets/icon-font-glyph-map.csv"),
        "legacy": {
            "source_row_count": len(rows),
            "used_icon_count": sum(int(row.get("source_occurrences") or 0) > 0 for row in rows),
            "mapping_basis": "exact CSS class, Unicode codepoint, and glyph from pinned source inventory",
        },
    }
    return records, icon_map


def parse_menu_call_sites(path: Path) -> list[dict]:
    rows = load_csv(path)
    for row in rows:
        try:
            row["line"] = int(row.get("line") or 0)
        except ValueError:
            row["line"] = 0
    return rows


def call_site_match(rows: list[dict], used: set[int], label: str, path: str | None, anchor: str | None, icon_class: str | None):
    for index, row in enumerate(rows):
        if index in used or row.get("itemTitle", "").strip() != (label or "").strip():
            continue
        if normalize_uri(row.get("itemPath") or "/") != normalize_uri(path or "/"):
            continue
        if anchor and (row.get("toId") or "").strip() != anchor.strip():
            continue
        row_icon_parts = (row.get("iconClass") or "").split()
        requested_icon_parts = (icon_class or "").split()
        row_icon = row_icon_parts[0] if row_icon_parts else ""
        requested_icon = requested_icon_parts[0] if requested_icon_parts else ""
        if requested_icon and row_icon and requested_icon != row_icon:
            continue
        used.add(index)
        return row
    return None


def build_additional_relationship(source: dict, relation: str, target: dict, metadata: dict, source_path: str) -> dict:
    signature = (source["id"], relation, target["id"])
    record_id = "relationship:" + hashlib.sha256(
        json.dumps(signature, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:24]
    return {
        "id": record_id, "type": "relationship", "schema_version": 1,
        "relationship_type": relation, "from": source, "to": target, "role": relation,
        "provenance": source_provenance(source_path), "relationship_metadata": metadata,
    }


def promote() -> tuple[dict[str, str], dict]:
    files: dict[str, str] = {}
    schemas, registry = load_schema_registry(ROOT / "schemas/phdnews")
    core_records, route_map = load_core_registry()
    all_records = dict(core_records)
    record_paths: dict[str, str] = {}
    errors: list[str] = []

    def add_record(record: dict, schema_name: str, folder: str, filename: str | None = None, body: str = ""):
        validate_record(record, schemas[schema_name], registry, record["id"])
        name = filename or record["id"].split(":", 1)[1]
        path = f"content/{folder}/{name}.md"
        files[path] = markdown_document(record, body)
        all_records[record["id"]] = record
        record_paths[record["id"]] = path

    def add_exception(exception_id: str, subject_id: str, field_path: str, disposition: str,
                      resolution_status: str, reason: str, source_path: str, evidence: list[dict],
                      provenance_override: dict | None = None):
        record = {
            "id": "migration_exception:" + exception_id, "type": "migration_exception", "schema_version": 1,
            "subject_id": subject_id, "field_path": field_path, "disposition": disposition,
            "resolution_status": resolution_status, "reason": reason, "evidence": evidence,
            "provenance": provenance_override or source_provenance(source_path),
        }
        add_record(record, "migration-exception-v1.schema.json", "exceptions", exception_id)

    fallback_report = load_json(ROOT / "migration/reports/content-media-format-fallbacks.json")
    remote_report = load_json(ROOT / "migration/inventory/assets/remote-creative-asset-snapshot.json")
    media_records, media_ids_by_url, media_errors, media_counts = build_content_media_records(fallback_report, remote_report)
    errors.extend(media_errors)
    vazir_manifest = load_json(ROOT / "assets/fonts/vazir/manifest.json")
    vazir_records, vazir_files_by_name, vazir_errors = build_vazir_font_records(ROOT, vazir_manifest)
    errors.extend(vazir_errors)
    media_records.extend(vazir_records)
    unresolved_font_urls = []
    resolved_font_urls = set()
    for url in remote_report.get("unresolved_external_fonts", []):
        filename = unquote(urlsplit(url).path).rsplit("/", 1)[-1]
        font_file = vazir_files_by_name.get(filename)
        if font_file:
            media_ids_by_url[url] = font_file["media_asset_id"]
            resolved_font_urls.add(url)
        else:
            unresolved_font_urls.append(url)
    for record in media_records:
        add_record(record, "media-asset-v1.schema.json", "media-assets", record["id"].split(":", 1)[1])

    icon_font_asset_id = next(
        (record["id"] for record in media_records
         if "icon" in str(record.get("legacy", {}).get("asset_family", "")).lower()
         and "font" in str(record.get("legacy", {}).get("asset_family", "")).lower()),
        None,
    )
    icon_records, icon_map = extract_icon_records(
        ROOT / "migration/inventory/assets/icon-font-glyph-map.csv", icon_font_asset_id
    )
    for record in icon_records:
        add_record(record, "icon-v1.schema.json", "icons", record["id"].split(":", 1)[1])
    add_record(icon_map, "icon-map-v1.schema.json", "icons", "legacy-css-font-map")

    # Route identity records only; no page call graph or renderer registry is created.
    page_records = [
        {
            "id": "page:home", "type": "page_definition", "schema_version": 1,
            "route": "/", "status": "unknown", "provenance": source_provenance("gatsby-site/src/pages/index.js"),
            "legacy": {"route_identity_only": True, "renderer_and_component_call_graph_out_of_scope": True},
        },
        {
            "id": "page:topics", "type": "page_definition", "schema_version": 1,
            "route": "/topics/", "status": "unknown",
            "data_binding": {"kind": "entity", "target_id": "source_record:wp-post-964e"},
            "provenance": source_provenance("gatsby-site/src/templates/status.js"),
            "legacy": {"route_identity_only": True, "source_container_id": "source_record:wp-post-964e"},
        },
    ]
    for record in page_records:
        add_record(record, "page-definition-v1.schema.json", "pages", record["id"].split(":", 1)[1])
        route_map[normalize_uri(record["route"])] = {"id": record["id"], "type": record["type"]}

    nav = load_json(ROOT / "migration/intermediate/navigation-structure.json")
    source_validation = load_json(ROOT / "migration/reports/navigation-ad-placement-validation.json")
    nav_validation = source_validation.get("navigation", {})
    advertising_validation = source_validation.get("advertising", {})
    if source_validation.get("source_commit") != SOURCE_COMMIT or source_validation.get("build_commit") != BUILD_COMMIT:
        errors.append("navigation/ad validation report is pinned to different source or Build commits")
    if not nav_validation.get("all_primary_menu_paths_resolve"):
        errors.append("navigation source validation does not resolve every primary menu route")
    if any(not item.get("matches") for item in nav_validation.get("source_blob_matches", [])):
        errors.append("one or more navigation source blob checks failed")
    if not advertising_validation.get("implementation_source_blobs_match"):
        errors.append("one or more advertising implementation source blob checks failed")
    if not advertising_validation.get("placement_ids_unique") or not advertising_validation.get("placement_ids_contiguous"):
        errors.append("advertising placement ID sequence is not unique and contiguous")
    if not advertising_validation.get("all_placement_components_valid"):
        errors.append("advertising placement refers to an unknown component")
    nav_calls = parse_menu_call_sites(ROOT / "migration/inventory/runtime-behaviors/navigation-item-inventory.csv")
    used_calls: set[int] = set()
    icon_ids = {record["id"] for record in icon_records}
    menu_records = []

    def destination_for(path: str | None, anchor: str | None, allow_missing: bool) -> dict | None:
        if not path:
            return None
        if path.startswith(("https://", "http://", "mailto:")):
            return {"kind": "external", "url": path}
        normalized = normalize_uri(path)
        target = route_map.get(normalized)
        if target is None and allow_missing:
            page_id = "page:" + stable_suffix(normalized, 20)
            page = {
                "id": page_id, "type": "page_definition", "schema_version": 1,
                "route": normalized, "status": "unknown",
                "provenance": source_provenance("gatsby-site/src/components/footer.js"),
                "legacy": {"route_identity_only": True, "destination_resolved_from_navigation_evidence": True},
            }
            add_record(page, "page-definition-v1.schema.json", "pages", page_id.split(":", 1)[1])
            target = {"id": page_id, "type": "page_definition"}
            route_map[normalized] = target
        if target is None:
            return None
        result = {"kind": "internal", "target_id": target["id"], "target_type": target["type"]}
        if anchor:
            result["anchor"] = anchor
        return result

    def make_menu_item(item_id: str, label: str, position: int, path: str | None,
                       anchor: str | None = None, icon_class: str | None = None, parent_id: str | None = None,
                       state: str = "active", call_site: dict | None = None, extra: dict | None = None):
        icon_parts = (icon_class or "").split()
        icon_class = icon_parts[0] if icon_parts else ""
        icon_id = "icon:" + icon_class if icon_class else None
        if call_site and call_site.get("toId"):
            anchor = call_site.get("toId")
        if icon_id and icon_id not in icon_ids:
            errors.append(f"menu icon class is unresolved: {icon_class}")
            icon_id = None
        destination = destination_for(path, anchor, allow_missing=False)
        item = {
            "id": item_id, "label": label, "position": position,
            "visibility": {"state": state, "active": state == "active"},
            "legacy": {
                "source_path": (call_site or {}).get("source_file"),
                "source_line": (call_site or {}).get("line"),
                "source_icon_class": icon_class,
                **(extra or {}),
            },
        }
        if destination is not None:
            item["destination"] = destination
        if icon_id:
            item["icon_id"] = icon_id
        if parent_id:
            item["parent_id"] = parent_id
        if call_site:
            item["accessibility_label"] = call_site.get("hoverTitle") or label
        return item

    top = nav["top_navigation"]
    top_items = []
    for position, source in enumerate(top.get("active_items", [])):
        call_site = call_site_match(nav_calls, used_calls, source["label"], source.get("path"), source.get("to_id"), source.get("icon_class"))
        top_items.append(make_menu_item(
            f"menu_item:primary-{position + 1:02d}", source["label"], position,
            source.get("path"), source.get("to_id"), source.get("icon_class"),
            call_site=call_site, extra={"source_order": source.get("order"), "source_active": True},
        ))
    for offset, source in enumerate(top.get("inactive_items", []), len(top_items)):
        call_site = call_site_match(nav_calls, used_calls, source["label"], source.get("path"), source.get("to_id"), source.get("icon_class"))
        top_items.append(make_menu_item(
            f"menu_item:primary-commented-{offset + 1:02d}", source["label"], offset,
            source.get("path"), source.get("to_id"), source.get("icon_class"),
            state="commented_out", call_site=call_site,
            extra={"source_order": source.get("order"), "source_active": False},
        ))
    menu_records.append({
        "id": "menu:primary", "type": "menu", "schema_version": 1,
        "name": "Primary navigation", "location": "primary", "locale": "fa",
        "items": top_items, "provenance": source_provenance(top.get("source_file")),
        "legacy": {
            "source_file": top.get("source_file"), "source_blob": top.get("source_blob"),
            "nav_item_contract": nav.get("nav_item_contract"),
            "controls": top.get("controls", []),
            "social_links": top.get("social_links", []),
            "share_url_rule": top.get("share_url_rule"),
            "responsive_evidence": top.get("responsive_evidence"),
            "unresolved_source_notes": nav.get("unresolved", []),
        },
    })

    footer = nav["footer"]
    footer_items, footer_position = [], 0
    for group_index, group in enumerate(footer.get("active_groups", []), 1):
        group_id = f"menu_item:footer-group-{group_index:02d}"
        call_site = call_site_match(nav_calls, used_calls, group["title"], group.get("path"), group.get("to_id"), group.get("icon_class"))
        footer_items.append(make_menu_item(
            group_id, group["title"], footer_position, group.get("path"),
            group.get("to_id"), group.get("icon_class"), call_site=call_site,
            extra={"source_order": group.get("order"), "group": True},
        ))
        footer_position += 1
        parent_target = destination_for(group.get("path"), group.get("to_id"), allow_missing=False)
        for disclosure_index, disclosure in enumerate(group.get("disclosures", []), 1):
            disclosure_id = f"{group_id}-disclosure-{disclosure_index:02d}"
            footer_items.append({
                "id": disclosure_id, "label": disclosure["title"], "position": disclosure_index - 1,
                "parent_id": group_id, "visibility": {"state": "active", "active": True},
                "destination": parent_target,
                "legacy": {"disclosure_heading": True, "source_path": footer.get("source_file")},
            })
            for link_index, link_item in enumerate(disclosure.get("links", []), 1):
                link_call = call_site_match(nav_calls, used_calls, link_item["label"], link_item.get("path"), link_item.get("to_id"), link_item.get("icon_class"))
                footer_items.append(make_menu_item(
                    f"{disclosure_id}-link-{link_index:02d}", link_item["label"], link_index - 1,
                    link_item.get("path"), link_item.get("to_id"), link_item.get("icon_class"),
                    disclosure_id, call_site=link_call,
                    extra={"source_order": link_item.get("order"), "disclosure": disclosure["title"]},
                ))
            for external_index, link_item in enumerate(disclosure.get("external_links", []), 1):
                footer_items.append(make_menu_item(
                    f"{disclosure_id}-external-{external_index:02d}",
                    link_item.get("label") or link_item.get("platform"),
                    external_index - 1, link_item.get("url"), parent_id=disclosure_id,
                    extra={"external_platform": link_item.get("platform")},
                ))
    for offset, group in enumerate(footer.get("inactive_groups", []), footer_position):
        footer_items.append(make_menu_item(
            f"menu_item:footer-commented-{offset + 1:02d}", group["title"], offset,
            group.get("path"), group.get("to_id"), group.get("icon_class"),
            state="commented_out",
            extra={"source_state": group.get("source_state"), "destination_unavailable_in_source": not bool(group.get("path"))},
        ))
    menu_records.append({
        "id": "menu:footer", "type": "menu", "schema_version": 1,
        "name": "Footer navigation", "location": "footer", "locale": "fa",
        "items": footer_items, "provenance": source_provenance(footer.get("source_file")),
        "legacy": {
            "source_file": footer.get("source_file"), "source_blob": footer.get("source_blob"),
            "footer_actions": footer.get("footer_actions", []),
            "responsive_evidence": footer.get("responsive_evidence"),
            "unresolved_source_notes": nav.get("unresolved", []),
        },
    })

    header_social_items = []
    for position, social in enumerate(top.get("social_links", [])):
        header_social_items.append({
            "id": f"menu_item:header-social-{position + 1:02d}",
            "label": social["platform"],
            "position": position,
            "visibility": {"state": "active", "active": True},
            "destination": {"kind": "external", "url": social["url"]},
            "legacy": {"platform": social["platform"], "source_path": top.get("source_file")},
        })
    menu_records.append({
        "id": "menu:header-social", "type": "menu", "schema_version": 1,
        "name": "Header social links", "location": "primary", "locale": "fa",
        "items": header_social_items, "provenance": source_provenance(top.get("source_file")),
        "legacy": {"source_file": top.get("source_file"), "source_blob": top.get("source_blob")},
    })

    footer_action_items = []
    for position, action in enumerate(footer.get("footer_actions", [])):
        kind = action.get("kind")
        labels = {
            "back_to_top": "بازگشت به بالا",
            "banner": "بنر پایانی",
            "social_instagram": "اینستاگرام",
            "social_twitter": "توییتر",
            "pwa_install": "نصب اپلیکیشن",
            "newsletter": "خبرنامه",
            "logo": "لوگو",
            "legal_notice": "اطلاعیه قانونی",
        }
        item = {
            "id": f"menu_item:footer-action-{position + 1:02d}",
            "label": labels.get(kind, kind or "Footer action"),
            "position": position,
            "visibility": {"state": "active", "active": True},
            "legacy": {"source_action": action, "source_path": footer.get("source_file")},
        }
        if kind == "back_to_top":
            item["action"] = {"kind": "scroll_to_top", "behavior": action.get("behavior")}
        elif kind == "banner":
            asset_ids = sorted({
                media_ids_by_url[url] for url in action.get("images", []) if url in media_ids_by_url
            })
            if not asset_ids:
                errors.append("footer banner action has no verified canonical media assets")
            item["action"] = {
                "kind": "banner", "media_ids": asset_ids,
                "dimensions": action.get("dimensions"), "also_renders": action.get("also_renders"),
            }
        elif kind == "social_instagram":
            item["action"] = {"kind": "open_site_setting_url", "setting_id": "site_setting:instagram"}
        elif kind == "social_twitter":
            item["action"] = {
                "kind": "url_template",
                "template": "https://twitter.com/$" + "{twitterSite}",
                "setting_id": "site_setting:twittersite",
            }
        elif kind == "pwa_install":
            item["destination"] = {
                "kind": "internal", "target_id": "page:home",
                "target_type": "page_definition", "anchor": "install-phd-news-app",
            }
            item["action"] = {"kind": "navigate_anchor", "behavior": action.get("behavior")}
        elif kind == "newsletter":
            item["action"] = {"kind": "open_modal", "modal": "SubscribeModelForm", "behavior": action.get("behavior")}
        elif kind == "logo":
            item["action"] = {"kind": "visibility_condition", "condition": action.get("condition")}
        elif kind == "legal_notice":
            item["action"] = {"kind": "text", "text": action.get("text")}
        footer_action_items.append(item)
    menu_records.append({
        "id": "menu:footer-actions", "type": "menu", "schema_version": 1,
        "name": "Footer action strip", "location": "footer", "locale": "fa",
        "items": footer_action_items, "provenance": source_provenance(footer.get("source_file")),
        "legacy": {"source_file": footer.get("source_file"), "source_blob": footer.get("source_blob")},
    })

    unmatched_calls = []
    for call_index, row in enumerate(nav_calls):
        if call_index in used_calls:
            continue
        unmatched_calls.append(row)
        source_file = row.get("source_file", "")
        menu = next((item for item in menu_records if
                     ("top-nav" in source_file and item["id"] == "menu:primary") or
                     ("footer" in source_file and item["id"] == "menu:footer")), None)
        if menu is None:
            errors.append(f"navigation call site has no known menu owner: {source_file}:{row.get('line')}")
            continue
        item_id = "menu_item:callsite-" + stable_suffix(source_file + ":" + str(row.get("line")), 12)
        menu["items"].append(make_menu_item(
            item_id, row.get("itemTitle") or "Untitled navigation item", len(menu["items"]),
            row.get("itemPath") or None, row.get("toId") or None, row.get("iconClass"),
            call_site=row, extra={"callsite_parent_unresolved": True},
        ))
        used_calls.add(call_index)
    for menu in menu_records:
        add_record(menu, "menu-v1.schema.json", "menus", menu["id"].split(":", 1)[1])

    ad_structure = load_json(ROOT / "migration/intermediate/ad-placement-structure.json")
    ad_snapshot = load_json(ROOT / "migration/snapshots/source/ad-implementations.json")
    ad_calls = load_csv(ROOT / "migration/inventory/runtime-behaviors/ad-placement-call-sites.csv")
    ad_files = {}
    for item in ad_snapshot.get("files", []):
        stem = Path(item["path"]).stem
        ad_match = re.fullmatch(r"ad-(\d+)", stem, re.I)
        key = "Ad" + ad_match.group(1) if ad_match else stem
        ad_files[key] = item
    semantics = {item["component"]: item for item in ad_structure.get("implementation_semantics", [])}
    creative_ids, creative_records = {}, []
    for component, semantic in sorted(semantics.items()):
        source_file = ad_files.get(component)
        if not source_file:
            errors.append(f"ad implementation snapshot missing for {component}")
            continue
        source_content = source_file.get("content") or ""
        matched_media = {
            media_ids_by_url[url]
            for url in re.findall(r"https?://[^\s\"'<>]+", source_content)
            if url in media_ids_by_url
        }
        component_number = re.search(r"(\d+)$", component)
        family_matches = []
        if component_number:
            family_pattern = re.compile(r"ad[-_]?0*" + re.escape(component_number.group(1)) + r"(?:-|$)", re.I)
            for media_record in media_records:
                family = str(media_record.get("legacy", {}).get("asset_family", ""))
                if family_pattern.search(family):
                    matched_media.add(media_record["id"])
                    family_matches.append({"media_asset_id": media_record["id"], "asset_family": family})
        matched_media = sorted(matched_media)
        creative_id = "creative:" + component.lower().replace("ad", "ad-")
        creative_ids[component] = creative_id
        record = {
            "id": creative_id, "type": "creative", "schema_version": 1,
            "creative_kind": "native", "media_ids": matched_media,
            "provenance": source_provenance(source_file["path"]),
            "legacy": {
                "component": component, "role": semantic.get("role"),
                "source_path": source_file["path"], "source_blob": semantic.get("source_blob") or source_file.get("blob"),
                "source_snapshot_path": "migration/snapshots/source/ad-implementations.json",
                "source_snapshot_blob": source_file.get("blob"),
                "source_content_sha256": hashlib.sha256(source_content.encode("utf-8")).hexdigest(),
                "route_target": semantic.get("route_target"), "event_date_copy": semantic.get("event_date_copy"),
                "dependencies": semantic.get("dependencies", []),
                "semantic_evidence": semantic,
                "media_resolution_basis": {
                    "direct_source_url_matches": True,
                    "asset_family_matches": family_matches,
                },
                "tracking_metrics_observed": False,
            },
        }
        if semantic.get("route_target"):
            record["destination_url"] = semantic["route_target"]
        creative_records.append(record)
        add_record(record, "creative-v1.schema.json", "advertising/creatives", component.lower().replace("ad", "ad-"))

    placement_records, active_placements, inactive_placements = [], 0, 0
    for placement in ad_structure.get("placements", []):
        component = placement["component"]
        creative_id = creative_ids.get(component)
        if not creative_id:
            errors.append(f"placement {placement['placement_id']} has no canonical creative for {component}")
            continue
        source_state = placement.get("status", "unknown")
        status = "active" if source_state == "active" else "commented_out"
        if status == "active":
            active_placements += 1
        else:
            inactive_placements += 1
        callsite = placement.get("source_call_site", "")
        match = re.search(r"(.+\.js):(\d+)$", callsite)
        call_file = Path(match.group(1)).name if match else callsite.split(":")[0]
        matching_call_rows = [
            row for row in ad_calls
            if row.get("ad_component") == component and Path(row.get("source_file", "")).name == call_file
        ]
        if matching_call_rows:
            source_path = matching_call_rows[0]["source_file"]
        elif match and match.group(1).startswith("gatsby-site/"):
            source_path = match.group(1)
        elif call_file.startswith("templates/"):
            source_path = "gatsby-site/src/" + call_file
        else:
            source_path = "gatsby-site/src/components/" + call_file
        record = {
            "id": "placement:" + placement["placement_id"].lower(),
            "type": "placement", "schema_version": 1,
            "slot_key": placement["placement_id"],
            "position": int(placement["placement_id"].split("-")[-1]) - 1,
            "status": status,
            "page_scope": {"context": placement.get("page_or_component_context"), "source_call_site": callsite, "component": component},
            "visibility_conditions": {"source_condition_and_wrapper": placement.get("condition_and_wrapper"), "source_status": source_state},
            "creative_ids": [creative_id],
            "provenance": source_provenance(source_path),
            "legacy": {
                "placement_id": placement["placement_id"], "source_call_site": callsite,
                "source_component": component,
                "active_placement_unconfirmed": component == "Ad13" and source_state != "active",
                "call_site_inventory_rows": matching_call_rows,
                "call_site_inventory_match_status": "component_and_file" if matching_call_rows else "source_call_site_only",
            },
        }
        placement_records.append(record)
        add_record(record, "placement-v1.schema.json", "advertising/placements", placement["placement_id"].lower())

    relationship_records = []
    relationship_by_id = {}

    def link(source_id: str, source_type: str, relation: str, target_id: str, target_type: str,
             source_path: str, metadata: dict, provenance_override: dict | None = None):
        source, target = all_records.get(source_id), all_records.get(target_id)
        if not source or source.get("type") != source_type or not target or target.get("type") != target_type:
            errors.append(f"unresolved additional relationship endpoint: {source_id} -{relation}-> {target_id}")
            return
        record = build_additional_relationship(
            {"id": source_id, "type": source_type}, relation,
            {"id": target_id, "type": target_type}, metadata, source_path,
        )
        if provenance_override:
            record["provenance"] = provenance_override
        prior = relationship_by_id.get(record["id"])
        if prior:
            prior["relationship_metadata"].setdefault("observations", []).append(dict(metadata))
            suffix = record["id"].split(":", 1)[1]
            files[f"relationships/presentation/{suffix}.md"] = markdown_document(prior)
            if record["relationship_type"] == "uses_font_face":
                files[f"database/relationships/presentation/{suffix}.md"] = markdown_document(prior)
            return record["id"]
        record["relationship_metadata"] = {**metadata, "observations": [dict(metadata)]}
        validate_record(record, schemas["relationship-v1.schema.json"], registry, record["id"])
        relationship_by_id[record["id"]] = record
        relationship_records.append(record)
        suffix = record["id"].split(":", 1)[1]
        files[f"relationships/presentation/{suffix}.md"] = markdown_document(record)
        if record["relationship_type"] == "uses_font_face":
            files[f"database/relationships/presentation/{suffix}.md"] = markdown_document(record)
        return record["id"]

    for menu in menu_records:
        for item in menu["items"]:
            destination = item.get("destination")
            if destination and destination.get("kind") == "internal":
                link(menu["id"], "menu", "navigates_to", destination["target_id"], destination["target_type"],
                     menu["legacy"]["source_file"], {
                         "menu_item_id": item["id"], "label": item["label"],
                         "position": item["position"], "anchor": destination.get("anchor"),
                         "visibility": item.get("visibility"),
                     })
            if item.get("icon_id"):
                link(menu["id"], "menu", "uses_icon", item["icon_id"], "icon",
                     menu["legacy"]["source_file"], {"menu_item_id": item["id"], "label": item["label"]})
            for media_id in (item.get("action") or {}).get("media_ids", []):
                link(menu["id"], "menu", "uses_media", media_id, "media_asset",
                     menu["legacy"]["source_file"], {"menu_item_id": item["id"], "action_kind": (item.get("action") or {}).get("kind")})
        for control in menu.get("legacy", {}).get("controls", []):
            icon_class = control.get("icon")
            icon_id = "icon:" + icon_class if icon_class else None
            if icon_id and all_records.get(icon_id, {}).get("type") == "icon":
                link(menu["id"], "menu", "uses_icon", icon_id, "icon",
                     menu["legacy"]["source_file"], {"control_kind": control.get("kind")})
    for mapping in icon_map["mappings"]:
        link(icon_map["id"], "icon_map", "maps_icon", mapping["icon_id"], "icon",
             "migration/inventory/assets/icon-font-glyph-map.csv", {"semantic_key": mapping["semantic_key"]})

    def collect_urls(value):
        if isinstance(value, str):
            return re.findall(r"https?://[^\s\"'<>]+", value)
        if isinstance(value, list):
            return [url for item in value for url in collect_urls(item)]
        if isinstance(value, dict):
            return [url for item in value.values() for url in collect_urls(item)]
        return []

    for url in sorted(set(collect_urls(footer.get("footer_actions", [])))):
        media_id = media_ids_by_url.get(url)
        if media_id:
            link("menu:footer", "menu", "uses_media", media_id, "media_asset",
                 footer.get("source_file"), {"footer_action_asset_url": url})

    for placement in placement_records:
        for creative_id in placement.get("creative_ids", []):
            link(placement["id"], "placement", "uses_creative", creative_id, "creative",
                 placement["legacy"]["source_call_site"].split(":")[0], {"slot_key": placement["slot_key"]})
    for creative in creative_records:
        for media_id in creative.get("media_ids", []):
            link(creative["id"], "creative", "uses_media", media_id, "media_asset",
                 creative["legacy"]["source_path"], {"component": creative["legacy"]["component"]})

    runtime = load_json(ROOT / "migration/snapshots/source/presentation-runtime-core.json")
    config_file = next((item for item in runtime.get("files", []) if item["path"].endswith("gatsby-config.js")), None)
    if not config_file:
        errors.append("gatsby-config.js is missing from the pinned runtime snapshot")
        config = ""
    else:
        config = config_file.get("content") or ""
    metadata, metadata_evidence = parse_site_metadata(config) if config else ({}, {})
    settings = []

    def add_setting(key: str, value, source_path: str, source_detail: dict | None = None):
        value_type = "url" if isinstance(value, str) and value.startswith(("http://", "https://")) else (
            "boolean" if isinstance(value, bool) else "number" if isinstance(value, (int, float)) else
            "array" if isinstance(value, list) else "object" if isinstance(value, dict) else "string"
        )
        record = {
            "id": "site_setting:" + slug(key), "type": "site_setting", "schema_version": 1,
            "key": key, "value_type": value_type, "value": value, "scope": "global", "status": "active",
            "provenance": source_provenance(source_path), "legacy": source_detail or {},
        }
        settings.append(record)
        add_record(record, "site-setting-v1.schema.json", "site-settings", slug(key))
        return record

    for key, value in metadata.items():
        value_type = "url" if isinstance(value, str) and value.startswith(("http://", "https://")) else (
            "boolean" if isinstance(value, bool) else "number" if isinstance(value, (int, float)) else
            "array" if isinstance(value, list) else "object" if isinstance(value, dict) else "string"
        )
        record = {
            "id": "site_setting:" + slug(key), "type": "site_setting", "schema_version": 1,
            "key": key, "value_type": value_type, "value": value, "scope": "global", "status": "active",
            "provenance": source_provenance(config_file["path"]),
            "legacy": {
                "source_expression": metadata_evidence["expressions"].get(key),
                "environment_override": "SITE_URL" if key == "siteUrl" else None,
            },
        }
        settings.append(record)
        add_record(record, "site-setting-v1.schema.json", "site-settings", slug(key))

    constants = metadata_evidence.get("constants", {})
    if "maxRssItems" in constants:
        add_setting("maxRssItems", resolve_js_value(constants["maxRssItems"], constants), config_file["path"],
                    {"source_expression": constants["maxRssItems"]})
    rss_language = re.search(r"rssStaticOptions\s*=\s*\{[^}]*language\s*:\s*['\"]([^'\"]+)", config, re.S)
    if rss_language:
        add_setting("rss_language", rss_language.group(1), config_file["path"], {"source_expression": rss_language.group(0)})
    service_worker = load_json(ROOT / "migration/inventory/runtime-behaviors/service-worker-contract.json")
    add_setting("service_worker_contract", service_worker, "migration/inventory/runtime-behaviors/service-worker-contract.json",
                {"evidence_type": "observed_service_worker_contract"})
    add_setting("navigation_responsive_contract", {
        "top_navigation_breakpoints_px": nav.get("top_navigation", {}).get("responsive_evidence", {}),
        "footer_breakpoints_px": footer.get("responsive_evidence", {}),
        "nav_item_contract": nav.get("nav_item_contract"),
    }, "migration/intermediate/navigation-structure.json", {"evidence_type": "navigation_structure"})
    add_setting("header_interaction_contract", {
        "controls": top.get("controls", []),
        "social_links": top.get("social_links", []),
        "share_url_rule": top.get("share_url_rule"),
    }, "migration/intermediate/navigation-structure.json", {"evidence_type": "top_navigation_controls"})
    add_setting("advertising_tracking_contract", {
        "impression_tracking_observed": False, "click_tracking_observed": False,
        "performance_metrics_present": False,
        "note": "Pinned source evidence identifies creative and placement behavior but does not establish impression/click telemetry.",
    }, "migration/intermediate/ad-placement-structure.json", {"evidence_type": "ad_placement_structure"})
    add_setting("external_font_urls", remote_report.get("unresolved_external_fonts", []),
                "migration/inventory/assets/remote-creative-asset-snapshot.json",
                {"local_font_binaries_verified": False, "font_count": len(remote_report.get("unresolved_external_fonts", []))})

    design_tokens, breakpoints, style_file_count, application_style_file_count = extract_design_tokens()
    for token in design_tokens:
        if token["id"] == "design_token:font-family.vazir":
            token["description"] = "The Vazir family is delivered locally via assets/fonts/vazir/font-face.css. Regular (400) and bold (700) faces are represented by media_asset:vazir-regular and media_asset:vazir-bold; all four formats per face are recorded in assets/fonts/vazir/manifest.json."
    add_setting("style_token_extraction_contract", {
        "source_style_file_count": style_file_count,
        "application_style_file_count": application_style_file_count,
        "vendor_style_file_count_excluded": style_file_count - application_style_file_count,
        "promoted_sources": ["Sass variables", "CSS custom properties", "font-family declarations", "media-query breakpoints"],
        "excluded_source_values": "Literal component CSS declarations without a reusable token identity remain preserved in pinned source snapshots; no token identity is inferred for each literal.",
        "vendor_exclusions": ["FontAwesome 6 vendor SCSS", "legacy icon-font SCSS"],
    }, "migration/snapshots/source/styles-part-001.json", {"evidence_type": "style_system_inventory"})

    for action_item in next((menu for menu in menu_records if menu["id"] == "menu:footer-actions"), {}).get("items", []):
        setting_id = (action_item.get("action") or {}).get("setting_id")
        if setting_id and setting_id in all_records:
            link("menu:footer-actions", "menu", "uses_site_setting", setting_id, "site_setting",
                 footer.get("source_file"), {"menu_item_id": action_item["id"], "action_kind": action_item["action"]["kind"]})

    site_image_id = media_ids_by_url.get(metadata.get("siteImage"))
    if site_image_id:
        link("site_setting:" + slug("siteImage"), "site_setting", "uses_media", site_image_id, "media_asset",
             config_file["path"], {"setting_key": "siteImage"})

    for token in design_tokens:
        add_record(token, "design-token-v1.schema.json", "design-tokens", token["id"].split(":", 1)[1])
    font_provenance = {
        "origin": "editorial",
        "recorded_at": vazir_manifest["recorded_at"],
        "extractor_version": "phdnews-font-asset-vendor/1",
        "mapping_rule_version": "font-family-to-media-asset/1",
        "notes": ["Links the preserved Vazir font-family token to exact local Regular and Bold font faces."],
    }
    vazir_token = all_records.get("design_token:font-family.vazir")
    if not vazir_token:
        errors.append("canonical Vazir font-family design token is missing")
    else:
        for face in vazir_manifest.get("faces", []):
            actual_relationship_id = link(
                vazir_token["id"], "design_token", "uses_font_face",
                face["media_asset_id"], "media_asset", "assets/fonts/vazir/manifest.json",
                {
                    "font_face": face["name"],
                    "font_weight": face["weight"],
                    "css_weight": face["css_weight"],
                    "font_style": face["style"],
                    "font_display": face["font_display"],
                    "css_path": vazir_manifest["css_path"],
                    "manifest_path": "assets/fonts/vazir/manifest.json",
                    "preferred_format": "woff2",
                },
                provenance_override=font_provenance,
            )
            if face.get("relationship_id") and actual_relationship_id != face["relationship_id"]:
                errors.append(f"Vazir font relationship ID mismatch for {face['name']}")
    theme = {
        "id": "theme:legacy-default", "type": "theme", "schema_version": 1,
        "name": "Legacy PhDNews default theme", "mode": "unknown",
        "token_values": [{"token_id": token["id"], "value": token["value"]} for token in design_tokens],
        "provenance": source_provenance("migration/snapshots/source/styles-part-001.json"),
        "legacy": {
            "source_style_file_count": style_file_count,
            "application_style_file_count": application_style_file_count,
            "vendor_style_file_count_excluded": style_file_count - application_style_file_count,
            "breakpoints": breakpoints,
            "theme_mode_not_explicitly_defined": True,
        },
    }
    add_record(theme, "theme-v1.schema.json", "themes", "legacy-default")
    for token in design_tokens:
        link(theme["id"], "theme", "uses_design_token", token["id"], "design_token",
             "migration/snapshots/source/styles-part-001.json", {"token_name": token["token_name"]})

    for item in fallback_report.get("fallbacks", []):
        resolution = "open" if item.get("browser_coverage") == "webp_capable_browsers_only" else "accepted"
        add_exception(
            "media-" + stable_suffix(item["missing_source_path"], 12),
            "media_asset:" + item["media_id"], "variants." + item["rendition"],
            "unavailable", resolution,
            "The exact source rendition is absent; a same-identity alternate rendition is verified. The missing original is not claimed as recovered.",
            item["missing_source_path"],
            [{"source_path": item["missing_source_path"], "locator": item["fallback_source_path"],
              "digest": item["destination_blob_sha"], "note": item["browser_coverage"]}],
        )
    for index, url in enumerate(remote_report.get("unresolved_external_fonts", []), 1):
        filename = unquote(urlsplit(url).path).rsplit("/", 1)[-1]
        font_file = vazir_files_by_name.get(filename)
        if font_file:
            add_exception(
                "external-font-" + stable_suffix(url, 12), "site_setting:external-font-urls",
                "value[" + str(index - 1) + "]", "unavailable", "resolved",
                "The original external font URL is superseded by the exact locally vendored binary; the face is linked to the canonical Vazir font-family token.",
                "assets/fonts/vazir/manifest.json",
                [
                    {"locator": url, "note": "Original external font URL retained as migration evidence; no remote runtime dependency remains."},
                    {"locator": font_file["asset_path"], "digest": font_file["sha256"], "note": f"Exact upstream v30.1.0 bytes; Git blob SHA-1 {font_file['git_blob_sha1']}; OFL 1.1."},
                ],
                provenance_override=font_provenance,
            )
        else:
            add_exception(
                "external-font-" + stable_suffix(url, 12), "site_setting:external-font-urls",
                "value[" + str(index - 1) + "]", "unavailable", "open",
                "The source references this external font URL and no exact local binary is present in the pinned asset manifest.",
                "migration/inventory/assets/remote-creative-asset-snapshot.json",
                [{"locator": url, "note": "external font URL; local binary unavailable"}],
            )
    add_exception(
        "author-identities-unresolved", "author:unresolved-graphql-identities",
        "legacy.graphql_author_projection", "unresolved", "open",
        "204 GraphQL author field occurrences do not expose a stable WordPress user ID in the selected pinned projection; no name-based join was performed.",
        "migration/mappings/author-relationship-build-field-map.csv",
        [{"source_path": "migration/mappings/author-relationship-build-field-map.csv",
          "note": "204 unresolved author projection rows; see author-identity-candidates.jsonl"}],
    )
    add_exception(
        "discussion-container-body-unavailable", "source_record:wp-post-964e", "body",
        "unavailable", "accepted",
        "The pinned Build projection omits the special topics container post body. The canonical source_record preserves the container identity and marks its body unavailable.",
        "gatsby-site/src/templates/status.js",
        [{"source_path": "migration/intermediate/build-discussion-records.json",
          "locator": "964e", "note": "container_content_present=false"}],
    )
    add_exception(
        "private-wordpress-source-endpoint-withheld", "site_setting:wordpress-source-endpoint",
        "gatsby_source_wordpress.url", "withheld", "accepted",
        "A local/private WordPress GraphQL source endpoint is present in source build configuration. Its value is intentionally excluded from the public canonical database; deployments must provide their endpoint through environment configuration.",
        "gatsby-site/gatsby-config.js",
        [{"source_path": "gatsby-site/gatsby-config.js", "note": "private/local source endpoint value withheld from canonical public records"}],
    )
    add_exception(
        "ad13-active-placement-unconfirmed", "creative:ad-13", "placement_ids",
        "unresolved", "accepted",
        "Ad13 is preserved as a native creative and its only observed placement is commented out; no active placement is inferred.",
        "migration/intermediate/ad-placement-structure.json",
        [{"source_path": "migration/intermediate/ad-placement-structure.json",
          "locator": "Ad13", "note": "only observed placement is inactive"}],
    )

    for row in unmatched_calls:
        add_exception(
            "navigation-parent-" + stable_suffix(row.get("source_file", "") + ":" + str(row.get("line")), 12),
            "menu:" + ("primary" if "top-nav" in row.get("source_file", "") else "footer"),
            "items.parent_id", "unresolved", "open",
            "The active NavItem call site is preserved as a root-level menu item because its parent grouping was not present in the structured navigation projection.",
            row.get("source_file") or "migration/inventory/runtime-behaviors/navigation-item-inventory.csv",
            [{"source_path": row.get("source_file"), "locator": str(row.get("line")), "note": row.get("itemTitle")}],
        )

    for menu in menu_records:
        item_ids = {item["id"] for item in menu["items"]}
        for item in menu["items"]:
            if item.get("parent_id") and item["parent_id"] not in item_ids:
                errors.append(f"{menu['id']}: dangling menu parent {item['parent_id']}")
            if item.get("icon_id") and all_records.get(item["icon_id"], {}).get("type") != "icon":
                errors.append(f"{menu['id']}: missing icon {item['icon_id']}")
            destination = item.get("destination")
            if destination and destination.get("kind") == "internal":
                target = all_records.get(destination["target_id"])
                if not target or target.get("type") != destination["target_type"]:
                    errors.append(f"{menu['id']}: invalid menu destination {destination}")
            action = item.get("action")
            if item.get("visibility", {}).get("state") == "active" and not destination and not action:
                errors.append(f"{menu['id']}: active menu item has neither destination nor action {item['id']}")
            if action and action.get("media_ids"):
                for media_id in action["media_ids"]:
                    if all_records.get(media_id, {}).get("type") != "media_asset":
                        errors.append(f"{menu['id']}: action references missing media asset {media_id}")
    for record in creative_records:
        for media_id in record.get("media_ids", []):
            if all_records.get(media_id, {}).get("type") != "media_asset":
                errors.append(f"{record['id']}: unresolved media asset {media_id}")
    for record in placement_records:
        for creative_id in record.get("creative_ids", []):
            if all_records.get(creative_id, {}).get("type") != "creative":
                errors.append(f"{record['id']}: unresolved creative {creative_id}")
    for token in design_tokens:
        if all_records.get(token["id"], {}).get("type") != "design_token":
            errors.append(f"theme token missing: {token['id']}")
    if len(nav_calls) != 24:
        errors.append(f"expected 24 active NavItem call sites, found {len(nav_calls)}")
    if len(ad_calls) != 29:
        errors.append(f"expected 29 active ad-component call sites, found {len(ad_calls)}")
    if len(icon_records) != 154 or sum(int(x["legacy"]["source_occurrences"]) > 0 for x in icon_records) != 68:
        errors.append("icon-font inventory count drifted from 154 mappings / 68 used classes")
    if len(creative_records) != 14 or len(placement_records) != 38 or active_placements != 33 or inactive_placements != 5:
        errors.append("advertising inventory count drifted from 14 creatives / 38 placements / 33 active / 5 inactive")
    if len(media_records) < 30:
        errors.append("media asset promotion produced fewer than 30 records")
    if media_counts["content_media_source_paths"] != 277 or media_counts["exact_content_paths"] != 274 or media_counts["missing_exact_content_paths"] != 3:
        errors.append("content-media source path reconciliation drifted from 277 total / 274 exact / 3 missing")
    if media_counts["remote_assets"] != 30:
        errors.append("remote creative asset inventory drifted from 30 verified binaries")
    if not design_tokens:
        errors.append("no design tokens were extracted from pinned SCSS snapshots")

    forward, reverse, adjacency = defaultdict(list), defaultdict(list), defaultdict(lambda: {"outgoing": [], "incoming": []})
    for relationship in relationship_records:
        rid = relationship["id"]
        source_id, target_id = relationship["from"]["id"], relationship["to"]["id"]
        forward[source_id].append(rid)
        reverse[target_id].append(rid)
        adjacency[source_id]["outgoing"].append(rid)
        adjacency[target_id]["incoming"].append(rid)
    files["generated/relationships/presentation-forward-index.json"] = json_bytes(
        {key: sorted(value) for key, value in sorted(forward.items())}
    )
    files["generated/relationships/presentation-reverse-index.json"] = json_bytes(
        {key: sorted(value) for key, value in sorted(reverse.items())}
    )
    files["generated/relationships/presentation-adjacency-index.json"] = json_bytes({
        key: {"outgoing": sorted(value["outgoing"]), "incoming": sorted(value["incoming"])}
        for key, value in sorted(adjacency.items())
    })
    for relationship in relationship_records:
        for side in ("from", "to"):
            endpoint = relationship[side]
            if all_records.get(endpoint["id"], {}).get("type") != endpoint["type"]:
                errors.append(f"{relationship['id']}: unresolved {side} endpoint {endpoint}")

    new_records = [record for record_id, record in all_records.items() if record_id in record_paths]
    relationship_counts = dict(sorted(Counter(item["relationship_type"] for item in relationship_records).items()))
    media_summary = fallback_report.get("summary", {})
    report = {
        "schema_version": 1,
        "source_pins": {
            "source_repository": "p1458/phdnews", "source_commit": SOURCE_COMMIT,
            "build_commit": BUILD_COMMIT, "media_repository": "phdnews/m", "media_commit": MEDIA_COMMIT,
        },
        "source_validation": {
            "navigation_routes_resolve": bool(nav_validation.get("all_primary_menu_paths_resolve")),
            "navigation_source_blobs_match": all(item.get("matches") for item in nav_validation.get("source_blob_matches", [])),
            "advertising_source_blobs_match": bool(advertising_validation.get("implementation_source_blobs_match")),
            "advertising_placement_ids_unique": bool(advertising_validation.get("placement_ids_unique")),
            "advertising_placement_ids_contiguous": bool(advertising_validation.get("placement_ids_contiguous")),
        },
        "menus": {
            "canonical_records": len(menu_records),
            "top_active_items": len(top.get("active_items", [])),
            "top_inactive_items": len(top.get("inactive_items", [])),
            "footer_active_groups": len(footer.get("active_groups", [])),
            "footer_inactive_groups": len(footer.get("inactive_groups", [])),
            "active_nav_item_call_sites": len(nav_calls), "represented_nav_item_call_sites": len(used_calls),
            "unmatched_call_sites": len(unmatched_calls),
            "menu_item_count": sum(len(item["items"]) for item in menu_records),
        },
        "icons": {
            "canonical_records": len(icon_records),
            "used_icon_classes": sum(int(item["legacy"]["source_occurrences"]) > 0 for item in icon_records),
            "icon_map_records": 1, "mappings": len(icon_map["mappings"]), "icon_font_asset_id": icon_font_asset_id,
        },
        "advertising": {
            "creative_records": len(creative_records), "placement_records": len(placement_records),
            "active_placements": active_placements, "inactive_placements": inactive_placements,
            "active_component_call_sites": len(ad_calls),
            "advertiser_records": 0, "campaign_records": 0, "tracking_metrics_observed": False,
            "ad13_active_placement_unconfirmed": True,
        },
        "media": {
            "canonical_records": len(media_records), "content_media_source_paths": media_counts["content_media_source_paths"],
            "remote_creative_assets": media_counts["remote_assets"],
            "missing_exact_paths": media_summary.get("missing_exact_paths", 0),
            "verified_same_identity_fallbacks": media_summary.get("verified_same_identity_alternate_renditions", 0),
            "webp_only_fallbacks": media_summary.get("webp_only_fallbacks", 0),
            "external_fonts_unresolved": len(unresolved_font_urls),
            "external_fonts_resolved": len(resolved_font_urls),
            "vazir_font_faces": len(vazir_manifest.get("faces", [])),
            "vazir_font_binary_variants": sum(len(face.get("files", [])) for face in vazir_manifest.get("faces", [])),
            "blob_validation_errors": len(media_errors) + len(vazir_errors),
        },
        "design": {
            "design_token_records": len(design_tokens), "theme_records": 1,
            "source_style_file_count": style_file_count,
            "application_style_file_count": application_style_file_count,
            "vendor_style_file_count_excluded": style_file_count - application_style_file_count,
            "breakpoint_tokens": len(breakpoints),
        },
        "site_settings": {"canonical_records": len(settings)},
        "exceptions": {
            "canonical_records": sum(1 for item in new_records if item["type"] == "migration_exception"),
            "open": sum(1 for item in new_records if item["type"] == "migration_exception" and item.get("resolution_status") == "open"),
            "accepted": sum(1 for item in new_records if item["type"] == "migration_exception" and item.get("resolution_status") == "accepted"),
            "resolved": sum(1 for item in new_records if item["type"] == "migration_exception" and item.get("resolution_status") == "resolved"),
        },
        "relationships": {
            "canonical_records": len(relationship_records), "relationship_type_counts": relationship_counts,
            "forward_sources": len(forward), "reverse_targets": len(reverse), "adjacency_nodes": len(adjacency),
        },
        "integrity": {
            "schema_validated_records": len(new_records) + len(relationship_records),
            "reference_errors": len(errors), "success": not errors,
        },
        "outputs": {
            "file_count": len(files) + 1,
            "sha256": {path: hashlib.sha256(content.encode("utf-8")).hexdigest() for path, content in sorted(files.items())},
        },
        "scope_boundary": "No component runtime registry, page call graph, advertiser identity, campaign, or impression/click telemetry is inferred. Existing source snapshots remain evidence inputs only.",
        "errors": errors,
    }
    files["migration/reports/additional-canonical-promotion.json"] = json_bytes(report)
    return files, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare generated records with the committed corpus")
    args = parser.parse_args()
    files, report = promote()
    if not report["integrity"]["success"]:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1
    mismatches = []
    for relative, expected in files.items():
        path = ROOT / relative
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != expected:
                mismatches.append(relative)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(expected, encoding="utf-8")
    generated_roots = (
        "content/menus", "content/icons", "content/advertising", "content/media-assets",
        "content/site-settings", "content/design-tokens", "content/themes", "content/pages",
        "content/exceptions", "relationships/presentation", "database/relationships/presentation",
    )
    if args.check:
        expected_paths = set(files)
        for folder in generated_roots:
            for path in (ROOT / folder).rglob("*"):
                if path.is_file() and str(path.relative_to(ROOT)) not in expected_paths:
                    mismatches.append(str(path.relative_to(ROOT)))
        if mismatches:
            print("additional canonical database is not reproducible:")
            for path in sorted(set(mismatches))[:100]:
                print(f" - {path}")
            return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
