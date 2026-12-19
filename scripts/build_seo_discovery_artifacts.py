#!/usr/bin/env python3
"""Build deterministic sitemap and news-sitemap XML from approved canonical routes.

RSS families without a complete source-backed channel/content contract remain
explicitly omitted in generated/seo/feed-disposition.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import phdnews_content as content
ROUTE_REPORT = Path("migration/reports/seo-route-disposition-report.json")
OUTPUT_DIR = Path("generated/seo")
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
NEWS_NS = "http://www.google.com/schemas/sitemap-news/0.9"
FEED_NAMES = {"rss.xml", "rss-news.xml", "rss-topics.xml", "rss-replies.xml"}


class DiscoveryArtifactError(ValueError):
    pass


def parse_datetime(value: str, field: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise DiscoveryArtifactError(f"missing source-backed {field}")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise DiscoveryArtifactError(f"invalid {field}: {value!r}") from exc
    if parsed.tzinfo is None:
        raise DiscoveryArtifactError(f"{field} must include a timezone")
    return parsed


def absolute_https_url(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise DiscoveryArtifactError(f"missing {field}")
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise DiscoveryArtifactError(f"{field} must be an absolute HTTPS URL")
    if parsed.fragment:
        raise DiscoveryArtifactError(f"{field} must not contain a fragment")
    return value


def validate_report(report: dict) -> list[dict]:
    if report.get("schema_version") != 1:
        raise DiscoveryArtifactError("unsupported SEO route report schema")
    routes = report.get("routes")
    summary = report.get("summary")
    if not isinstance(routes, list) or not isinstance(summary, dict):
        raise DiscoveryArtifactError("SEO route report is missing routes or summary")
    if summary.get("route_count") != len(routes) or summary.get("classified_count") != len(routes):
        raise DiscoveryArtifactError("SEO route report count mismatch")
    if any(not isinstance(route, dict) for route in routes):
        raise DiscoveryArtifactError("SEO route entries must be objects")
    route_names = [route.get("route") for route in routes]
    if len(route_names) != len(set(route_names)):
        raise DiscoveryArtifactError("SEO route report contains duplicate routes")
    sitemap_count = 0
    news_count = 0
    for route in routes:
        sitemap_eligible = route.get("sitemap_eligible")
        news_eligible = route.get("news_sitemap_eligible")
        if not isinstance(sitemap_eligible, bool) or not isinstance(news_eligible, bool):
            raise DiscoveryArtifactError("each route needs boolean sitemap eligibility fields")
        if news_eligible and not sitemap_eligible:
            raise DiscoveryArtifactError("news-sitemap routes must also be sitemap eligible")
        if sitemap_eligible and str(route.get("robots", "")).startswith("noindex"):
            raise DiscoveryArtifactError(f"noindex route cannot enter sitemap: {route.get('route')}")
        sitemap_count += int(sitemap_eligible)
        news_count += int(news_eligible)
    if summary.get("sitemap_eligible_count") != sitemap_count:
        raise DiscoveryArtifactError("sitemap eligibility summary does not match route entries")
    if summary.get("news_sitemap_eligible_count") != news_count:
        raise DiscoveryArtifactError("news-sitemap eligibility summary does not match route entries")
    feeds = report.get("feeds")
    if not isinstance(feeds, dict) or set(feeds) != FEED_NAMES:
        raise DiscoveryArtifactError("RSS feed disposition inventory is incomplete")
    for name, feed in feeds.items():
        if not isinstance(feed, dict) or feed.get("status") != "omitted" or not feed.get("reason"):
            raise DiscoveryArtifactError(f"{name} must remain explicitly omitted until its feed contract is complete")
    return routes


def load_canonical_records(root: Path) -> tuple[dict[str, dict], str]:
    records: dict[str, dict] = {}
    records_root = root / "database/records"
    for path in sorted(records_root.rglob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        record, _body = content.parse_document(path)
        identity = record.get("id")
        if not isinstance(identity, str) or not identity:
            raise DiscoveryArtifactError(f"canonical record lacks stable ID: {path}")
        if identity in records:
            raise DiscoveryArtifactError(f"duplicate canonical record ID: {identity}")
        records[identity] = record
    settings = [
        record for record in records.values()
        if record.get("type") == "site_setting"
        and record.get("key") == "siteName"
        and record.get("status") == "active"
    ]
    if len(settings) != 1 or not isinstance(settings[0].get("value"), str) or not settings[0]["value"].strip():
        raise DiscoveryArtifactError("one active source-backed siteName setting is required")
    return records, settings[0]["value"]


def approved_record(route: dict, records: dict[str, dict]) -> dict:
    target = route.get("canonical_target")
    if not isinstance(target, str) or target not in records:
        raise DiscoveryArtifactError(f"eligible route has unresolved canonical target: {target!r}")
    record = records[target]
    if record.get("status") != "published":
        raise DiscoveryArtifactError(f"eligible route target is not explicitly published: {target}")
    seo = record.get("seo") or {}
    canonical_url = absolute_https_url(route.get("canonical_url"), "route canonical URL")
    if seo.get("canonical_url") != canonical_url:
        raise DiscoveryArtifactError(f"route and canonical record URLs differ: {target}")
    return record


def xml_bytes(root: ET.Element) -> bytes:
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def render_sitemap(routes: list[dict], records: dict[str, dict]) -> bytes:
    ET.register_namespace("", SITEMAP_NS)
    root = ET.Element(f"{{{SITEMAP_NS}}}urlset")
    urls = set()
    for route in routes:
        if not route["sitemap_eligible"]:
            continue
        record = approved_record(route, records)
        loc = absolute_https_url(route.get("canonical_url"), "route canonical URL")
        if loc in urls:
            raise DiscoveryArtifactError(f"duplicate canonical URL in sitemap: {loc}")
        urls.add(loc)
        item = ET.SubElement(root, f"{{{SITEMAP_NS}}}url")
        ET.SubElement(item, f"{{{SITEMAP_NS}}}loc").text = loc
        modified = record.get("modified_at")
        if modified:
            ET.SubElement(item, f"{{{SITEMAP_NS}}}lastmod").text = parse_datetime(modified, "modified_at").date().isoformat()
    return xml_bytes(root)


def render_news_sitemap(routes: list[dict], records: dict[str, dict], site_name: str) -> bytes:
    ET.register_namespace("", SITEMAP_NS)
    ET.register_namespace("news", NEWS_NS)
    root = ET.Element(f"{{{SITEMAP_NS}}}urlset")
    for route in routes:
        if not route["news_sitemap_eligible"]:
            continue
        if route.get("family") != "article_post":
            raise DiscoveryArtifactError("only canonical article routes may enter the news sitemap")
        record = approved_record(route, records)
        title = ((record.get("seo") or {}).get("title") or record.get("title"))
        if not isinstance(title, str) or not title.strip():
            raise DiscoveryArtifactError("news-sitemap article requires a source-backed title")
        published = parse_datetime(record.get("published_at"), "published_at")
        locale = record.get("locale")
        if not isinstance(locale, str) or not locale:
            raise DiscoveryArtifactError("news-sitemap article requires a source-backed locale")
        url = ET.SubElement(root, f"{{{SITEMAP_NS}}}url")
        ET.SubElement(url, f"{{{SITEMAP_NS}}}loc").text = absolute_https_url(
            route.get("canonical_url"), "news route canonical URL"
        )
        news = ET.SubElement(url, f"{{{NEWS_NS}}}news")
        publication = ET.SubElement(news, f"{{{NEWS_NS}}}publication")
        ET.SubElement(publication, f"{{{NEWS_NS}}}name").text = site_name
        ET.SubElement(publication, f"{{{NEWS_NS}}}language").text = locale.split("-", 1)[0].lower()
        ET.SubElement(news, f"{{{NEWS_NS}}}publication_date").text = published.isoformat()
        ET.SubElement(news, f"{{{NEWS_NS}}}title").text = title
    return xml_bytes(root)


def build_artifacts(report: dict, records: dict[str, dict], site_name: str, report_sha256: str) -> dict[str, bytes]:
    routes = validate_report(report)
    sitemap = render_sitemap(routes, records)
    news_sitemap = render_news_sitemap(routes, records, site_name)
    feed_disposition = {
        "schema_version": 1,
        "source": report.get("source", {}),
        "feeds": report["feeds"],
        "note": "RSS files are intentionally omitted until channel metadata and eligible canonical content are source-backed.",
    }
    feed_bytes = (json.dumps(feed_disposition, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    manifest = {
        "schema_version": 1,
        "source": report.get("source", {}),
        "route_report_sha256": report_sha256,
        "route_count": len(routes),
        "sitemap_url_count": sum(bool(route["sitemap_eligible"]) for route in routes),
        "news_sitemap_url_count": sum(bool(route["news_sitemap_eligible"]) for route in routes),
        "outputs": {
            "sitemap": "generated/seo/sitemap.xml",
            "news_sitemap": "generated/seo/news-sitemap.xml",
            "feed_disposition": "generated/seo/feed-disposition.json",
        },
        "rss_files_emitted": [],
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return {
        "sitemap.xml": sitemap,
        "news-sitemap.xml": news_sitemap,
        "feed-disposition.json": feed_bytes,
        "manifest.json": manifest_bytes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true", help="verify committed artifacts match the deterministic plan")
    args = parser.parse_args()
    report_path = args.root / ROUTE_REPORT
    report_bytes = report_path.read_bytes()
    report = json.loads(report_bytes)
    records, site_name = load_canonical_records(args.root)
    artifacts = build_artifacts(report, records, site_name, hashlib.sha256(report_bytes).hexdigest())
    output_root = args.root / OUTPUT_DIR
    errors = []
    for name, expected in sorted(artifacts.items()):
        path = output_root / name
        if args.check:
            if not path.is_file() or path.read_bytes() != expected:
                errors.append(f"generated SEO artifact is stale: {path.relative_to(args.root)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
    if errors:
        raise SystemExit("\n".join(errors))
    print(
        f"routes={len(report['routes'])} sitemap={report['summary']['sitemap_eligible_count']} "
        f"news_sitemap={report['summary']['news_sitemap_eligible_count']} rss_emitted=0"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
