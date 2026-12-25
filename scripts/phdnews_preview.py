#!/usr/bin/env python3
"""Build a read-only, minimal HTML projection of the canonical PhDNews database."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import mimetypes
import os
import posixpath
import re
import shutil
import subprocess
import sys
import time
import tempfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from markdown_it import MarkdownIt

try:
    from scripts import content_security, phdnews_content, phdnews_preview_families as preview_families, phdnews_preview_incremental as preview_incremental, media_asset_manifest
except ModuleNotFoundError:
    import content_security
    import phdnews_content
    import phdnews_preview_families as preview_families
    import phdnews_preview_incremental as preview_incremental
    import media_asset_manifest

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.3.0"
ROBOTS = "noindex, nofollow, noarchive, nosnippet, noimageindex"
FAMILIES = {
    "articles": ("article",), "authors": ("author",),
    "categories": ("category",), "tags": ("tag",), "topics": ("topic",),
    "discussions": ("discussion_entry",), "media": ("media_asset",),
    "menus": ("menu",), "icons": ("icon",), "icon-maps": ("icon_map",),
    "pages": ("page_definition",), "component-definitions": ("component_definition",),
    "design-tokens": ("design_token",), "themes": ("theme",),
    "responsive-contracts": ("responsive_contract",), "site-settings": ("site_setting",),
    "ad-creatives": ("creative",), "ad-placements": ("placement",),
    "advertisers": ("advertiser",), "campaigns": ("campaign",),
    "source-records": ("source_record",), "migration-exceptions": ("migration_exception",),
    "relationships": ("relationship",),
}
TYPE_FAMILY = {kind: family for family, kinds in FAMILIES.items() for kind in kinds}
RTL = {"ar", "fa", "he", "ps", "ur"}
ID_SUFFIX = re.compile(r"^[A-Za-z0-9._-]+$")
BLOCK_OPEN = re.compile(r"^:::\s*([a-z][a-z0-9_]*)\s*$")
TYPED_LINK = re.compile(r"^phdnews://(article|category|tag|media)/([A-Za-z0-9._-]+)(?:#([A-Za-z0-9._:-]+))?$")
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"}
MD = MarkdownIt("default", {"html": False, "linkify": False, "typographer": False, "breaks": False})


class PreviewError(ValueError):
    pass


def suffix(identity: str) -> str:
    if not isinstance(identity, str) or ":" not in identity:
        raise PreviewError(f"invalid record identity: {identity!r}")
    value = identity.split(":", 1)[1]
    if not ID_SUFFIX.fullmatch(value):
        raise PreviewError(f"unsafe record identity: {identity!r}")
    return value


def route(record: dict) -> PurePosixPath:
    kind = str(record.get("type") or "unknown")
    family = TYPE_FAMILY.get(kind)
    if family:
        return PurePosixPath(family) / suffix(record["id"]) / "index.html"
    if not re.fullmatch(r"[a-z][a-z0-9_]*", kind):
        raise PreviewError(f"unsafe preview record type: {kind!r}")
    return PurePosixPath("other-records") / kind.replace("_", "-") / suffix(record["id"]) / "index.html"


def rel(from_file: PurePosixPath, target: PurePosixPath) -> str:
    return posixpath.relpath(str(target), str(from_file.parent))


def title(record: dict) -> str:
    if record.get("type") == "relationship":
        return f'{record.get("relationship_type") or "relationship"} · {record.get("id") or ""}'
    for key in ("title", "display_name", "name", "token_name", "key", "slot_key", "relationship_type", "route", "renderer_key"):
        value = record.get(key)
        if value not in (None, ""):
            return str(value)
    return str(record.get("id") or "Untitled")


def lang_dir(record: dict) -> tuple[str, str]:
    locale = record.get("locale") or "und"
    language = locale.split("-", 1)[0].lower()
    return locale, "rtl" if language in RTL else "ltr"


def document(page_title: str, locale: str, body: str, current: PurePosixPath, source_sha: str) -> str:
    language = locale.split("-", 1)[0].lower() if locale != "und" else "en"
    direction = "rtl" if language in RTL else "ltr"
    css = html.escape(rel(current, PurePosixPath("assets/preview.css")), quote=True)
    home = html.escape(rel(current, PurePosixPath("index.html")), quote=True)
    source_footer = (
        f'<footer>Technical preview · source <bdi dir="ltr">{source_sha}</bdi></footer>'
        if current.as_posix() in {"index.html", "diagnostics/index.html"}
        else '<footer>Technical preview · read-only</footer>'
    )
    return (
        '<!doctype html>\n'
        f'<html lang="{html.escape(locale, quote=True)}" dir="{direction}">\n<head>\n'
        '<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<meta name="robots" content="{ROBOTS}">\n'
        f'<title>{html.escape(page_title)}</title>\n'
        f'<link rel="stylesheet" href="{css}">\n</head>\n<body>\n'
        f'<header><a href="{home}">Database Preview</a></header>\n'
        f'<main>{body}</main>\n'
        f'{source_footer}\n'
        '</body>\n</html>\n'
    )


def checked_path(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise PreviewError(f"invalid local asset path: {relative!r}")
    base = root.resolve()
    try:
        path = (base / relative).resolve(strict=True)
        path.relative_to(base)
    except (OSError, ValueError) as exc:
        raise PreviewError(f"asset path missing or outside repository: {relative}") from exc
    if not path.is_file():
        raise PreviewError(f"asset is not a regular file: {relative}")
    return path


def copy_fonts(root: Path, out: Path) -> None:
    manifest = json.loads((root / "assets/fonts/vazir/manifest.json").read_text(encoding="utf-8"))
    license_info = manifest.get("license") or {}
    if license_info.get("name") != "SIL Open Font License 1.1":
        raise PreviewError("Vazir font license is not verified")
    license_file = checked_path(root, license_info["file"])
    if "SIL OPEN FONT LICENSE Version 1.1" not in license_file.read_text(encoding="utf-8"):
        raise PreviewError("Vazir OFL license content mismatch")
    target = out / "assets/fonts/vazir"
    target.mkdir(parents=True, exist_ok=True)
    for face in manifest.get("faces", []):
        font = next((f for f in face.get("files", []) if f.get("format") == "woff2"), None)
        if not font:
            raise PreviewError(f"Vazir face {face.get('name')} has no WOFF2 file")
        source = checked_path(root, font["path"])
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != font.get("sha256"):
            raise PreviewError(f"Vazir font digest mismatch: {font['path']}")
        (target / source.name).write_bytes(data)
    shutil.copyfile(license_file, target / "OFL.txt")


def chosen_variant(record: dict, build_inputs: dict) -> dict:
    variants = []
    for index, variant in enumerate(record.get("variants") or []):
        if not isinstance(variant, dict):
            continue
        manifest_variant = next(
            (item for item in (build_inputs.get("variants") or []) if item.get("index") == index),
            None,
        )
        path = (manifest_variant or {}).get("path")
        if path:
            variants.append({**variant, "path": path})
    if not variants:
        return {
            "path": build_inputs.get("primary_path"),
            "byte_size": record.get("byte_size"),
            "sha256": record.get("sha256"),
            "git_blob_sha1": record.get("git_blob_sha1"),
            "mime_type": record.get("mime_type"),
        }
    large = [v for v in variants if int(v.get("width") or 0) >= 640 and int(v.get("height") or 0) >= 360]
    return min(large or variants, key=lambda v: (int(v.get("byte_size") or 2**63 - 1), str(v["path"])))


def copy_media(identity: str, records: dict, root: Path, out: Path, cache: dict, warnings: list[str]):
    if identity in cache:
        return cache[identity]
    entry = records.get(identity)
    if not entry or entry[0].get("type") != "media_asset":
        warnings.append(f"{identity}: media record is missing")
        return None
    record = entry[0]
    if record.get("media_type") != "image":
        warnings.append(f"{identity}: non-image media is metadata-only")
        return None
    permission = (record.get("rights") or {}).get("permission_status")
    if permission not in {"verified", "not_applicable"}:
        warnings.append(f"{identity}: local bytes not copied because media rights are {permission or 'missing'}; a validated remote source may still be displayed")
        return None
    build_inputs = media_asset_manifest.media_build_inputs(root, identity, record)
    variant = chosen_variant(record, build_inputs)
    try:
        source = checked_path(root, variant.get("path"))
    except PreviewError as exc:
        warnings.append(f"{identity}: {exc}")
        return None
    ext = source.suffix.lower()
    mime = variant.get("mime_type") or record.get("mime_type") or mimetypes.guess_type(source.name)[0]
    if ext not in IMAGE_EXTENSIONS or mime not in {"image/jpeg", "image/png", "image/webp", "image/gif", "image/avif"}:
        warnings.append(f"{identity}: unsafe or unsupported image format omitted")
        return None
    data = source.read_bytes()
    expected_size = variant.get("byte_size")
    same_asset = variant.get("path") == build_inputs.get("primary_path")
    expected_sha = variant.get("sha256") or (record.get("sha256") if same_asset else None)
    expected_blob = variant.get("git_blob_sha1") or (record.get("git_blob_sha1") if same_asset else None)
    if expected_size is not None and len(data) != expected_size:
        warnings.append(f"{identity}: asset byte-size mismatch")
        return None
    if expected_sha and hashlib.sha256(data).hexdigest() != expected_sha:
        warnings.append(f"{identity}: asset SHA-256 mismatch")
        return None
    blob_sha = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
    if expected_blob and blob_sha != expected_blob:
        warnings.append(f"{identity}: Git blob SHA mismatch")
        return None
    target = PurePosixPath("assets/media") / f"{suffix(identity)}{ext}"
    destination = out.joinpath(*target.parts)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    cache[identity] = target
    return target

def rewrite_tokens(tokens, current, records, root, out, copied, warnings, label):
    type_names = {"article": "article", "category": "category", "tag": "tag", "media": "media_asset"}
    for token in tokens:
        if token.children:
            rewrite_tokens(token.children, current, records, root, out, copied, warnings, label)
        if token.type == "image":
            src = token.attrGet("src") or ""
            alt = token.attrGet("alt") or token.content or "image"
            match = TYPED_LINK.fullmatch(src)
            if not match or match.group(1) != "media":
                warnings.append(f"{label}: image source is not a typed media reference")
                token.type, token.tag, token.nesting, token.attrs, token.children = "text", "", 0, None, None
                token.content = f"[Image unavailable: {alt}]"
                continue
            identity = f"media_asset:{match.group(2)}"
            asset = copy_media(identity, records, root, out, copied, warnings)
            media_entry = records.get(identity)
            media_record = media_entry[0] if media_entry else {}
            remote_url = remote_media_url(media_record)
            if asset is None and remote_url is None:
                token.type, token.tag, token.nesting, token.attrs, token.children = "text", "", 0, None, None
                token.content = f"[Image unavailable: {alt}]"
            else:
                token.attrSet("src", rel(current, asset) if asset is not None else remote_url)
                token.attrSet("alt", alt)
                token.attrSet("loading", "lazy")
                token.attrSet("decoding", "async")
                if asset is None:
                    token.attrSet("referrerpolicy", "no-referrer")
        elif token.type == "link_open":
            href = token.attrGet("href") or ""
            if href.startswith("phdnews://"):
                match = TYPED_LINK.fullmatch(href)
                if not match:
                    token.attrSet("href", "#")
                    token.attrSet("class", "broken-reference")
                    warnings.append(f"{label}: malformed internal link {href}")
                    continue
                kind, key, fragment = match.groups()
                identity = f"{type_names[kind]}:{key}"
                target = records.get(identity)
                if not target or target[0].get("type") != type_names[kind]:
                    token.attrSet("href", "#")
                    token.attrSet("class", "broken-reference")
                    warnings.append(f"{label}: unresolved internal link {identity}")
                    continue
                destination = rel(current, route(target[0]))
                token.attrSet("href", destination + (f"#{fragment}" if fragment else ""))
            else:
                reason = content_security.validate_url_destination(href)
                if reason:
                    token.attrSet("href", "#")
                    token.attrSet("class", "unsafe-link")
                    warnings.append(f"{label}: unsafe Markdown link {href!r}: {reason}")
                elif urlsplit(href).scheme in {"http", "https"}:
                    token.attrSet("target", "_blank")
                    token.attrSet("rel", "noopener noreferrer")


def render_markdown(source, current, records, root, out, copied, warnings, label):
    tokens = MD.parse(source or "")
    rewrite_tokens(tokens, current, records, root, out, copied, warnings, label)
    return MD.renderer.render(tokens, MD.options, {})


def parse_blocks(body: str, label: str):
    lines = (body or "").splitlines()
    result, warnings, markdown = [], [], []

    def flush():
        if markdown:
            result.append(("markdown", "\n".join(markdown)))
            markdown.clear()

    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("\\:::"):
            markdown.append(line[1:])
            i += 1
            continue
        opening = BLOCK_OPEN.fullmatch(line)
        if not opening:
            markdown.append(line)
            i += 1
            continue
        flush()
        kind = opening.group(1)
        close = next((j for j in range(i + 1, len(lines)) if lines[j] == ":::"), None)
        nested = next((j for j in range(i + 1, len(lines)) if BLOCK_OPEN.fullmatch(lines[j])), None)
        if nested is not None and (close is None or nested < close):
            raw = "\n".join(lines[i:nested + 1])
            warnings.append(f"{label}: nested typed block directive")
            result.append(("invalid", raw))
            i = nested + 1
            continue
        if close is None:
            warnings.append(f"{label}: block {kind} has no closing delimiter")
            result.append(("invalid", "\n".join(lines[i:])))
            break
        raw = "\n".join(lines[i + 1:close])
        try:
            for token in yaml.scan(raw):
                if isinstance(token, (yaml.tokens.AliasToken, yaml.tokens.AnchorToken, yaml.tokens.TagToken)):
                    raise PreviewError("YAML aliases, anchors and explicit tags are forbidden")
            props = yaml.load(raw, Loader=phdnews_content.StrictSafeLoader)
            if not isinstance(props, dict):
                raise PreviewError("block props must be a YAML mapping")
            phdnews_content._validate_yaml_values(props)
            result.append(("block", kind, props, raw))
        except (yaml.YAMLError, ValueError, PreviewError) as exc:
            warnings.append(f"{label}: invalid {kind} block props: {exc}")
            result.append(("invalid", "\n".join(lines[i:close + 1])))
        i = close + 1
    flush()
    return result, warnings


def safe_link(url, label, warnings, record_id):
    reason = content_security.validate_url_destination(url)
    if reason or urlsplit(url).scheme not in {"http", "https", "mailto", "tel"}:
        warnings.append(f"{record_id}: unsafe typed-block URL omitted")
        return html.escape(label)
    target = ' target="_blank" rel="noopener noreferrer"' if urlsplit(url).scheme in {"http", "https"} else ""
    return f'<a href="{html.escape(url, quote=True)}"{target}>{html.escape(label)}</a>'


def remote_media_url(record: dict) -> str | None:
    """Return a safe externally hosted image URL without copying or rehosting bytes."""
    if not isinstance(record, dict) or record.get("media_type") != "image":
        return None
    url = record.get("source_url")
    if not isinstance(url, str) or not url:
        return None
    parsed = urlsplit(url)
    reason = content_security.validate_url_destination(url)
    if reason or parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
        return None
    return url


def media_figure(identity, alt, caption, current, records, root, out, copied, warnings, label):
    asset = copy_media(identity, records, root, out, copied, warnings)
    media_entry = records.get(identity)
    media = media_entry[0] if media_entry else {}
    remote_url = remote_media_url(media)
    if asset is None and remote_url is None:
        alt_text = alt or media.get("alt_text") or ""
        caption_text = caption or media.get("caption") or ""
        details = f'<p>Alt text: {html.escape(str(alt_text))}</p>' if alt_text else ""
        if caption_text:
            details += f'<figcaption>{html.escape(str(caption_text))}</figcaption>'
        return f'<figure class="placeholder"><p>Media unavailable: {html.escape(identity)}</p>{details}</figure>'
    src = html.escape(rel(current, asset) if asset is not None else remote_url, quote=True)
    alt = alt or media.get("alt_text") or ""
    caption = caption or media.get("caption")
    remote_attr = ' referrerpolicy="no-referrer"' if asset is None else ""
    result = f'<figure><img src="{src}" alt="{html.escape(str(alt), quote=True)}" loading="lazy" decoding="async"{remote_attr}>'
    if caption:
        result += f'<figcaption>{html.escape(str(caption))}</figcaption>'
    return result + "</figure>"


def render_block(kind, props, schema, current, records, root, out, copied, warnings, label):
    value = {"block_type": kind, "version": 1, "props": props}
    errors = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value), key=lambda e: (list(e.absolute_path), e.message))
    if errors:
        reason = "; ".join(error.message for error in errors[:3])
        warnings.append(f"{label}: invalid {kind} block: {reason}")
        return f'<aside class="warning">Unsupported {html.escape(kind)} block: {html.escape(reason)}</aside>'
    if kind == "image":
        return media_figure(props["media_id"], props.get("alt", ""), props.get("caption", ""), current, records, root, out, copied, warnings, label)
    if kind == "gallery":
        return '<section class="gallery">' + "".join(
            media_figure(item["media_id"], item.get("alt", ""), item.get("caption", ""), current, records, root, out, copied, warnings, label)
            for item in props["items"]
        ) + "</section>"
    if kind == "quote":
        result = f'<blockquote><p>{html.escape(props["text"])}</p>'
        if props.get("attribution"):
            result += f'<footer>{html.escape(props["attribution"])}</footer>'
        if props.get("source_url"):
            result += f'<p>{safe_link(props["source_url"], "Source", warnings, label)}</p>'
        return result + "</blockquote>"
    if kind == "table":
        head = "".join(f"<th>{html.escape(str(v))}</th>" for v in props["columns"])
        rows = []
        for row in props["rows"]:
            if len(row) != len(props["columns"]):
                warnings.append(f"{label}: table row width differs from column count")
            cells = list(row[:len(props["columns"])]) + [""] * max(0, len(props["columns"]) - len(row))
            rows.append("<tr>" + "".join(f"<td>{html.escape(str(v if v is not None else ''))}</td>" for v in cells) + "</tr>")
        return '<div class="table-wrap"><table><thead><tr>' + head + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"
    if kind == "embed":
        link = safe_link(props["url"], props.get("title") or props["provider"], warnings, label)
        caption = f'<p>{html.escape(props["caption"])}</p>' if props.get("caption") else ""
        return f'<section class="placeholder">Embed ({html.escape(props["provider"])}): {link}{caption}</section>'
    if kind == "faq":
        items = "".join(
            f'<details><summary>{html.escape(item["question"])}</summary><p>{html.escape(item["answer"])}</p></details>'
            for item in props["items"]
        )
        return f'<section class="faq">{items}</section>'
    if kind == "related_content":
        links = []
        for identity in props["items"]:
            target = records.get(identity)
            if not target or target[0].get("type") not in TYPE_FAMILY:
                warnings.append(f"{label}: related content is missing or not rendered: {identity}")
                links.append(f"<li>{html.escape(identity)} (unavailable)</li>")
            else:
                href = rel(current, route(target[0]))
                links.append(f'<li><a href="{html.escape(href, quote=True)}">{html.escape(title(target[0]))}</a></li>')
        return '<section><h2>Related content</h2><ul>' + "".join(links) + "</ul></section>"
    if kind == "subscription":
        parts = ['<section class="placeholder"><strong>Subscription block · preview only</strong>']
        if props.get("heading"):
            parts.append(f"<h3>{html.escape(props['heading'])}</h3>")
        if props.get("body"):
            parts.append(f"<p>{html.escape(props['body'])}</p>")
        if props.get("cta_url"):
            parts.append(f"<p>{safe_link(props['cta_url'], props.get('cta_label') or 'Open', warnings, label)}</p>")
        return "".join(parts) + "</section>"
    if kind == "source":
        accessed = f'<small> · {html.escape(props["accessed_at"])}</small>' if props.get("accessed_at") else ""
        return f'<p class="source">Source: {safe_link(props["url"], props["label"], warnings, label)}{accessed}</p>'
    if kind == "form":
        heading = f"<h3>{html.escape(props['title'])}</h3>" if props.get("title") else ""
        description = f"<p>{html.escape(props['description'])}</p>" if props.get("description") else ""
        return f'<section class="placeholder">Form preview only · {html.escape(props["form_id"])}{heading}{description}</section>'
    if kind == "legacy_html":
        warnings.append(f"{label}: untrusted legacy HTML displayed as escaped source")
        return f'<aside class="warning">Untrusted legacy HTML (escaped)</aside><pre><code>{html.escape(props["html"])}</code></pre>'
    warnings.append(f"{label}: no renderer for block type {kind}")
    return f'<aside class="warning">No renderer for {html.escape(kind)}</aside>'


def render_body(body, record, current, records, schema, root, out, copied, warnings):
    identity = record.get("id", str(current))
    if record.get("body_format") == "legacy_html" or record.get("biography_format") == "legacy_html":
        warnings.append(f"{identity}: legacy HTML displayed as escaped source")
        return f"<pre><code>{html.escape(body)}</code></pre>"
    segments, parse_warnings = parse_blocks(body, identity)
    warnings.extend(parse_warnings)
    output = []
    for segment in segments:
        if segment[0] == "markdown":
            output.append(render_markdown(segment[1], current, records, root, out, copied, warnings, identity))
        elif segment[0] == "block":
            output.append(render_block(segment[1], segment[2], schema, current, records, root, out, copied, warnings, identity))
        else:
            warnings.append(f"{identity}: invalid typed block displayed as escaped source")
            output.append(f'<aside class="warning">Invalid typed block</aside><pre><code>{html.escape(segment[1])}</code></pre>')
    return "\n".join(output)


def build_reverse_references(records):
    return preview_incremental.build_reverse_references(records, parse_blocks)


def render_relationships(record, current, records, warnings, body=""):
    items, seen = [], set()
    for field, identity in preview_incremental.preview_reference_fields(record, body, records, parse_blocks):
        if not isinstance(identity, str) or identity in seen:
            continue
        seen.add(identity)
        target = records.get(identity)
        if not target:
            warnings.append(f"{record.get('id')}: unresolved {field} reference {identity}")
            items.append(f"<li>{html.escape(field)}: {html.escape(identity)} (unresolved)</li>")
        elif target[0].get("type") in TYPE_FAMILY:
            href = rel(current, route(target[0]))
            items.append(f'<li>{html.escape(field)}: <a href="{html.escape(href, quote=True)}">{html.escape(title(target[0]))}</a></li>')
    return '<section><h2>Relationships</h2><ul>' + "".join(items) + "</ul></section>" if items else ""


def render_incoming(identity, current, reverse, records):
    items = []
    for source_id, field in reverse.get(identity, []):
        source = records.get(source_id)
        if not source or source[0].get("type") not in TYPE_FAMILY:
            continue
        href = rel(current, route(source[0]))
        items.append(f'<li>{html.escape(field)}: <a href="{html.escape(href, quote=True)}">{html.escape(title(source[0]))}</a></li>')
    return '<section><h2>Referenced by</h2><ul>' + "".join(items) + "</ul></section>" if items else ""


def render_record(identity, entry, records, reverse, schema, root, out, copied, warnings, source_sha, icon_context):
    record, _path, body = entry
    current = route(record)
    locale, _direction = lang_dir(record)
    kind = record.get("type")
    content = ""
    if kind == "article":
        content = render_body(body, record, current, records, schema, root, out, copied, warnings)
    elif kind == "author":
        bio = record.get("biography") or body
        if bio:
            author = dict(record, body_format=record.get("biography_format", "markdown"))
            content = render_body(str(bio), author, current, records, schema, root, out, copied, warnings)
    elif kind in {"category", "tag", "topic"} and record.get("description"):
        content = render_markdown(str(record["description"]), current, records, root, out, copied, warnings, identity)
    elif kind == "discussion_entry":
        content = render_body(body or record.get("content") or record.get("body") or "", record, current, records, schema, root, out, copied, warnings)
    elif kind == "media_asset" and record.get("media_type") == "image":
        content = media_figure(identity, record.get("alt_text", ""), record.get("caption", ""), current, records, root, out, copied, warnings, identity)
        content += preview_families.render_special_record(
            record, identity, current, records, route, rel, title, safe_link, icon_context, warnings, root
        ) or ""
    else:
        content = preview_families.render_special_record(
            record, identity, current, records, route, rel, title, safe_link, icon_context, warnings
        ) or ""

    metadata = []
    for key in ("published_at", "modified_at", "created_at", "updated_at", "reading_time_minutes", "media_type", "mime_type", "width", "height", "rights"):
        if key in record:
            value = json.dumps(record[key], ensure_ascii=False, sort_keys=True) if isinstance(record[key], (dict, list)) else str(record[key])
            metadata.append(f"<tr><th>{html.escape(key)}</th><td><bdi dir=\"auto\">{html.escape(value)}</bdi></td></tr>")
    metadata_html = '<section><h2>Metadata</h2><table><tbody>' + "".join(metadata) + "</tbody></table></section>" if metadata else ""
    raw = html.escape(json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2))
    excerpt = record.get("excerpt") or record.get("summary")
    excerpt_html = f'<p class="excerpt">{html.escape(str(excerpt))}</p>' if excerpt else ""
    status = html.escape(str(record.get("status") or "unspecified"))
    body_html = (
        f'<p class="record-id"><bdi dir="ltr">{html.escape(identity)}</bdi></p>'
        f'<h1>{html.escape(title(record))}</h1><span class="status">{status}</span>{excerpt_html}'
        f'<article>{content}</article>'
        f'{metadata_html}{render_relationships(record, current, records, warnings, body)}{render_incoming(identity, current, reverse, records)}'
        f'<details><summary>Raw record data</summary><pre><code>{raw}</code></pre></details>'
    )
    return document(title(record), locale, body_html, current, source_sha)


def render_family(family, kinds, records, source_sha, icon_context, warnings):
    current = PurePosixPath(family) / "index.html"
    entries = [
        (identity, entry[0])
        for identity, entry in records.items()
        if entry[0].get("type") in kinds
    ]
    entries.sort(key=lambda pair: (title(pair[1]).casefold(), pair[0]))
    body = preview_families.render_family_index(
        family, entries, current, records, route, rel, title, icon_context, warnings
    )
    return document(family.replace("-", " ").title(), "fa-IR", body, current, source_sha)


def render_root(records, source_sha, families):
    items = []
    for family, kinds in families.items():
        count = sum(1 for entry in records.values() if entry[0].get("type") in kinds)
        items.append(f'<li><a href="{family}/index.html">{html.escape(family.replace("-", " ").title())}</a><span>{count} records</span></li>')
    body = (
        "<h1>Minimal Database Preview</h1>"
        f"<p>{len(records)} canonical records · read-only technical rendering; not the immutable public release state.</p>"
        f'<ul class="families">{"".join(items)}</ul>'
        '<p><a href="diagnostics/index.html">Render diagnostics</a></p>'
        f'<p>Source SHA: <bdi dir="ltr">{source_sha}</bdi></p>'
    )
    return document("Minimal Database Preview", "fa-IR", body, PurePosixPath("index.html"), source_sha)


def write_page(out, relative, content):
    path = out.joinpath(*relative.parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def media_asset_fingerprints(records, root):
    fingerprints = {}
    allowed_mime = {"image/jpeg", "image/png", "image/webp", "image/gif", "image/avif"}
    for identity, (record, _path, _body) in records.items():
        if record.get("type") != "media_asset":
            continue
        permission = (record.get("rights") or {}).get("permission_status")
        if record.get("media_type") != "image":
            fingerprints[identity] = {"mode": "metadata-only"}
            continue
        if permission not in {"verified", "not_applicable"}:
            fingerprints[identity] = {"mode": "omitted", "permission": permission or "missing"}
            continue
        build_inputs = media_asset_manifest.media_build_inputs(root, identity)
        variant = chosen_variant(record, build_inputs)
        build_path = variant.get("path")
        if not isinstance(build_path, str) or not build_path:
            fingerprints[identity] = {"mode": "missing", "build_input_path": None}
            continue
        try:
            source = checked_path(root, build_path)
        except PreviewError:
            fingerprints[identity] = {"mode": "missing", "build_input_path": build_path}
            continue
        ext = source.suffix.lower()
        mime = variant.get("mime_type") or record.get("mime_type") or mimetypes.guess_type(source.name)[0]
        if ext not in IMAGE_EXTENSIONS or mime not in allowed_mime:
            fingerprints[identity] = {"mode": "invalid", "reason": "unsupported-format", "build_input_path": build_path}
            continue
        data = source.read_bytes()
        expected_size = variant.get("byte_size")
        same_asset = build_path == build_inputs.get("primary_path")
        expected_sha = variant.get("sha256") or (record.get("sha256") if same_asset else None)
        expected_blob = variant.get("git_blob_sha1") or (record.get("git_blob_sha1") if same_asset else None)
        if expected_size is not None and len(data) != expected_size:
            fingerprints[identity] = {"mode": "invalid", "reason": "byte-size-mismatch", "build_input_path": build_path}
            continue
        if expected_sha and hashlib.sha256(data).hexdigest() != expected_sha:
            fingerprints[identity] = {"mode": "invalid", "reason": "sha256-mismatch", "build_input_path": build_path}
            continue
        blob_sha = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
        if expected_blob and blob_sha != expected_blob:
            fingerprints[identity] = {"mode": "invalid", "reason": "git-blob-mismatch", "build_input_path": build_path}
            continue
        fingerprints[identity] = {
            "mode": "copied",
            "build_input_path": build_path,
            "sha256": hashlib.sha256(data).hexdigest(),
            "byte_size": len(data),
            "mime_type": mime,
            "output_path": f"assets/media/{suffix(identity)}{ext}",
        }
    return fingerprints

def build_site(records, root, out, source_sha, block_schema, initial_warnings=None, changed_paths=None, force_full_reason=None):
    started = time.perf_counter()
    out = Path(out)
    state_dir = out.parent / f"{out.name}-state"
    out.parent.mkdir(parents=True, exist_ok=True)

    config, schemas, toolchain = preview_incremental.config_fingerprint(
        root, VERSION, sys.version.split()[0]
    )
    assets_digest = preview_incremental.asset_digest(root)
    expected_cache = {
        "schema_version": preview_incremental.CACHE_SCHEMA_VERSION,
        "renderer_version": VERSION,
        "dependency_graph_version": preview_incremental.DEPENDENCY_GRAPH_VERSION,
        "config_fingerprint": config,
        "schema_digest": schemas,
        "toolchain_digest": toolchain,
    }
    previous_manifest, validation_reason = preview_incremental.validate_previous_state(out, state_dir, expected_cache)
    requested_mode, classification_reason = preview_incremental.classify_changed_paths(changed_paths)
    cache_miss_reason = force_full_reason or validation_reason or classification_reason
    if previous_manifest is None or requested_mode == "full" or force_full_reason:
        build_mode = "full"
        cache_hit = False
    else:
        build_mode = requested_mode
        cache_hit = True

    def remove_path(path):
        path = Path(path)
        if path.is_symlink() or not path.is_dir():
            path.unlink(missing_ok=True)
        elif path.exists():
            shutil.rmtree(path)

    work_out = out.with_name(f".{out.name}.staging")
    work_state = state_dir.with_name(f".{state_dir.name}.staging")
    backup_out = out.with_name(f".{out.name}.previous")
    backup_state = state_dir.with_name(f".{state_dir.name}.previous")
    for path in (work_out, work_state, backup_out, backup_state):
        remove_path(path)

    phase_timings = {}
    phase = time.perf_counter()
    try:
        if cache_hit:
            shutil.copytree(out, work_out)
        else:
            work_out.mkdir(parents=True, exist_ok=True)
        work_state.mkdir(parents=True, exist_ok=True)
        phase_timings["prepare"] = round(time.perf_counter() - phase, 4)

        # Assets are cheap to refresh and are independent of HTML page rendering.
        phase = time.perf_counter()
        remove_path(work_out / "assets")
        (work_out / "assets").mkdir(parents=True, exist_ok=True)
        global_warnings = list(initial_warnings or [])
        copied = {}
        copy_fonts(root, work_out)
        icon_context = preview_families.copy_icon_font(root, work_out, records, global_warnings)
        for identity, (record, _path, _body) in sorted(records.items()):
            if record.get("type") == "media_asset":
                copy_media(identity, records, root, work_out, copied, global_warnings)

        icon_css = "@font-face{font-family:PhDNewsIcons;src:url('./fonts/phdnews-icons/ico.woff2') format('woff2');font-display:swap}" + chr(10) if icon_context.get("font_ready") else ""
        css = icon_css + """@font-face{font-family:Vazir;src:url('./fonts/vazir/Vazir-Regular.woff2') format('woff2');font-weight:400;font-display:swap}
@font-face{font-family:Vazir;src:url('./fonts/vazir/Vazir-Bold.woff2') format('woff2');font-weight:700;font-display:swap}
:root{font-family:Vazir,system-ui,sans-serif;color:#20242a;background:#fff}*{box-sizing:border-box}
body{margin:0;line-height:1.9}main{max-width:920px;margin:auto;padding:24px}header,footer{padding:12px 24px;border-bottom:1px solid #e5e7eb;color:#667085}footer{border-top:1px solid #e5e7eb;border-bottom:0}
a{color:#145da0;text-decoration:none}a:hover{text-decoration:underline}h1,h2,h3{line-height:1.5}small,.record-id{color:#667085}.status{display:inline-block;border:1px solid #d1d5db;border-radius:999px;padding:1px 9px;font-size:.8rem}
.record-card{margin:0 0 14px;padding:12px;border:1px solid #e5e7eb;border-radius:8px}.record-card p,.excerpt{color:#4b5563}
table{border-collapse:collapse;width:100%;margin:16px 0}th,td{border:1px solid #e5e7eb;padding:8px;text-align:start;vertical-align:top}th{background:#f8fafc}
img{max-width:100%;height:auto}figure{margin:16px 0}figcaption{color:#667085;font-size:.9rem}blockquote{padding:8px 16px;border-inline-start:3px solid #9ca3af;background:#f8fafc}
pre{overflow:auto;padding:12px;background:#f3f4f6;border-radius:8px;direction:ltr;text-align:left}.warning,.placeholder{padding:12px;border:1px solid #d1d5db;border-radius:8px;background:#fafafa}
 .broken-reference,.unsafe-link{color:#b91c1c}.table-wrap{overflow-x:auto}details{margin:12px 0}
.phdnews-icon{font-family:PhDNewsIcons;display:inline-block;direction:ltr;font-size:1.15em;line-height:1;vertical-align:middle}
.icon-preview-sample{font-size:2.5rem;padding:16px;border:1px solid #e5e7eb;border-radius:8px;display:inline-block}
.icon-glyph-unavailable{font-family:monospace;border:1px dashed #b91c1c;padding:2px 6px}
.menu-tree{padding-inline-start:24px}.menu-item{margin:8px 0;padding:6px;border-inline-start:1px solid #e5e7eb}
.menu-action-meta{display:block;color:#667085}.menu-commented-out{opacity:.65;text-decoration:line-through}
.family-records{list-style:none;padding:0}.record-card .phdnews-icon{margin-inline-end:8px}
"""
        (work_out / "assets" / "preview.css").write_text(css, encoding="utf-8", newline="\n")
        phase_timings["assets"] = round(time.perf_counter() - phase, 4)

        phase = time.perf_counter()
        reverse = build_reverse_references(records)
        media_fingerprints = media_asset_fingerprints(records, root)
        dependencies = preview_incremental.build_page_dependencies(
            records, reverse, FAMILIES, TYPE_FAMILY, route, parse_blocks
        )
        families = dict(FAMILIES)
        unknown_types = sorted({entry[0].get("type") for entry in records.values()} - set(TYPE_FAMILY))
        if unknown_types:
            families["other-records"] = tuple(unknown_types)
        counts = {
            family: sum(1 for entry in records.values() if entry[0].get("type") in kinds)
            for family, kinds in families.items()
        }
        if sum(counts.values()) != len(records):
            global_warnings.append(
                f"record family coverage mismatch: {sum(counts.values())} of {len(records)} records are assigned to a preview family"
            )

        previous_fingerprints = (previous_manifest or {}).get("page_fingerprints") or {}
        previous_page_warnings = (previous_manifest or {}).get("page_warnings") or {}
        previous_pages = {
            page["path"]: page["sha256"]
            for page in (previous_manifest or {}).get("pages", [])
        }
        page_fingerprints = {}
        page_warnings = {}
        rendered_paths = set()
        reused_paths = set()

        def reuse_or_render(path, fingerprint):
            old = previous_fingerprints.get(path)
            target = work_out / PurePosixPath(path)
            if (
                cache_hit
                and isinstance(old, dict)
                and old.get("fingerprint") == fingerprint
                and path in previous_pages
                and target.is_file()
            ):
                page_warnings[path] = sorted(set(previous_page_warnings.get(path, [])))
                reused_paths.add(path)
                return True
            return False

        for identity, entry in sorted(records.items()):
            record = entry[0]
            current = route(record)
            page_path = current.as_posix()
            dependency_ids = dependencies.get(page_path, [identity])
            page_fp = preview_incremental.record_page_fingerprint(
                identity, entry, dependency_ids, records, config, media_fingerprints
            )
            page_fingerprints[page_path] = {
                "fingerprint": page_fp,
                "dependencies": dependency_ids,
            }
            if reuse_or_render(page_path, page_fp):
                continue
            local_warnings = []
            content = render_record(
                identity, entry, records, reverse, block_schema, root, work_out,
                copied, local_warnings, source_sha, icon_context
            )
            write_page(work_out, current, content)
            page_warnings[page_path] = sorted(set(local_warnings))
            rendered_paths.add(page_path)

        for family, kinds in families.items():
            current = PurePosixPath(family) / "index.html"
            page_path = current.as_posix()
            dependency_ids = dependencies.get(page_path, [])
            page_fp = preview_incremental.family_page_fingerprint(family, kinds, records, config, dependency_ids)
            page_fingerprints[page_path] = {
                "fingerprint": page_fp,
                "dependencies": dependency_ids,
            }
            if reuse_or_render(page_path, page_fp):
                continue
            local_warnings = []
            content = render_family(family, kinds, records, source_sha, icon_context, local_warnings)
            write_page(work_out, current, content)
            page_warnings[page_path] = sorted(set(local_warnings))
            rendered_paths.add(page_path)

        root_path = "index.html"
        root_fp = preview_incremental.global_page_fingerprint("root", source_sha, config, counts)
        page_fingerprints[root_path] = {
            "fingerprint": root_fp,
            "dependencies": dependencies.get(root_path, sorted(records)),
        }
        write_page(work_out, PurePosixPath(root_path), render_root(records, source_sha, families))
        page_warnings[root_path] = []
        rendered_paths.add(root_path)

        not_found_path = "404.html"
        not_found_fp = preview_incremental.global_page_fingerprint("404", "", config)
        page_fingerprints[not_found_path] = {
            "fingerprint": not_found_fp,
            "dependencies": dependencies.get(not_found_path, []),
        }
        if not reuse_or_render(not_found_path, not_found_fp):
            not_found = '<h1>Page not found</h1><p>The requested record or route is not present in this database snapshot.</p>'
            write_page(
                work_out, PurePosixPath(not_found_path),
                document("Page not found", "en", not_found, PurePosixPath(not_found_path), source_sha)
            )
            page_warnings[not_found_path] = []
            rendered_paths.add(not_found_path)

        warnings = sorted(set(global_warnings + [
            warning for values in page_warnings.values() for warning in values
        ]))
        diagnostics_path = "diagnostics/index.html"
        diagnostics_fp = preview_incremental.global_page_fingerprint(
            "diagnostics", source_sha, config, warnings
        )
        page_fingerprints[diagnostics_path] = {
            "fingerprint": diagnostics_fp,
            "dependencies": dependencies.get(diagnostics_path, sorted(records)),
        }
        diagnostic_rows = "".join(f"<li>{html.escape(item)}</li>" for item in warnings)
        diagnostic_body = (
            f"<h1>Render diagnostics</h1><p>{len(warnings)} warning(s)</p>"
            + (f"<ul>{diagnostic_rows}</ul>" if diagnostic_rows else "<p>No warnings.</p>")
        )
        write_page(
            work_out, PurePosixPath(diagnostics_path),
            document("Render diagnostics", "en", diagnostic_body, PurePosixPath(diagnostics_path), source_sha)
        )
        page_warnings[diagnostics_path] = []
        rendered_paths.add(diagnostics_path)

        current_page_paths = set(page_fingerprints)
        deleted_paths = set()
        for page in work_out.rglob("*.html"):
            relative = page.relative_to(work_out).as_posix()
            if relative not in current_page_paths:
                page.unlink()
                deleted_paths.add(relative)
        for directory in sorted((p for p in work_out.rglob("*") if p.is_dir()), reverse=True):
            if directory != work_out and not any(directory.iterdir()):
                directory.rmdir()

        (work_out / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8", newline="\n")
        (work_out / ".nojekyll").write_text("", encoding="utf-8", newline="\n")
        html_files = sorted(path for path in work_out.rglob("*.html") if path.is_file())
        if not html_files:
            raise PreviewError("no HTML pages were generated")
        pages = [
            {"path": path.relative_to(work_out).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            for path in html_files
        ]
        icon_manifest = {
            "ready": bool(icon_context.get("font_ready")),
            "license": icon_context.get("license_name"),
            "source_commit": icon_context.get("source_commit"),
            "valid_icon_count": len(icon_context.get("valid_icons", set())),
        }
        manifest = {
            "schema_version": preview_incremental.CACHE_SCHEMA_VERSION,
            "renderer_version": VERSION,
            "dependency_graph_version": preview_incremental.DEPENDENCY_GRAPH_VERSION,
            "source_repository": "mojtaba-arvin/phdnews-md",
            "source_sha": source_sha,
            "config_fingerprint": config,
            "schema_digest": schemas,
            "toolchain_digest": toolchain,
            "asset_digest": assets_digest,
            "record_count": len(records),
            "record_counts": counts,
            "rendered_html_count": len(html_files),
            "copied_media_count": len(copied),
            "icon_font": icon_manifest,
            "warning_count": len(warnings),
            "warnings": warnings,
            "global_warnings": sorted(set(global_warnings)),
            "page_warnings": page_warnings,
            "page_fingerprints": page_fingerprints,
            "pages": pages,
        }
        manifest_text = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        (work_state / "manifest.json").write_text(manifest_text, encoding="utf-8", newline="\n")
        phase_timings["render_and_manifest"] = round(time.perf_counter() - phase, 4)

        backup_out = out.with_name(f".{out.name}.previous")
        backup_state = state_dir.with_name(f".{state_dir.name}.previous")
        remove_path(backup_out)
        remove_path(backup_state)
        if out.exists() or out.is_symlink():
            os.replace(out, backup_out)
        if state_dir.exists() or state_dir.is_symlink():
            os.replace(state_dir, backup_state)
        try:
            os.replace(work_out, out)
            os.replace(work_state, state_dir)
        except Exception:
            remove_path(out)
            remove_path(state_dir)
            if backup_out.exists() or backup_out.is_symlink():
                os.replace(backup_out, out)
            if backup_state.exists() or backup_state.is_symlink():
                os.replace(backup_state, state_dir)
            raise
        remove_path(backup_out)
        remove_path(backup_state)
    except Exception:
        remove_path(work_out)
        remove_path(work_state)
        raise

    elapsed_seconds = round(time.perf_counter() - started, 4)
    output_size_bytes = sum(path.stat().st_size for path in out.rglob("*") if path.is_file())
    return {
        "source_sha": source_sha,
        "record_count": len(records),
        "rendered_html_count": len(html_files),
        "record_counts": counts,
        "copied_media_count": len(copied),
        "icon_font": icon_manifest,
        "warning_count": len(warnings),
        "warnings": warnings,
        "state_dir": str(state_dir),
        "elapsed_seconds": elapsed_seconds,
        "build_mode": build_mode,
        "cache_hit": cache_hit,
        "cache_miss_reason": cache_miss_reason if not cache_hit else None,
        "changed_paths_available": changed_paths is not None,
        "changed_paths_available": changed_paths is not None,
        "changed_paths": sorted(changed_paths or []),
        "pages_rendered": len(rendered_paths),
        "pages_reused": len(reused_paths),
        "pages_deleted": len(deleted_paths),
        "output_size_bytes": output_size_bytes,
        "phase_timings": phase_timings,
    }

def validate_loaded_records(records):
    schemas, registry = phdnews_content.load_schema_registry()
    errors = []
    for record, path, body in records.values():
        kind = record.get("type")
        if kind not in schemas:
            errors.append(f"{path}: unsupported record type {kind!r}; add a versioned schema before import")
            continue
        errors.extend(phdnews_content.validate_record(record, path, schemas, registry))
        errors.extend(phdnews_content.validate_references(record, records, path))
        errors.extend(phdnews_content.validate_body_links(body, records, path))
        errors.extend(phdnews_content.validate_markdown_body(body, kind, path))
    return errors


def detect_changed_paths(root: Path, base_sha: str, head_sha: str):
    if not re.fullmatch(r"[0-9a-f]{40}", base_sha or ""):
        return None, "base SHA missing or invalid; full build required"
    if not re.fullmatch(r"[0-9a-f]{40}", head_sha or ""):
        return None, "head SHA missing or invalid; full build required"
    try:
        subprocess.run(
            ["git", "-C", str(root), "merge-base", base_sha, head_sha],
            check=True, capture_output=True, text=True,
        )
        result = subprocess.run(
            ["git", "-C", str(root), "diff", "--name-status", "--find-renames", "-z", f"{base_sha}...{head_sha}"],
            check=True, capture_output=True, text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None, "base/head history unavailable; full build required"
    tokens = result.stdout.split("\0")
    paths = []
    index = 0
    while index < len(tokens) and tokens[index]:
        status = tokens[index]
        index += 1
        count = 2 if status.startswith(("R", "C")) else 1
        if index + count > len(tokens):
            return None, "git diff returned malformed path data; full build required"
        paths.extend(path for path in tokens[index:index + count] if path)
        index += count
    return sorted(set(paths)), None


def cache_key_command(_args):
    config, _schemas, _toolchain = preview_incremental.config_fingerprint(
        ROOT, VERSION, sys.version.split()[0]
    )
    print(config)
    return 0


def build_command(args):
    actual = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    if args.source_sha != actual:
        raise PreviewError(f"source SHA mismatch: requested {args.source_sha}, checked-out HEAD is {actual}")
    base_sha = args.base_sha or os.environ.get("PREVIEW_BASE_SHA", "")
    changed_paths, force_full_reason = detect_changed_paths(ROOT, base_sha, args.source_sha)
    records, errors = phdnews_content.load_dataset()
    if errors:
        raise PreviewError("canonical records cannot be indexed safely:\n" + "\n".join(errors[:30]))
    validation = validate_loaded_records(records)
    schema = json.loads((ROOT / "schemas/phdnews/block-v1.schema.json").read_text(encoding="utf-8"))
    out = Path(args.output_dir)
    if not out.is_absolute():
        out = ROOT / out
    result = build_site(
        records, ROOT, out, args.source_sha, schema, validation,
        changed_paths=changed_paths, force_full_reason=force_full_reason,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="build the static database preview")
    build.add_argument("--source-sha", required=True, help="exact checked-out 40-character commit SHA")
    build.add_argument("--base-sha", default=os.environ.get("PREVIEW_BASE_SHA", ""))
    build.add_argument("--output-dir", default="dist/database-preview")
    build.set_defaults(func=build_command)
    cache_key = sub.add_parser("cache-key", help="print the deterministic preview cache compatibility key")
    cache_key.set_defaults(func=cache_key_command)
    args = parser.parse_args()
    try:
        return args.func(args)
    except (PreviewError, OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        print(f"preview error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
