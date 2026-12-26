#!/usr/bin/env python3
"""Convert legacy taxonomy HTML descriptions into renderer-neutral Markdown staging files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

try:
    from scripts.content_security import validate_url_destination
except ModuleNotFoundError:
    from content_security import validate_url_destination

SOURCE_REPOSITORY = "p1458/phdnews"
SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"
SOURCE_BUILD_COMMIT = "31e75b2f20d89b7b19db34a005246ea83cd8fae3"
CONVERTER_VERSION = "taxonomy-html-to-markdown/0.1.2"
MAPPING_RULE_VERSION = "taxonomy-canonicalization/1"


def normalize_route(value: str) -> tuple[str, str]:
    parsed = urlsplit(value)
    path = unicodedata.normalize("NFC", unquote(parsed.path))
    if not path.startswith("/"):
        path = "/" + path
    if path != "/" and not path.endswith("/"):
        path += "/"
    return path, parsed.fragment


def normalize_media_url(value: str):
    parsed = urlsplit(value)
    return (
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        unicodedata.normalize("NFC", unquote(parsed.path)),
    )


def build_media_map(
    media_rows: list[dict],
    media_records: list[dict] | None = None,
    ambiguities: list[dict] | None = None,
) -> dict:
    # The rendition index is the authoritative URL-to-asset crosswalk.
    media_urls = {}

    def add_index_url(value, media_id):
        if not isinstance(value, str) or not value:
            return
        key = normalize_media_url(value)
        if key in media_urls and media_urls[key] != media_id:
            raise ValueError(f"rendition index URL maps to multiple asset IDs: {value}")
        media_urls[key] = media_id

    for row in media_rows:
        match = re.search(r"(?:^|/)docs/i/([0-9a-f-]{36})/", row.get("source_repo_path", ""))
        if not match:
            continue
        media_id = match.group(1)
        add_index_url(row.get("url", ""), media_id)
        add_index_url(row.get("decoded_url", ""), media_id)

    # Record-level source URLs are a fallback only. If multiple records claim
    # the same URL, leave it unresolved rather than selecting an arbitrary asset.
    record_claims = {}
    for record in media_records or []:
        identity = str(record.get("id", ""))
        if not identity.startswith("media_asset:"):
            continue
        media_id = identity.split(":", 1)[1]
        for value in (record.get("source_url"), record.get("url"), record.get("uri")):
            if isinstance(value, str) and value:
                record_claims.setdefault(normalize_media_url(value), set()).add(media_id)

    for key, media_ids in record_claims.items():
        if key in media_urls:
            continue
        if len(media_ids) == 1:
            media_urls[key] = next(iter(media_ids))
        elif ambiguities is not None:
            ambiguities.append({
                "kind": "ambiguous_media_record_source_url",
                "value": "|".join(key),
                "candidate_asset_ids": sorted(media_ids),
            })
    return media_urls


def load_media_records(directory: Path) -> list[dict]:
    records = []
    if not directory.exists():
        return records
    for path in sorted(directory.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        match = re.match(r"^---\n([\s\S]*?)\n---(?:\n|$)", text)
        if not match:
            raise ValueError(f"invalid media record frontmatter: {path}")
        record = json.loads(match.group(1))
        if record.get("type") != "media_asset":
            raise ValueError(f"unexpected record type in media directory: {path}")
        records.append(record)
    return records


def canonical_taxonomy_id(row: dict) -> str:
    if row["term_type"] == "hashtag":
        kind = "tag"
    elif row["term_type"] == "category":
        kind = "category"
    else:
        raise ValueError(f"unsupported taxonomy source type: {row.get('term_type')!r}")
    identity = unicodedata.normalize("NFC", unquote(row["term_uri"]))
    digest = hashlib.sha256(
        (SOURCE_REPOSITORY + "\0build_uri\0" + identity).encode("utf-8")
    ).hexdigest()[:26]
    return f"{kind}:{digest}"


def build_route_map(taxonomy_rows: list[dict], article_rows: list[dict]) -> dict:
    routes = {}
    for row in taxonomy_rows:
        identity = canonical_taxonomy_id(row)
        kind, suffix = identity.split(":", 1)
        route, _fragment = normalize_route(row["term_uri"])
        target = (kind, suffix)
        if route in routes and routes[route] != target:
            raise ValueError(f"duplicate taxonomy route: {route}")
        routes[route] = target

    for row in article_rows:
        key = str(row.get("permalink_key", "")).strip()
        if not re.fullmatch(r"[A-Za-z0-9._-]+", key):
            raise ValueError(f"unsafe article permalink key: {key!r}")
        route, _fragment = normalize_route(row["uri"])
        target = ("article", key)
        if route in routes and routes[route] != target:
            raise ValueError(f"duplicate article route: {route}")
        routes[route] = target
    return routes


class LinkResolver:
    def __init__(self, routes: dict, base_url: str, media_urls: dict | None = None):
        self.routes = routes
        self.article_keys = {suffix for kind, suffix in routes.values() if kind == "article"}
        self.media_urls = media_urls or {}
        self.base_url = base_url.rstrip("/") + "/"
        self.exceptions = []
        self.counts = Counter()

    def resolve_href(self, href: str, owner: str):
        if not href:
            return None
        if href.startswith("//"):
            self.exceptions.append({"kind": "unsafe_link_scheme", "owner": owner, "value": href})
            self.counts["unsafe_links_dropped"] += 1
            return None
        parsed = urlsplit(href)
        if parsed.scheme and validate_url_destination(href) is not None:
            self.exceptions.append({"kind": "unsafe_link_scheme", "owner": owner, "value": href})
            self.counts["unsafe_links_dropped"] += 1
            return None
        if parsed.scheme in {"http", "https", "mailto", "tel"}:
            self.counts["external_preserved"] += 1
            return href
        if parsed.scheme:
            self.exceptions.append({
                "kind": "unsafe_link_scheme", "owner": owner, "value": href
            })
            self.counts["unsafe_links_dropped"] += 1
            return None
        if href.startswith("//"):
            self.counts["protocol_relative_preserved"] += 1
            return "https:" + href
        if href.startswith("#"):
            self.counts["fragment_preserved"] += 1
            return href
        if parsed.query:
            self.exceptions.append({
                "kind": "query_bearing_internal_link", "owner": owner, "value": href
            })
            self.counts["query_links_externalized"] += 1
            return urljoin(self.base_url, href)

        route, fragment = normalize_route(href)
        target = self.routes.get(route)
        if target:
            kind, suffix = target
            self.counts["typed_internal_resolved"] += 1
            return f"phdnews://{kind}/{suffix}" + (f"#{fragment}" if fragment else "")

        if route.startswith("/shared/"):
            parts = route.split("/")
            if len(parts) > 2 and parts[2] in self.article_keys:
                self.counts["typed_internal_resolved_by_permalink_key"] += 1
                return f"phdnews://article/{parts[2]}" + (f"#{fragment}" if fragment else "")

        if route.startswith("/hashtags/") or route.startswith("/channels/"):
            kind = "taxonomy"
        elif route.startswith("/shared/"):
            kind = "article"
        elif route.startswith("/"):
            kind = "root_relative"
        else:
            kind = "relative"

        exception_kind = {
            "taxonomy": "unresolved_taxonomy_route",
            "article": "unresolved_internal_article_route",
            "root_relative": "unmapped_root_relative_link",
            "relative": "unresolved_relative_link",
        }[kind]
        self.exceptions.append({
            "kind": exception_kind, "owner": owner, "value": href
        })
        self.counts[kind + "_externalized"] += 1
        return urljoin(self.base_url, href)

    def resolve_image(self, src: str, alt: str, owner: str):
        if not src:
            return None
        if src.startswith("//"):
            self.exceptions.append({"kind": "unsafe_image_scheme", "owner": owner, "value": src})
            self.counts["unsafe_images_dropped"] += 1
            return None
        parsed = urlsplit(src)
        candidate = src if parsed.scheme else urljoin(self.base_url, src)
        if parsed.scheme and validate_url_destination(candidate) is not None:
            self.exceptions.append({"kind": "unsafe_image_scheme", "owner": owner, "value": src})
            self.counts["unsafe_images_dropped"] += 1
            return None
        media_id = self.media_urls.get(normalize_media_url(candidate))
        if media_id:
            self.counts["typed_media_resolved"] += 1
            return f"phdnews://media/{media_id}"
        if parsed.scheme in {"http", "https"}:
            self.exceptions.append({
                "kind": "external_media_pending_mapping",
                "owner": owner, "value": src, "alt": alt
            })
            self.counts["external_images_preserved_pending_mapping"] += 1
            return src
        if parsed.scheme:
            self.exceptions.append({
                "kind": "unsafe_image_scheme", "owner": owner, "value": src
            })
            self.counts["unsafe_images_dropped"] += 1
            return None
        self.exceptions.append({
            "kind": "unresolved_media_reference",
            "owner": owner, "value": src, "alt": alt
        })
        self.counts["unresolved_media_references"] += 1
        return candidate

    def resolve_video(self, src: str, owner: str):
        if not src:
            self.exceptions.append({"kind": "video_without_source", "owner": owner})
            self.counts["videos_without_source"] += 1
            return None
        if src.startswith("//"):
            self.exceptions.append({"kind": "unsafe_video_scheme", "owner": owner, "value": src})
            self.counts["unsafe_videos_dropped"] += 1
            return None
        parsed = urlsplit(src)
        candidate = src if parsed.scheme else urljoin(self.base_url, src)
        if parsed.scheme and validate_url_destination(candidate) is not None:
            self.exceptions.append({"kind": "unsafe_video_scheme", "owner": owner, "value": src})
            self.counts["unsafe_videos_dropped"] += 1
            return None
        media_id = self.media_urls.get(normalize_media_url(candidate))
        if media_id:
            self.counts["typed_media_resolved"] += 1
            return f"phdnews://media/{media_id}"
        if parsed.scheme in {"http", "https"}:
            self.exceptions.append({
                "kind": "external_video_pending_mapping", "owner": owner, "value": src
            })
            self.counts["external_videos_preserved_pending_mapping"] += 1
            return src
        if parsed.scheme:
            self.exceptions.append({
                "kind": "unsafe_video_scheme", "owner": owner, "value": src
            })
            self.counts["unsafe_videos_dropped"] += 1
            return None
        self.exceptions.append({
            "kind": "unresolved_video_reference", "owner": owner, "value": src
        })
        self.counts["unresolved_video_references"] += 1
        return urljoin(self.base_url, src)


_STRONG_OPEN_MARKER = re.compile(r"\x00phdnews-strong-open:(\d+)\x00")
_STRONG_CLOSE_MARKER = re.compile(r"\x00phdnews-strong-close:(\d+)\x00")
_STRONG_RENDER_OPEN = "\x00phdnews-strong-render-open\x00"
_STRONG_RENDER_CLOSE = "\x00phdnews-strong-render-close\x00"
_LINK_OPEN_MARKER = re.compile(r"\x00phdnews-link-open:(\d+)\x00")
_LINK_CLOSE_MARKER = re.compile(r"\x00phdnews-link-close:(\d+)\x00")


def _render_strong_markers(markdown: str) -> str:
    """Render HTML strong markers while moving boundary whitespace outside delimiters."""
    while True:
        openings = list(_STRONG_OPEN_MARKER.finditer(markdown))
        if not openings:
            break
        opening = openings[-1]
        marker_id = opening.group(1)
        close_token = f"\x00phdnews-strong-close:{marker_id}\x00"
        close_start = markdown.find(close_token, opening.end())
        if close_start < 0:
            markdown = markdown[:opening.start()] + "**" + markdown[opening.end():]
            continue
        close_end = close_start + len(close_token)
        inner = markdown[opening.end():close_start]
        if not inner.strip(" \t"):
            replacement = inner
        else:
            leading_match = re.match(r"[ \t]*", inner)
            trailing_match = re.search(r"[ \t]*$", inner)
            leading = leading_match.group(0) if leading_match else ""
            trailing = trailing_match.group(0) if trailing_match else ""
            core_end = len(inner) - len(trailing) if trailing else len(inner)
            core = inner[len(leading):core_end]
            core = core.replace(_STRONG_RENDER_OPEN, "").replace(_STRONG_RENDER_CLOSE, "")
            replacement = leading + _STRONG_RENDER_OPEN + core + _STRONG_RENDER_CLOSE + trailing
        markdown = markdown[:opening.start()] + replacement + markdown[close_end:]
    markdown = _STRONG_CLOSE_MARKER.sub("**", markdown)
    return markdown.replace(_STRONG_RENDER_OPEN, "**").replace(_STRONG_RENDER_CLOSE, "**")


def _render_link_markers(markdown: str) -> str:
    """Trim only boundary whitespace inside HTML anchor labels."""
    while True:
        openings = list(_LINK_OPEN_MARKER.finditer(markdown))
        if not openings:
            break
        opening = openings[-1]
        close_token = f"\x00phdnews-link-close:{opening.group(1)}\x00"
        close_start = markdown.find(close_token, opening.end())
        if close_start < 0:
            markdown = markdown[:opening.start()] + markdown[opening.end():]
            continue
        close_end = close_start + len(close_token)
        label = markdown[opening.end():close_start]
        markdown = markdown[:opening.start()] + label.strip(" \t") + markdown[close_end:]
    return _LINK_CLOSE_MARKER.sub("", markdown)


class HtmlToMarkdown(HTMLParser):
    KNOWN_TAGS = {
        "h2", "h3", "h4", "p", "ul", "ol", "li", "strong", "b", "em", "i",
        "cite", "a", "blockquote", "address", "br", "hr", "figure", "figcaption",
        "img", "video", "source", "sup", "span", "table", "thead", "tbody",
        "tr", "td", "th", "caption", "script", "style",
    }

    def __init__(self, resolver: LinkResolver, owner: str):
        super().__init__(convert_charrefs=True)
        self.resolver = resolver
        self.owner = owner
        self.parts = []
        self.links = []
        self.link_stack = []
        self.strong_stack = []
        self._strong_marker_sequence = 0
        self._link_marker_sequence = 0
        self.list_stack = []
        self.blockquote_depth = 0
        self.suppress_depth = 0
        self.table_rows = None
        self.table_row = None
        self.table_cell = None
        self.table_links = []
        self.table_caption = []
        self.in_table_caption = False
        self.table_has_thead = False
        self.table_has_th = False
        self.exceptions = []

    def blank(self):
        if self.parts and not self.parts[-1].endswith("\n\n"):
            self.parts.append("\n" if self.parts[-1].endswith("\n") else "\n\n")

    def _open_strong(self, target):
        self._strong_marker_sequence += 1
        marker_id = self._strong_marker_sequence
        self.strong_stack.append((marker_id, target))
        target.append(f"\x00phdnews-strong-open:{marker_id}\x00")

    def _close_strong(self, fallback):
        if self.strong_stack:
            marker_id, target = self.strong_stack.pop()
            target.append(f"\x00phdnews-strong-close:{marker_id}\x00")
        else:
            fallback.append("**")

    def _open_link(self, target):
        self._link_marker_sequence += 1
        marker_id = self._link_marker_sequence
        self.link_stack.append((marker_id, target))
        target.append(f"\x00phdnews-link-open:{marker_id}\x00")

    def _close_link(self, fallback):
        if self.link_stack:
            marker_id, target = self.link_stack.pop()
            target.append(f"\x00phdnews-link-close:{marker_id}\x00")
        else:
            fallback.append("")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style"}:
            self.suppress_depth += 1
            return
        if self.suppress_depth:
            return

        if self.table_rows is not None:
            if tag == "thead":
                self.table_has_thead = True
            elif tag == "tr":
                self.table_row = []
            elif tag in {"td", "th"}:
                self.table_cell = []
                if tag == "th":
                    self.table_has_th = True
            elif tag == "caption":
                self.in_table_caption = True
                self.table_caption = []
            elif tag == "br" and self.table_cell is not None:
                self.table_cell.append(" ")
            elif tag in {"strong", "b"} and self.table_cell is not None:
                self._open_strong(self.table_cell)
            elif tag in {"em", "i", "cite"} and self.table_cell is not None:
                self.table_cell.append("*")
            elif tag == "a" and self.table_cell is not None:
                target = self.resolver.resolve_href(attrs.get("href", ""), self.owner)
                self.table_links.append(target)
                if target:
                    self.table_cell.append("[")
                    self._open_link(self.table_cell)
            elif tag == "img" and self.table_cell is not None:
                alt = attrs.get("alt", "").replace("]", r"\]")
                src = self.resolver.resolve_image(attrs.get("src", ""), alt, self.owner)
                if src:
                    self.table_cell.append(f"![{alt}]({src})")
            elif tag not in self.KNOWN_TAGS:
                self.exceptions.append({
                    "kind": "unsupported_html_tag", "owner": self.owner, "tag": tag
                })
            return

        if tag == "table":
            self.blank()
            self.table_rows = []
            self.table_caption = []
            self.table_has_thead = False
            self.table_has_th = False
        elif tag in {"h2", "h3", "h4"}:
            self.blank()
            self.parts.append({"h2": "## ", "h3": "### ", "h4": "#### "}[tag])
        elif tag == "p":
            if self.blockquote_depth:
                if not self.parts or not self.parts[-1].endswith("> "):
                    self.parts.append("\n> ")
            else:
                self.blank()
        elif tag in {"strong", "b"}:
            self._open_strong(self.parts)
        elif tag in {"em", "i", "cite"}:
            self.parts.append("*")
        elif tag == "a":
            target = self.resolver.resolve_href(attrs.get("href", ""), self.owner)
            self.links.append(target)
            if target:
                self.parts.append("[")
                self._open_link(self.parts)
        elif tag in {"ul", "ol"}:
            self.blank()
            start = attrs.get("start", "1")
            start = int(start) if str(start).isdigit() else 1
            self.list_stack.append({"kind": tag, "number": start - 1})
        elif tag == "li":
            if self.parts and not self.parts[-1].endswith("\n"):
                self.parts.append("\n")
            depth = max(0, len(self.list_stack) - 1)
            if self.list_stack and self.list_stack[-1]["kind"] == "ol":
                self.list_stack[-1]["number"] += 1
                marker = f"{self.list_stack[-1]['number']}. "
            else:
                marker = "- "
            self.parts.append("  " * depth + marker)
        elif tag in {"blockquote", "address"}:
            self.blank()
            self.blockquote_depth += 1
            self.parts.append("> ")
        elif tag == "br":
            self.parts.append("\n> " if self.blockquote_depth else "  \n")
        elif tag == "hr":
            self.blank()
            self.parts.append("---\n\n")
        elif tag == "sup":
            self.exceptions.append({
                "kind": "superscript_semantics_flattened", "owner": self.owner
            })
        elif tag == "video":
            target = self.resolver.resolve_video(attrs.get("src", ""), self.owner)
            if target:
                self.parts.append(f"[Video]({target})")
        elif tag == "figure":
            self.blank()
        elif tag == "figcaption":
            self.blank()
            self.parts.append("*")
        elif tag == "img":
            alt = attrs.get("alt", "").replace("]", r"\]")
            src = self.resolver.resolve_image(attrs.get("src", ""), alt, self.owner)
            if src:
                self.parts.append(f"![{alt}]({src})")
        elif tag == "span":
            pass
        elif tag not in self.KNOWN_TAGS:
            self.exceptions.append({
                "kind": "unsupported_html_tag", "owner": self.owner, "tag": tag
            })

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.suppress_depth:
            self.suppress_depth -= 1
            return
        if self.suppress_depth:
            return

        if self.table_rows is not None:
            if tag in {"td", "th"} and self.table_cell is not None:
                self.table_row.append(_render_link_markers(_render_strong_markers("".join(self.table_cell))).strip())
                self.table_cell = None
            elif tag == "tr" and self.table_row is not None:
                self.table_rows.append(self.table_row)
                self.table_row = None
            elif tag == "caption":
                self.in_table_caption = False
            elif tag == "table":
                self.render_table()
            elif tag in {"strong", "b"} and self.table_cell is not None:
                self._close_strong(self.table_cell)
            elif tag in {"em", "i", "cite"} and self.table_cell is not None:
                self.table_cell.append("*")
            elif tag == "a" and self.table_cell is not None:
                target = self.table_links.pop() if self.table_links else None
                if target:
                    self._close_link(self.table_cell)
                    self.table_cell.append(f"]({target})")
            return

        if tag in {"ul", "ol"}:
            if self.list_stack:
                self.list_stack.pop()
            self.blank()
        elif tag in {"h2", "h3", "h4", "p", "figure"}:
            self.blank()
        elif tag == "li":
            if self.parts and not self.parts[-1].endswith("\n"):
                self.parts.append("\n")
        elif tag in {"strong", "b"}:
            self._close_strong(self.parts)
        elif tag in {"em", "i", "cite"}:
            self.parts.append("*")
        elif tag == "a":
            target = self.links.pop() if self.links else None
            if target:
                self._close_link(self.parts)
                self.parts.append(f"]({target})")
        elif tag in {"blockquote", "address"}:
            self.blockquote_depth = max(0, self.blockquote_depth - 1)
            self.blank()
        elif tag == "figcaption":
            self.parts.append("*")
            self.blank()

    def handle_data(self, data):
        if self.suppress_depth:
            return
        if self.table_rows is not None:
            if self.table_cell is not None:
                self.table_cell.append(re.sub(r"\s+", " ", data))
            elif self.in_table_caption:
                self.table_caption.append(re.sub(r"\s+", " ", data))
            return
        value = re.sub(r"\s+", " ", data)
        if value:
            self.parts.append(value)

    def render_table(self):
        rows = self.table_rows or []
        caption = " ".join(self.table_caption or []).strip()
        if rows and not self.table_has_th and not self.table_has_thead:
            self.exceptions.append({
                "kind": "table_header_inferred", "owner": self.owner
            })
        self.table_rows = None
        self.table_row = None
        self.table_cell = None
        self.table_links = []
        self.in_table_caption = False
        self.table_caption = None
        if caption:
            self.parts.append(f"\n\n*{caption}*\n\n")
        if not rows:
            return
        width = max(len(row) for row in rows)
        normalized = [row + [""] * (width - len(row)) for row in rows]

        def cell(value):
            return re.sub(r"\s+", " ", value).replace("|", r"\|").strip()

        self.parts.append("| " + " | ".join(cell(v) for v in normalized[0]) + " |\n")
        self.parts.append("| " + " | ".join("---" for _ in range(width)) + " |\n")
        for row in normalized[1:]:
            self.parts.append("| " + " | ".join(cell(v) for v in row) + " |\n")
        self.parts.append("\n")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def finish(self):
        if self.table_rows is not None:
            self.render_table()
        raw = _render_link_markers(_render_strong_markers("".join(self.parts))).replace("\xa0", " ")
        raw = re.sub(r"[ \t]+\n", "\n", raw)
        lines = [line.rstrip() for line in raw.splitlines()]
        output = []
        previous_blank = False
        for line in lines:
            if not line.strip():
                if not previous_blank:
                    output.append("")
                previous_blank = True
            else:
                output.append(line)
                previous_blank = False
        return "\n".join(output).strip() + "\n" if any(x.strip() for x in output) else ""


def convert_html_description(html: str, resolver: LinkResolver, owner: str):
    parser = HtmlToMarkdown(resolver, owner)
    parser.feed(html or "")
    parser.close()
    return parser.finish(), parser.exceptions


def load_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def convert_all(taxonomy_rows, article_rows, media_rows, media_records, base_url):
    routes = build_route_map(taxonomy_rows, article_rows)
    media_mapping_exceptions = []
    media_urls = build_media_map(media_rows, media_records, media_mapping_exceptions)
    resolver = LinkResolver(routes, base_url, media_urls)
    outputs = {}
    record_report = []
    parser_exceptions = []

    for row in taxonomy_rows:
        html = row.get("description_des", "")
        if not html.strip():
            continue
        identity = canonical_taxonomy_id(row)
        kind, suffix = identity.split(":", 1)
        body, exceptions = convert_html_description(html, resolver, identity)
        parser_exceptions.extend(exceptions)
        if not body:
            parser_exceptions.append({
                "kind": "empty_conversion_output", "owner": identity,
                "source_uri": row.get("term_uri", "")
            })
            continue
        family = "tags" if kind == "tag" else "categories"
        output_path = f"{family}/{suffix}.md"
        outputs[output_path] = body
        record_report.append({
            "id": identity,
            "name": row.get("term_name_tn", ""),
            "source_uri": row.get("term_uri", ""),
            "output_path": output_path,
            "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        })

    exceptions = resolver.exceptions + parser_exceptions + media_mapping_exceptions
    exceptions.sort(key=lambda item: (
        item.get("kind", ""), item.get("owner", ""),
        item.get("value", ""), item.get("tag", "")
    ))
    exception_counts = dict(sorted(Counter(item["kind"] for item in exceptions).items()))
    report = {
        "schema_version": 1,
        "status": "staged_pending_article_import_and_exception_review",
        "converter_version": CONVERTER_VERSION,
        "mapping_rule_version": MAPPING_RULE_VERSION,
        "source": {
            "repository": SOURCE_REPOSITORY,
            "taxonomy_index_path": "migration/intermediate/build-taxonomy-entity-index.csv",
            "article_index_path": "migration/intermediate/build-article-entity-index.csv",
            "media_index_path": "migration/mappings/content-media-asset-index.csv",
            "media_records_dir": "content/media-assets",
            "source_commit": SOURCE_COMMIT,
            "source_build_commit": SOURCE_BUILD_COMMIT,
        },
        "inventory": {
            "taxonomy_entities": len(taxonomy_rows),
            "article_routes": len(article_rows),
            "media_rendition_urls": len(media_urls),
            "media_asset_ids": len(set(media_urls.values())),
            "media_records": len(media_records),
            "description_records": len(record_report),
            "tag_descriptions": sum(1 for item in record_report if item["id"].startswith("tag:")),
            "category_descriptions": sum(1 for item in record_report if item["id"].startswith("category:")),
        },
        "conversion": {
            "output_files": len(outputs),
            "link_counts": dict(sorted(resolver.counts.items())),
            "exception_counts": exception_counts,
            "exceptions": exceptions,
        },
        "records": sorted(record_report, key=lambda item: item["id"]),
    }
    return outputs, report


def resolve_path(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def main(argv=None):
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taxonomy-index", default="migration/intermediate/build-taxonomy-entity-index.csv")
    parser.add_argument("--article-index", default="migration/intermediate/build-article-entity-index.csv")
    parser.add_argument("--media-index", default="migration/mappings/content-media-asset-index.csv")
    parser.add_argument("--media-records-dir", default="content/media-assets")
    parser.add_argument("--output-dir", default="migration/intermediate/markdown-converted/taxonomies")
    parser.add_argument("--report", default="migration/reconciliation/taxonomy-html-conversion-report.json")
    parser.add_argument("--base-url", default="https://phdnews.ir/")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="write staging Markdown and report")
    mode.add_argument("--check", action="store_true", help="verify staging files match deterministic output")
    args = parser.parse_args(argv)

    taxonomy_path = resolve_path(root, args.taxonomy_index)
    article_path = resolve_path(root, args.article_index)
    media_path = resolve_path(root, args.media_index)
    media_records_dir = resolve_path(root, args.media_records_dir)
    output_dir = resolve_path(root, args.output_dir)
    report_path = resolve_path(root, args.report)
    taxonomy_rows = load_csv(taxonomy_path)
    article_rows = load_csv(article_path)
    media_rows = load_csv(media_path)
    media_records = load_media_records(media_records_dir)
    outputs, report = convert_all(taxonomy_rows, article_rows, media_rows, media_records, args.base_url)
    report["source"]["taxonomy_index_sha256"] = hashlib.sha256(taxonomy_path.read_bytes()).hexdigest()
    report["source"]["article_index_sha256"] = hashlib.sha256(article_path.read_bytes()).hexdigest()
    report["source"]["media_index_sha256"] = hashlib.sha256(media_path.read_bytes()).hexdigest()
    media_records_digest = hashlib.sha256()
    for media_record_path in sorted(media_records_dir.glob("*.md")):
        media_records_digest.update(media_record_path.name.encode("utf-8"))
        media_records_digest.update(media_record_path.read_bytes())
    report["source"]["media_records_sha256"] = media_records_digest.hexdigest()
    report_text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"

    if args.write:
        for relative, body in sorted(outputs.items()):
            destination = output_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(body)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with report_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(report_text)
    elif args.check:
        errors = []
        expected = set()
        for relative, body in sorted(outputs.items()):
            destination = output_dir / relative
            expected.add(destination)
            if not destination.exists() or destination.read_text(encoding="utf-8") != body:
                errors.append(f"staging output differs: {destination}")
        if output_dir.exists():
            actual = set(output_dir.rglob("*.md"))
            for stale in sorted(actual - expected):
                errors.append(f"stale staging output: {stale}")
        if not report_path.exists() or report_path.read_text(encoding="utf-8") != report_text:
            errors.append(f"conversion report differs: {report_path}")
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
    print(json.dumps({
        "output_files": len(outputs),
        "description_records": report["inventory"]["description_records"],
        "link_counts": report["conversion"]["link_counts"],
        "exception_counts": report["conversion"]["exception_counts"],
        "status": report["status"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
