#!/usr/bin/env python3
"""Fail-closed audit for the public, non-indexable PhDNews database preview."""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

REQUIRED_ROBOTS = {
    "noindex", "nofollow", "noarchive", "nosnippet", "noimageindex",
}
FORBIDDEN_NAMES = {
    "manifest.json", "database.json", "phdnews-database.json",
    "sitemap.xml", "news-sitemap.xml", "rss.xml", "feed.xml", "atom.xml",
    "search-index.json", "database.sqlite", "database.db",
}
ACTIVE_ELEMENTS = {"script", "iframe", "object", "embed", "base", "form"}
BOT_SPECIFIC_ROBOTS = {"googlebot", "googlebot-news", "bingbot", "yandex", "baiduspider"}


class AuditError(ValueError):
    pass


class PreviewHTMLParser(HTMLParser):
    def __init__(self, path: str):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.errors: list[str] = []
        self.html_count = 0
        self.html_open = False
        self.head_count = 0
        self.body_count = 0
        self.in_head = False
        self.head_closed = False
        self.body_started = False
        self.body_closed = False
        self.html_closed = False
        self.robots: list[str] = []

    def fail(self, message: str) -> None:
        self.errors.append(f"{self.path}: {message}")

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        attributes = {str(key).lower(): value for key, value in attrs}
        for key, value in attributes.items():
            if key.startswith("on"):
                self.fail(f"active event-handler attribute {key!r} is forbidden")
            if key in {"href", "src", "action", "formaction", "xlink:href"} and isinstance(value, str):
                if value.strip().lower().startswith(("javascript:", "vbscript:")):
                    self.fail(f"executable URL in {key!r} is forbidden")

        if tag in ACTIVE_ELEMENTS:
            self.fail(f"active element <{tag}> is forbidden in a read-only preview")

        if tag != "html" and (not self.html_open or self.html_closed):
            self.fail(f"<{tag}> appears outside the <html> element")
        if tag == "html":
            self.html_count += 1
            if self.html_count > 1 or self.html_closed:
                self.fail("multiple or misplaced <html> elements")
            self.html_open = True
        elif tag == "head":
            self.head_count += 1
            if self.head_count > 1 or self.body_started:
                self.fail("duplicate or misplaced <head> element")
            self.in_head = True
        elif tag == "body":
            self.body_count += 1
            self.body_started = True
            if self.body_count > 1 or not self.head_closed:
                self.fail("<body> must appear once, after a closed <head>")

        if tag == "meta":
            if not self.in_head:
                self.fail("metadata appears outside <head>")
            name = (attributes.get("name") or "").strip().lower()
            content = (attributes.get("content") or "").strip()
            property_name = (attributes.get("property") or "").strip().lower()
            if property_name == "og:url" or name == "twitter:url":
                self.fail("social canonical URL metadata is forbidden in preview HTML")
            if name == "robots":
                self.robots.append(content)
            elif name in BOT_SPECIFIC_ROBOTS:
                self.fail(f"bot-specific robots directive {name!r} is not permitted")
            if (attributes.get("http-equiv") or "").strip().lower() == "refresh":
                self.fail("meta refresh is forbidden")

        if tag == "link":
            rel = {item.lower() for item in (attributes.get("rel") or "").split()}
            if "canonical" in rel:
                self.fail("canonical links are forbidden in preview HTML")
            if "sitemap" in rel:
                self.fail("sitemap discovery links are forbidden in preview HTML")
            media_type = (attributes.get("type") or "").strip().lower()
            if "alternate" in rel and media_type in {"application/rss+xml", "application/atom+xml"}:
                self.fail("RSS/Atom discovery links are forbidden in preview HTML")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "head":
            if not self.in_head:
                self.fail("unexpected </head>")
            self.in_head = False
            self.head_closed = True
        elif tag == "body":
            if not self.body_started:
                self.fail("unexpected </body>")
            self.body_closed = True
        elif tag == "html":
            if not self.html_open:
                self.fail("unexpected </html>")
            if self.in_head or (self.body_started and not self.body_closed):
                self.fail("</html> appears before head/body closure")
            self.html_open = False
            self.html_closed = True

    def finish(self) -> list[str]:
        if self.html_count != 1:
            self.fail("document must contain exactly one <html> element")
        if self.head_count != 1 or not self.head_closed or self.in_head:
            self.fail("document must contain one well-formed <head> section")
        if self.body_count != 1 or not self.body_closed:
            self.fail("document must contain one well-formed <body> section")
        if not self.html_closed:
            self.fail("document is missing </html>")
        if len(self.robots) != 1:
            self.fail(f"expected exactly one robots meta directive; found {len(self.robots)}")
        else:
            directives = [part.strip().lower() for part in self.robots[0].split(",") if part.strip()]
            if len(directives) != len(set(directives)) or set(directives) != REQUIRED_ROBOTS:
                self.fail(
                    "robots meta directive must contain exactly: "
                    + ", ".join(sorted(REQUIRED_ROBOTS))
                )
        return self.errors


def audit_html(path: Path, relative: str) -> list[str]:
    errors = []
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return [f"{relative}: HTML cannot be read as UTF-8: {exc}"]
    if not re.match(r"^\s*<!doctype\s+html\s*>", content, re.IGNORECASE):
        errors.append(f"{relative}: missing HTML5 doctype")
    parser = PreviewHTMLParser(relative)
    try:
        parser.feed(content)
        parser.close()
    except Exception as exc:  # HTMLParser may reject malformed tokenization.
        errors.append(f"{relative}: malformed HTML: {exc}")
    errors.extend(parser.finish())
    return errors


def audit_svg(path: Path, relative: str) -> list[str]:
    errors = []
    try:
        payload = path.read_bytes()
        if len(payload) > 2 * 1024 * 1024:
            return [f"{relative}: SVG exceeds the 2 MiB safety limit"]
        lowered = payload.lower()
        if b"<!doctype" in lowered or b"<!entity" in lowered or b"<?xml-stylesheet" in lowered:
            return [f"{relative}: SVG DTD, entity, and external stylesheet declarations are forbidden"]
        root = ET.fromstring(payload)
    except (OSError, ET.ParseError) as exc:
        return [f"{relative}: invalid SVG document: {exc}"]

    if root.tag.rsplit("}", 1)[-1].lower() != "svg":
        errors.append(f"{relative}: SVG root element is not <svg>")
    forbidden = {"script", "foreignobject", "iframe", "object", "embed", "audio", "video"}
    for element in root.iter():
        tag = element.tag.rsplit("}", 1)[-1].lower() if isinstance(element.tag, str) else ""
        if tag in forbidden:
            errors.append(f"{relative}: active SVG element <{tag}> is forbidden")
        for attribute, raw_value in element.attrib.items():
            name = attribute.rsplit("}", 1)[-1].lower()
            value = raw_value.strip()
            lowered_value = value.lower()
            if name.startswith("on"):
                errors.append(f"{relative}: SVG event handler attribute {attribute!r} is forbidden")
            if name in {"href", "src"} and value and not value.startswith("#"):
                errors.append(f"{relative}: external or data SVG reference {attribute!r} is forbidden")
            if "javascript:" in lowered_value or "data:" in lowered_value:
                errors.append(f"{relative}: executable or data URI in SVG is forbidden")
            if re.search(r"url\(\s*['\"]?(?!#)", value, re.IGNORECASE):
                errors.append(f"{relative}: external SVG paint/filter URL is forbidden")
        text = (element.text or "").lower()
        if "@import" in text or "@font-face" in text or "javascript:" in text:
            errors.append(f"{relative}: external or executable SVG style content is forbidden")
        if re.search(r"url\(\s*['\"]?(?!#)", text, re.IGNORECASE):
            errors.append(f"{relative}: external SVG style URL is forbidden")
    return errors


def audit_robots(path: Path) -> list[str]:
    errors = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        return [f"robots.txt: cannot be read as UTF-8: {exc}"]

    groups: list[dict[str, list[str]]] = []
    current = None
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            errors.append(f"robots.txt: malformed directive {raw!r}")
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if current is None or current["has_rules"]:
                current = {"agents": [], "allow": [], "disallow": [], "has_rules": False}
                groups.append(current)
            current["agents"].append(value.lower())
            continue
        if current is None:
            errors.append(f"robots.txt: directive {key!r} appears before User-agent")
            continue
        current["has_rules"] = True
        if key == "allow":
            current["allow"].append(value)
        elif key == "disallow":
            current["disallow"].append(value)
        elif key == "sitemap":
            errors.append("robots.txt: sitemap discovery is forbidden")
        else:
            errors.append(f"robots.txt: unsupported directive {key!r}")

    wildcard = [group for group in groups if "*" in group["agents"]]
    if not wildcard:
        errors.append("robots.txt: a User-agent: * group is required")
    elif not any("/" in group["allow"] for group in wildcard):
        errors.append("robots.txt: User-agent: * must explicitly Allow: /")
    for group in groups:
        blocked = [rule for rule in group["disallow"] if rule]
        if blocked:
            errors.append(
                "robots.txt: non-empty Disallow rules can prevent crawlers from reading noindex HTML"
            )
            break
    return errors


def audit_site(site_dir: Path) -> dict:
    root = Path(site_dir)
    if root.is_symlink() or not root.is_dir():
        raise AuditError(f"preview output directory is missing or unsafe: {root}")

    errors = []
    files = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            errors.append(f"symlink is forbidden in the public artifact: {path.relative_to(root).as_posix()}")
            continue
        if path.is_file():
            relative = path.relative_to(root).as_posix()
            files.append((relative, path))
            name = path.name.lower()
            if name in FORBIDDEN_NAMES or name.endswith((".sqlite", ".sqlite3", ".db")):
                errors.append(f"forbidden machine/search artifact: {relative}")
            if path.suffix.lower() in {".json", ".jsonl", ".ndjson", ".xml", ".webmanifest"}:
                errors.append(f"machine-readable data or discovery files must not be published: {relative}")
            if path.suffix.lower() == ".svg":
                errors.extend(audit_svg(path, relative))

    html_files = [(relative, path) for relative, path in files if path.suffix.lower() == ".html"]
    if not html_files:
        errors.append("preview artifact contains no HTML pages")
    for relative, path in html_files:
        errors.extend(audit_html(path, relative))

    robots = root / "robots.txt"
    if not robots.is_file() or robots.is_symlink():
        errors.append("robots.txt is required in the preview artifact")
    else:
        errors.extend(audit_robots(robots))

    if not (root / ".nojekyll").is_file():
        errors.append(".nojekyll is required in the GitHub Pages artifact")

    if errors:
        raise AuditError("\n".join(sorted(set(errors))))

    return {
        "html_pages": len(html_files),
        "robots_txt": "allow-all",
        "canonical_links": 0,
        "forbidden_artifacts": 0,
        "active_markup": 0,
        "noindex": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site_dir", type=Path, help="complete generated Pages artifact directory")
    args = parser.parse_args()
    try:
        print(json.dumps(audit_site(args.site_dir), ensure_ascii=False, sort_keys=True))
    except AuditError as exc:
        print(f"preview noindex audit failed:\n{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
