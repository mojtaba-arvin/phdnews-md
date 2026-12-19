from __future__ import annotations

import json
from pathlib import Path

from scripts.compare_legacy_build_seo import build_comparison, compare_route


def test_compare_route_reports_source_backed_field_differences(tmp_path: Path) -> None:
    source_path = "gatsby-site/public/page-data/shared/example/page-data.json"
    payload = {
        "path": "/shared/example/",
        "result": {
            "data": {
                "post": {
                    "seo": {
                        "title": "Legacy title",
                        "md": "Legacy description",
                        "ca": "https://example.test/legacy/",
                        "ot": "Legacy OG title",
                        "od": "Legacy OG description",
                        "sc": {
                            "raw": json.dumps({
                                "@context": "https://schema.org",
                                "@type": "NewsArticle",
                            })
                        },
                    }
                }
            }
        },
    }
    source_file = tmp_path / source_path
    source_file.parent.mkdir(parents=True)
    source_file.write_text(json.dumps(payload), encoding="utf-8")
    route = {
        "route": "/shared/example/",
        "family": "article_post",
        "source_path": source_path,
        "title": "Canonical title",
        "description": "Legacy description",
        "canonical_url_candidate": "https://example.test/canonical/",
        "open_graph": {"title": "Legacy OG title", "description": "Legacy OG description"},
        "twitter": None,
        "structured_data": json.loads(payload["result"]["data"]["post"]["seo"]["sc"]["raw"]),
        "metadata_disposition": "complete",
        "robots": "noindex,follow",
        "sitemap_eligible": False,
        "news_sitemap_eligible": False,
    }

    result = compare_route(route, tmp_path)

    assert result["legacy_route"] == "/shared/example/"
    assert result["legacy_seo_present"] is True
    assert result["difference_fields"] == ["canonical_url_candidate", "title"]
    assert result["differences"]["title"] == {
        "legacy": "Legacy title",
        "current": "Canonical title",
    }
    assert len(result["source_file_sha256"]) == 64


def test_build_comparison_requires_exact_inventory_and_summarizes_routes(tmp_path: Path) -> None:
    source_path = "gatsby-site/public/page-data/index/page-data.json"
    payload = {"path": "/", "result": {"data": {}}}
    source_file = tmp_path / source_path
    source_file.parent.mkdir(parents=True)
    source_file.write_text(json.dumps(payload), encoding="utf-8")
    route = {
        "route": "/",
        "family": "home",
        "source_path": source_path,
        "title": None,
        "description": None,
        "canonical_url_candidate": None,
        "open_graph": None,
        "twitter": None,
        "structured_data": None,
        "metadata_disposition": "unavailable",
        "robots": "noindex,follow",
        "sitemap_eligible": False,
        "news_sitemap_eligible": False,
    }

    report = build_comparison(
        {"source_commit": "build-sha", "files": [source_path]},
        {"routes": [route], "route_report_sha256": "route-report-sha"},
        tmp_path,
        "source-sha",
    )

    assert report["source"]["source_commit"] == "source-sha"
    assert report["source"]["build_commit"] == "build-sha"
    assert report["summary"]["route_count"] == 1
    assert report["summary"]["exact_metadata_match_count"] == 1
    assert report["routes"][0]["legacy_seo_present"] is False



def test_invalid_legacy_json_ld_is_reported_even_when_current_data_is_absent(tmp_path: Path) -> None:
    source_path = "gatsby-site/public/page-data/shared/invalid/page-data.json"
    payload = {
        "path": "/shared/invalid/",
        "result": {"data": {"post": {"seo": {"sc": {"raw": "{not-json"}}}}},
    }
    source_file = tmp_path / source_path
    source_file.parent.mkdir(parents=True)
    source_file.write_text(json.dumps(payload), encoding="utf-8")
    route = {
        "route": "/shared/invalid/",
        "family": "article_post",
        "source_path": source_path,
        "title": None,
        "description": None,
        "canonical_url_candidate": None,
        "open_graph": None,
        "twitter": None,
        "structured_data": None,
        "metadata_disposition": "unavailable",
        "robots": "noindex,follow",
        "sitemap_eligible": False,
        "news_sitemap_eligible": False,
    }

    result = compare_route(route, tmp_path)

    assert result["legacy_structured_data_valid"] is False
    assert "structured_data" in result["difference_fields"]
