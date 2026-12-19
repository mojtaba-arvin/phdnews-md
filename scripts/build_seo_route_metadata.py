#!/usr/bin/env python3
"""Build a source-backed SEO metadata disposition for every pinned public route."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_seo_discovery_artifacts import load_canonical_records, validate_report

REPORT = Path("migration/reports/seo-route-disposition-report.json")
OUTPUT_DIR = Path("generated/seo")
ARTICLE_ROUTE_SNAPSHOT_DIR = Path("migration/snapshots/build/article-seo-route-metadata")


class RouteMetadataError(ValueError):
    pass


def parsed_structured_data(seo: dict, target: str) -> object | None:
    raw = seo.get("structured_data_raw") or seo.get("schema_raw")
    if raw in (None, ""):
        return None
    if not isinstance(raw, str):
        raise RouteMetadataError(f"structured data must be serialized JSON for {target}")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RouteMetadataError(f"invalid structured data JSON for {target}: {exc}") from exc
    if not isinstance(value, dict):
        raise RouteMetadataError(f"structured data root must be an object for {target}")
    return value


def nonempty_object(value: object) -> dict | None:
    if not isinstance(value, dict):
        return None
    filtered = {key: item for key, item in value.items() if item not in (None, "", [], {})}
    return filtered or None



def canonical_urls_equivalent(left: object, right: object) -> bool:
    if not isinstance(left, str) or not isinstance(right, str):
        return False
    if left == right:
        return True
    try:
        a = urlsplit(left)
        b = urlsplit(right)
    except ValueError:
        return False
    if (
        a.scheme.lower(), a.netloc.lower(), a.query, a.fragment
    ) != (
        b.scheme.lower(), b.netloc.lower(), b.query, b.fragment
    ):
        return False
    return [unquote(part) for part in a.path.split("/")] == [
        unquote(part) for part in b.path.split("/")
    ]


def load_article_route_metadata_snapshots(root: Path = ROOT) -> tuple[dict[str, dict], str]:
    manifest_path = root / ARTICLE_ROUTE_SNAPSHOT_DIR / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RouteMetadataError(f"cannot read article route snapshot manifest: {exc}") from exc
    if manifest.get("schema_version") != 1:
        raise RouteMetadataError("unsupported article route snapshot manifest schema")
    source = manifest.get("source") or {}
    build_commit = source.get("build_commit")
    if not isinstance(build_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", build_commit):
        raise RouteMetadataError("article route snapshot must pin a full Build commit SHA")
    summary = manifest.get("summary") or {}
    if summary.get("article_count") != 33 or summary.get("route_count") != 66:
        raise RouteMetadataError("article route snapshot manifest must cover 33 articles and 66 routes")
    batches = manifest.get("batches")
    if not isinstance(batches, list) or len(batches) != 9:
        raise RouteMetadataError("article route snapshot manifest must enumerate all nine batches")

    expected_prefix = ARTICLE_ROUTE_SNAPSHOT_DIR.as_posix() + "/"
    snapshots: dict[str, dict] = {}
    ids: dict[str, list[dict]] = {}
    for batch_entry in batches:
        relative = batch_entry.get("path")
        if not isinstance(relative, str) or not relative.startswith(expected_prefix):
            raise RouteMetadataError(f"snapshot batch path is outside the pinned snapshot directory: {relative}")
        batch_path = Path(relative)
        if ".." in batch_path.parts:
            raise RouteMetadataError(f"snapshot batch path traversal is not allowed: {relative}")
        try:
            batch = json.loads((root / batch_path).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RouteMetadataError(f"cannot read article route snapshot batch {relative}: {exc}") from exc
        batch_source = batch.get("source") or {}
        if batch_source.get("build_commit") != build_commit or batch_source.get("batch") != batch_entry.get("batch"):
            raise RouteMetadataError(f"article route snapshot batch pin mismatch: {relative}")
        rows = batch.get("records")
        if not isinstance(rows, list) or len(rows) != batch_entry.get("route_count"):
            raise RouteMetadataError(f"article route snapshot batch count mismatch: {relative}")
        if batch_source.get("article_count") != batch_entry.get("article_count"):
            raise RouteMetadataError(f"article route snapshot article count mismatch: {relative}")
        for row in rows:
            route = row.get("route_path")
            post_id = row.get("post_id")
            post_uri = row.get("post_uri")
            if not isinstance(route, str) or not route.startswith("/") or not isinstance(post_uri, str) or not post_uri.startswith("/"):
                raise RouteMetadataError(f"article route snapshot has an invalid route identity: {relative}")
            if not isinstance(post_id, str) or not re.fullmatch(r"article:[a-z0-9]+", post_id):
                raise RouteMetadataError(f"article route snapshot has an invalid post ID: {route}")
            if not isinstance(row.get("seo"), dict):
                raise RouteMetadataError(f"article route snapshot is missing its SEO projection: {route}")
            if not re.fullmatch(r"[0-9a-f]{40}", str(row.get("source_blob_sha", ""))):
                raise RouteMetadataError(f"article route snapshot has an invalid source blob SHA: {route}")
            if not re.fullmatch(r"[0-9a-f]{64}", str(row.get("source_content_sha256", ""))):
                raise RouteMetadataError(f"article route snapshot has an invalid source content SHA-256: {route}")
            if route in snapshots:
                raise RouteMetadataError(f"duplicate article route snapshot: {route}")
            snapshots[route] = row
            ids.setdefault(post_id, []).append(row)
    if len(snapshots) != 66 or len(ids) != 33:
        raise RouteMetadataError("article route snapshots must contain exactly 66 routes for 33 articles")
    for post_id, pair in ids.items():
        if len(pair) != 2 or pair[0].get("post_uri") != pair[1].get("post_uri") or pair[0].get("seo") != pair[1].get("seo"):
            raise RouteMetadataError(f"article route snapshots do not reconcile as an exact pair: {post_id}")
    if summary.get("source_blob_sha_verified_count") != 66 or summary.get("source_content_sha256_verified_count") != 66:
        raise RouteMetadataError("article route snapshot manifest does not attest all 66 source digests")
    return snapshots, build_commit


def _normalized_social_projection(value: object) -> dict | None:
    if not isinstance(value, dict):
        return None
    return nonempty_object({
        "title": value.get("title"),
        "description": value.get("description"),
        "image_url_candidate": value.get("image_url_candidate", value.get("image_url", value.get("image"))),
    })


def _structured_data_projection_matches(source_raw: object, canonical_raw: object) -> bool:
    if source_raw == canonical_raw:
        return True
    if not isinstance(source_raw, str) or not isinstance(canonical_raw, str):
        return False
    try:
        return json.loads(source_raw) == json.loads(canonical_raw)
    except json.JSONDecodeError:
        return False


def snapshot_matches_article_record(snapshot: dict, record: dict) -> bool:
    source = snapshot.get("seo") or {}
    canonical = record.get("seo") or {}
    return (
        source.get("title") == canonical.get("title")
        and source.get("meta_description") == canonical.get("meta_description")
        and canonical_urls_equivalent(source.get("canonical_url_candidate"), canonical.get("canonical_url"))
        and _normalized_social_projection(source.get("open_graph")) == _normalized_social_projection(canonical.get("open_graph"))
        and _normalized_social_projection(source.get("twitter")) == _normalized_social_projection(canonical.get("twitter"))
        and _structured_data_projection_matches(source.get("structured_data_raw"), canonical.get("structured_data_raw"))
    )


def build_route_metadata(report: dict, records: dict[str, dict], report_sha256: str, *, root: Path = ROOT) -> dict:
    routes = validate_report(report)
    article_snapshots, snapshot_build_commit = load_article_route_metadata_snapshots(root)
    if snapshot_build_commit != (report.get("source") or {}).get("build_commit"):
        raise RouteMetadataError("article route snapshots and route disposition report use different Build commits")
    taxonomy_by_uri: dict[str, dict] = {}
    for record in records.values():
        if record.get("type") not in {"category", "tag"}:
            continue
        uri = record.get("uri_locator")
        if not isinstance(uri, str) or not uri:
            continue
        normalized_uri = unquote(uri)
        if normalized_uri in taxonomy_by_uri:
            raise RouteMetadataError(f"duplicate taxonomy URI locator: {uri}")
        taxonomy_by_uri[normalized_uri] = record

    output_routes = []
    counts = {"complete": 0, "partial": 0, "unavailable": 0}
    for route in routes:
        family = route["family"]
        target = route.get("canonical_target")
        record = None
        if family in {"article_post", "shared_landing"} and target:
            record = records.get(target)
            if record is None or record.get("type") != "article":
                raise RouteMetadataError(f"article route has no exact canonical article record: {target}")
            snapshot = article_snapshots.get(route["route"])
            if snapshot is None or snapshot.get("post_id") != target:
                raise RouteMetadataError(f"article route has no exact pinned Build identity snapshot: {route['route']}")
            if snapshot.get("post_uri") != record.get("route"):
                raise RouteMetadataError(f"Build post URI does not match the canonical article route: {route['route']}")
            if family == "article_post" and unquote(route["route"]) != unquote(record["route"]):
                raise RouteMetadataError(f"article-post route does not match its canonical article route: {route['route']}")
            if family == "shared_landing" and route["route"] != f"/shared/{target.split(':', 1)[1]}/":
                raise RouteMetadataError(f"shared landing route does not match its exact article identity: {route['route']}")
            if not snapshot_matches_article_record(snapshot, record):
                raise RouteMetadataError(f"pinned Build SEO projection does not match canonical article record: {route['route']}")
        elif family == "category_index":
            record = taxonomy_by_uri.get(unquote(route["route"]))
            if record is not None and record.get("type") != "category":
                raise RouteMetadataError(f"category route resolved to a non-category record: {route['route']}")
        elif family == "hashtag_index":
            record = taxonomy_by_uri.get(unquote(route["route"]))
            if record is not None and record.get("type") != "tag":
                raise RouteMetadataError(f"hashtag route resolved to a non-tag record: {route['route']}")
        elif family in {"category_post_pagination", "category_topic_pagination"} and target:
            record = taxonomy_by_uri.get(unquote(target))
            if record is not None and record.get("type") != "category":
                raise RouteMetadataError(f"category pagination resolved to a non-category record: {route['route']}")
        elif family == "hashtag_post_pagination" and target:
            record = taxonomy_by_uri.get(unquote(target))
            if record is not None and record.get("type") != "tag":
                raise RouteMetadataError(f"hashtag pagination resolved to a non-tag record: {route['route']}")
        elif family == "discussion_status" and target:
            candidate = records.get(target)
            if candidate is not None and candidate.get("type") == "discussion_entry":
                record = candidate
        elif family in {"home", "topics_archive_first_page"} and target:
            candidate = records.get(target)
            if candidate is not None and candidate.get("type") == "page_definition":
                record = candidate

        seo = record.get("seo") or {} if record else {}
        title = seo.get("title") or (record.get("title") if record else None) or (record.get("name") if record else None)
        description = (
            seo.get("meta_description")
            or (record.get("description") if record else None)
            or (record.get("excerpt") if record else None)
            or (record.get("summary") if record else None)
        )
        if title and description:
            disposition = "complete"
        elif title or description:
            disposition = "partial"
        else:
            disposition = "unavailable"
        counts[disposition] += 1

        canonical_candidate = seo.get("canonical_url") if isinstance(seo, dict) else None
        if canonical_candidate == "":
            canonical_candidate = None
        emitted_canonical = route.get("canonical_url") if route["sitemap_eligible"] else None
        open_graph = nonempty_object(seo.get("open_graph")) if isinstance(seo, dict) else None
        twitter = nonempty_object(seo.get("twitter")) if isinstance(seo, dict) else None
        structured = parsed_structured_data(seo, target or route["route"]) if isinstance(seo, dict) else None
        source_fields = []
        if title:
            source_fields.append("title")
        if description:
            source_fields.append("description")
        if canonical_candidate:
            source_fields.append("canonical_url_candidate")
        if open_graph:
            source_fields.append("open_graph")
        if twitter:
            source_fields.append("twitter")
        if structured:
            source_fields.append("structured_data")

        output_routes.append({
            "route": route["route"],
            "family": family,
            "source_path": route["source_path"],
            "source_record_id": record.get("id") if record else None,
            "metadata_inheritance": (
                {
                    "type": "exact_article_record",
                    "source_route": record.get("route"),
                    "source_record_id": record.get("id"),
                }
                if record and family == "shared_landing"
                else {
                    "type": "exact_base_taxonomy_record",
                    "source_route": target,
                    "source_record_id": record.get("id"),
                }
                if record and family in {
                    "category_post_pagination", "category_topic_pagination", "hashtag_post_pagination"
                }
                else None
            ),
            "metadata_disposition": disposition,
            "metadata_reason": (
                route["reason"]
                if disposition == "unavailable" or family.endswith("_pagination")
                else None
            ),
            "title": title if isinstance(title, str) and title.strip() else None,
            "description": description if isinstance(description, str) and description.strip() else None,
            "canonical_url": emitted_canonical,
            "canonical_url_candidate": canonical_candidate,
            "robots": route["robots"],
            "sitemap_eligible": route["sitemap_eligible"],
            "news_sitemap_eligible": route["news_sitemap_eligible"],
            "open_graph": open_graph,
            "twitter": twitter,
            "structured_data": structured,
            "source_fields": source_fields,
        })

    output_routes.sort(key=lambda item: item["route"])
    return {
        "schema_version": 1,
        "source": report.get("source", {}),
        "route_report_sha256": report_sha256,
        "summary": {
            "route_count": len(output_routes),
            "complete_metadata_count": counts["complete"],
            "partial_metadata_count": counts["partial"],
            "unavailable_metadata_count": counts["unavailable"],
            "indexable_count": sum(1 for item in output_routes if not item["robots"].startswith("noindex")),
            "sitemap_eligible_count": sum(1 for item in output_routes if item["sitemap_eligible"]),
            "news_sitemap_eligible_count": sum(1 for item in output_routes if item["news_sitemap_eligible"]),
        },
        "routes": output_routes,
    }


def render_outputs(report: dict, report_sha256: str) -> dict[str, bytes]:
    records, _site_name = load_canonical_records(ROOT)
    metadata = build_route_metadata(report, records, report_sha256, root=ROOT)
    rendered = (json.dumps(metadata, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    manifest = {
        "schema_version": 1,
        "source": metadata["source"],
        "route_report_sha256": report_sha256,
        "route_count": metadata["summary"]["route_count"],
        "complete_metadata_count": metadata["summary"]["complete_metadata_count"],
        "partial_metadata_count": metadata["summary"]["partial_metadata_count"],
        "unavailable_metadata_count": metadata["summary"]["unavailable_metadata_count"],
        "output": "generated/seo/route-metadata.json",
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return {"route-metadata.json": rendered, "route-metadata-manifest.json": manifest_bytes}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report_path = args.root / REPORT
    report_bytes = report_path.read_bytes()
    report = json.loads(report_bytes)
    records, _site_name = load_canonical_records(args.root)
    metadata = build_route_metadata(report, records, hashlib.sha256(report_bytes).hexdigest(), root=args.root)
    rendered = (json.dumps(metadata, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    manifest = {
        "schema_version": 1,
        "source": metadata["source"],
        "route_report_sha256": hashlib.sha256(report_bytes).hexdigest(),
        "route_count": metadata["summary"]["route_count"],
        "complete_metadata_count": metadata["summary"]["complete_metadata_count"],
        "partial_metadata_count": metadata["summary"]["partial_metadata_count"],
        "unavailable_metadata_count": metadata["summary"]["unavailable_metadata_count"],
        "output": "generated/seo/route-metadata.json",
    }
    outputs = {
        "route-metadata.json": rendered,
        "route-metadata-manifest.json": (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"),
    }
    output_root = args.root / OUTPUT_DIR
    errors = []
    for name, expected in sorted(outputs.items()):
        path = output_root / name
        if args.check:
            if not path.is_file() or path.read_bytes() != expected:
                errors.append(f"generated route metadata is stale: {path.relative_to(args.root)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
    if errors:
        raise SystemExit("\n".join(errors))
    print(
        f"routes={metadata['summary']['route_count']} complete={metadata['summary']['complete_metadata_count']} "
        f"partial={metadata['summary']['partial_metadata_count']} unavailable={metadata['summary']['unavailable_metadata_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
