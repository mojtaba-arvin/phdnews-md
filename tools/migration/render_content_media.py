from __future__ import annotations

import argparse
import hashlib
import html
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit


ROOT = Path(__file__).resolve().parents[2]
URL_INDEX_PARTS = (
    ROOT / "migration/intermediate/content-media-url-index-part-001.json",
    ROOT / "migration/intermediate/content-media-url-index-part-002.json",
)
COPY_PLAN_PATH = ROOT / "migration/manifests/content-media-binary-copy-plan.json"
FALLBACKS_PATH = ROOT / "migration/reports/content-media-format-fallbacks.json"
REVERSE_VALIDATION_PATH = ROOT / "migration/reports/content-media-reverse-validation.json"
DEFAULT_REPORT_PATH = ROOT / "migration/reports/content-media-render-validation.json"
ASSET_PREFIX = "migration/assets/legacy/phdnews-m/"
EXPECTED_HOST = "phdnews.github.io"


class MediaRenderError(ValueError):
    """Raised when a source media URL cannot be rendered safely."""


class MediaAssetMissing(MediaRenderError):
    """Raised when neither the exact asset nor a verified fallback exists."""


class MediaMimeMismatch(MediaRenderError):
    """Raised when the file extension and binary signature disagree."""


class MediaUnsupportedForBrowser(MediaRenderError):
    """Raised when the selected asset format is unsupported by the target browser."""


@dataclass(frozen=True)
class MediaResolution:
    source_url: str
    source_repo_path: str
    destination_path: str
    mime_type: str
    disposition: str
    browser_coverage: str
    occurrences: int
    source_blob_sha: str
    destination_blob_sha: str


def git_blob_sha(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def detect_mime_type(path: str, data: bytes) -> str:
    extension = Path(path).suffix.lower()
    expected = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }
    if extension not in expected:
        raise MediaRenderError(f"unsupported media extension: {extension or '<none>'}")
    if data.startswith(b"\xff\xd8\xff"):
        actual = "image/jpeg"
    elif len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        actual = "image/webp"
    else:
        raise MediaRenderError(f"unsupported or invalid image signature for {path}")
    if actual != expected[extension]:
        raise MediaMimeMismatch(
            f"extension {extension} declares {expected[extension]} but bytes are {actual}"
        )
    return actual


def source_path_from_url(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != EXPECTED_HOST:
        raise MediaRenderError(f"unexpected media URL origin: {url}")
    if parsed.query or parsed.fragment or not (
        parsed.path.startswith("/m/i/") or parsed.path.startswith("/m/u/")
    ):
        raise MediaRenderError(f"unexpected media URL path or query: {url}")
    decoded_path = unquote(parsed.path, encoding="utf-8", errors="strict")
    source_path = "docs/" + decoded_path.removeprefix("/m/")
    parts = Path(source_path).parts
    valid_image_path = parts[:2] == ("docs", "i") and len(parts) == 5
    valid_user_path = parts[:2] == ("docs", "u") and len(parts) == 3
    if not (valid_image_path or valid_user_path) or ".." in parts:
        raise MediaRenderError(f"unsafe or malformed source media path: {source_path}")
    return source_path


def _safe_repo_path(root: Path, relative_path: str) -> Path:
    relative = Path(relative_path)
    if relative.is_absolute() or ".." in relative.parts:
        raise MediaRenderError(f"unsafe repository-relative path: {relative_path}")
    root_resolved = root.resolve()
    candidate = (root_resolved / relative).resolve()
    if not candidate.is_relative_to(root_resolved):
        raise MediaRenderError(f"path escapes repository root: {relative_path}")
    return candidate


def _identity(path: str) -> tuple[str, str, str]:
    parts = Path(path).parts
    if len(parts) != 5 or parts[:2] != ("docs", "i"):
        raise MediaRenderError(f"malformed media identity path: {path}")
    return parts[2], parts[3], Path(parts[4]).stem


def _browser_coverage(mime_type: str) -> str:
    return "all_browsers" if mime_type == "image/jpeg" else "webp_capable_browsers_only"


def resolve_media_url(
    url: str,
    *,
    root: Path,
    index_by_url: dict[str, dict],
    plan_by_source_path: dict[str, dict],
    fallback_by_missing_path: dict[str, dict],
    supports_webp: bool = True,
) -> MediaResolution:
    item = index_by_url.get(url)
    if item is None:
        raise MediaAssetMissing(f"media URL is not present in the pinned URL index: {url}")
    source_path = item["source_repo_path"]
    if source_path_from_url(url) != source_path:
        raise MediaRenderError(f"URL/path identity mismatch for {url}")

    if item.get("source_path_status") == "found":
        plan = plan_by_source_path.get(source_path)
        if plan is None:
            raise MediaAssetMissing(f"exact source path is absent from the binary copy plan: {source_path}")
        if plan.get("source_git_blob_sha") != item.get("source_git_blob_sha"):
            raise MediaRenderError(f"URL index and copy plan disagree on source blob SHA: {source_path}")
        expected_destination = ASSET_PREFIX + source_path
        if plan.get("destination_path") != expected_destination:
            raise MediaRenderError(f"exact asset destination is not canonical: {source_path}")
        destination_path = plan["destination_path"]
        expected_sha = plan["source_git_blob_sha"]
        source_sha = expected_sha
        disposition = "exact_source_asset"
    elif item.get("source_path_status") == "missing":
        fallback = fallback_by_missing_path.get(source_path)
        if fallback is None:
            raise MediaAssetMissing(f"missing exact media path has no verified fallback: {source_path}")
        media_id, rendition, stem = _identity(source_path)
        fallback_id, fallback_rendition, fallback_stem = _identity(fallback["fallback_source_path"])
        if (media_id, rendition, stem) != (fallback_id, fallback_rendition, fallback_stem):
            raise MediaRenderError(f"fallback changes media identity, rendition, or basename: {source_path}")
        if fallback.get("media_id") != media_id or fallback.get("rendition") != rendition:
            raise MediaRenderError(f"fallback metadata does not match path identity: {source_path}")
        media_id, rendition, stem = _identity(source_path)
        fallback_id, fallback_rendition, fallback_stem = _identity(fallback["fallback_source_path"])
        if (media_id, rendition, stem) != (fallback_id, fallback_rendition, fallback_stem):
            raise MediaRenderError(f"fallback changes media identity, rendition, or basename: {source_path}")
        if fallback.get("media_id") != media_id or fallback.get("rendition") != rendition:
            raise MediaRenderError(f"fallback metadata does not match path identity: {source_path}")
        source_sha = fallback.get("source_blob_sha", "")
        if not source_sha:
            raise MediaRenderError(f"fallback source blob SHA is missing: {source_path}")
        if fallback["disposition"] == "generated_jpeg_derivative":
            webp_destination = ASSET_PREFIX + fallback["fallback_source_path"]
            webp_path = _safe_repo_path(root, webp_destination)
            if not webp_path.is_file() or git_blob_sha(webp_path.read_bytes()) != source_sha:
                raise MediaRenderError(f"generated derivative source WebP SHA mismatch: {source_path}")
            if supports_webp:
                destination_path = webp_destination
                expected_sha = source_sha
                disposition = "same_identity_webp_only_fallback"
            else:
                destination_path = fallback.get("fallback_destination_path", "")
                expected_sha = fallback.get("destination_blob_sha", "")
                expected_generated = (
                    "migration/assets/generated/content-media-fallbacks/"
                    f"{media_id}/{rendition}/{stem}.jpg"
                )
                if destination_path != expected_generated or not expected_sha:
                    raise MediaRenderError(f"generated JPEG derivative provenance is incomplete: {source_path}")
                if fallback.get("width") != 500 or fallback.get("height") != 889:
                    raise MediaRenderError(f"generated JPEG derivative dimensions are not 500x889: {source_path}")
                if fallback.get("source_sha256") is None or fallback.get("destination_sha256") is None:
                    raise MediaRenderError(f"generated JPEG derivative SHA-256 provenance is incomplete: {source_path}")
                disposition = "generated_jpeg_derivative"
        else:
            expected_destination = ASSET_PREFIX + fallback["fallback_source_path"]
            if fallback.get("fallback_destination_path") != expected_destination:
                raise MediaRenderError(f"fallback destination is not canonical: {source_path}")
            expected_sha = fallback.get("destination_blob_sha", "")
            if not expected_sha or source_sha != expected_sha:
                raise MediaRenderError(f"fallback source and destination blob SHAs differ: {source_path}")
            destination_path = fallback["fallback_destination_path"]
            disposition = fallback["disposition"]

    else:
        raise MediaRenderError(f"unknown source path status for {source_path}: {item.get('source_path_status')}")

    asset_path = _safe_repo_path(root, destination_path)
    if not asset_path.is_file():
        raise MediaAssetMissing(f"destination media file is missing: {destination_path}")
    data = asset_path.read_bytes()
    actual_sha = git_blob_sha(data)
    if actual_sha != expected_sha:
        raise MediaRenderError(
            f"destination Git blob SHA mismatch for {destination_path}: {actual_sha} != {expected_sha}"
        )
    mime_type = detect_mime_type(destination_path, data)
    coverage = _browser_coverage(mime_type)
    if disposition == "generated_jpeg_derivative":
        if mime_type != "image/jpeg":
            raise MediaMimeMismatch(f"generated derivative is not JPEG: {destination_path}")
        from PIL import Image
        try:
            with Image.open(asset_path) as image:
                if image.size != (500, 889):
                    raise MediaRenderError(f"generated derivative dimensions are {image.size}, expected (500, 889)")
        except OSError as exc:
            raise MediaRenderError(f"generated derivative cannot be decoded: {destination_path}") from exc
    elif disposition != "exact_source_asset" and fallback.get("disposition") != "generated_jpeg_derivative":
        fallback_coverage = fallback.get("browser_coverage")
        if fallback_coverage != coverage:
            raise MediaRenderError(
                f"fallback browser coverage {fallback_coverage} conflicts with {mime_type}: {source_path}"
            )
    if mime_type == "image/webp" and not supports_webp:
        raise MediaUnsupportedForBrowser(
            f"{source_path} resolves only to WebP for this browser; no verified JPEG derivative is available"
        )

    return MediaResolution(
        source_url=url,
        source_repo_path=source_path,
        destination_path=destination_path,
        mime_type=mime_type,
        disposition=disposition,
        browser_coverage=coverage,
        occurrences=int(item.get("occurrences", 0)),
        source_blob_sha=source_sha,
        destination_blob_sha=actual_sha,
    )


def render_img_tag(
    url: str,
    alt: str,
    *,
    root: Path,
    index_by_url: dict[str, dict],
    plan_by_source_path: dict[str, dict],
    fallback_by_missing_path: dict[str, dict],
    supports_webp: bool = True,
) -> str:
    resolved = resolve_media_url(
        url,
        root=root,
        index_by_url=index_by_url,
        plan_by_source_path=plan_by_source_path,
        fallback_by_missing_path=fallback_by_missing_path,
        supports_webp=supports_webp,
    )
    src = "/" + quote(resolved.destination_path, safe="/")
    return (
        f'<img src="{html.escape(src, quote=True)}" '
        f'alt="{html.escape(alt, quote=True)}" '
        f'data-media-mime="{resolved.mime_type}" />'
    )


def _read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MediaRenderError(f"cannot read JSON input {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise MediaRenderError(f"JSON input must be an object: {path}")
    return value


def load_media_inputs(root: Path = ROOT) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict], dict]:
    index_by_url: dict[str, dict] = {}
    for part_path in (
        root / "migration/intermediate/content-media-url-index-part-001.json",
        root / "migration/intermediate/content-media-url-index-part-002.json",
    ):
        part = _read_json(part_path)
        for raw in part.get("assets", []):
            item = dict(raw)
            url = item["url"]
            payload_paths = item.get("payload_paths")
            if payload_paths is None:
                payload_paths = json.loads(item.get("payload_paths_json", "[]"))
            item["payload_paths"] = sorted(set(payload_paths))
            item["occurrences"] = int(item["occurrences"])
            previous = index_by_url.get(url)
            if previous is None:
                index_by_url[url] = item
                continue
            for key in ("source_repo_path", "source_git_blob_sha", "source_path_status"):
                if previous.get(key) != item.get(key):
                    raise MediaRenderError(f"conflicting URL index mapping for {url}: {key}")
            previous["occurrences"] += item["occurrences"]
            previous["payload_paths"] = sorted(set(previous["payload_paths"]) | set(item["payload_paths"]))

    plan_doc = _read_json(root / "migration/manifests/content-media-binary-copy-plan.json")
    plan_by_source_path = {item["source_repo_path"]: item for item in plan_doc.get("assets", [])}
    fallback_doc = _read_json(root / "migration/reports/content-media-format-fallbacks.json")
    fallback_by_missing_path = {
        item["missing_source_path"]: item for item in fallback_doc.get("fallbacks", [])
    }
    reverse_doc = _read_json(root / "migration/reports/content-media-reverse-validation.json")
    return index_by_url, plan_by_source_path, fallback_by_missing_path, {
        "source": fallback_doc.get("source", {}),
        "source_tree_sha": reverse_doc.get("source", {}).get("git_tree_sha"),
        "destination_repository": reverse_doc.get("destination", {}).get("repository"),
    }


def build_report(root: Path = ROOT) -> dict:
    index, plan, fallbacks, provenance = load_media_inputs(root)
    results = []
    mime_counts: dict[str, dict[str, int]] = {}
    payload_paths: set[str] = set()
    total_occurrences = 0
    exact_occurrences = 0
    fallback_occurrences = 0
    webp_required_occurrences = 0
    webp_required_urls = 0
    disposition_counts: dict[str, dict[str, int]] = {}

    for url, item in sorted(index.items(), key=lambda pair: pair[1]["source_repo_path"]):
        payload_paths.update(item["payload_paths"])
        total_occurrences += item["occurrences"]
        resolved = resolve_media_url(
            url,
            root=root,
            index_by_url=index,
            plan_by_source_path=plan,
            fallback_by_missing_path=fallbacks,
            supports_webp=True,
        )
        if item.get("source_path_status") == "missing":
            fallback = fallbacks.get(item["source_repo_path"], {})
            if fallback.get("disposition") == "generated_jpeg_derivative":
                non_webp = resolve_media_url(
                    url,
                    root=root,
                    index_by_url=index,
                    plan_by_source_path=plan,
                    fallback_by_missing_path=fallbacks,
                    supports_webp=False,
                )
                if non_webp.disposition != "generated_jpeg_derivative" or non_webp.mime_type != "image/jpeg":
                    raise MediaRenderError(f"generated JPEG fallback did not resolve for non-WebP browser: {url}")
                generated_jpeg_fallback_urls += 1
                generated_jpeg_fallback_occurrences += non_webp.occurrences
        result = asdict(resolved)
        results.append(result)
        bucket = mime_counts.setdefault(resolved.mime_type, {"unique_urls": 0, "occurrences": 0})
        bucket["unique_urls"] += 1
        bucket["occurrences"] += resolved.occurrences
        if resolved.mime_type == "image/webp":
            webp_required_urls += 1
            webp_required_occurrences += resolved.occurrences
        if resolved.disposition == "exact_source_asset":
            exact_occurrences += resolved.occurrences
        else:
            fallback_occurrences += resolved.occurrences
            bucket = disposition_counts.setdefault(
                resolved.disposition, {"unique_urls": 0, "occurrences": 0}
            )
            bucket["unique_urls"] += 1
            bucket["occurrences"] += resolved.occurrences

    found_count = sum(item.get("source_path_status") == "found" for item in index.values())
    missing_count = sum(item.get("source_path_status") == "missing" for item in index.values())
    missing_occurrences = sum(
        item["occurrences"] for item in index.values() if item.get("source_path_status") == "missing"
    )
    if len(index) != 277 or total_occurrences != 3352 or found_count != 274 or missing_count != 3:
        raise MediaRenderError(
            "media URL inventory drifted: "
            f"urls={len(index)}, occurrences={total_occurrences}, found={found_count}, missing={missing_count}"
        )
    if len(plan) != 274 or len(fallback_by_missing_path) != 3 or len(payload_paths) != 253:
        raise MediaRenderError(
            f"media evidence inventory drifted: plan={len(plan)}, fallbacks={len(fallbacks)}, media_bearing_payloads={len(payload_paths)}"
        )
    expected_mime_counts = {
        "image/jpeg": {"unique_urls": 141, "occurrences": 1687},
        "image/webp": {"unique_urls": 136, "occurrences": 1665},
    }
    expected_fallback_counts = {
        "same_identity_jpeg_fallback": {"unique_urls": 2, "occurrences": 16},
        "same_identity_webp_only_fallback": {"unique_urls": 1, "occurrences": 14},
    }
    if mime_counts != expected_mime_counts:
        raise MediaRenderError(f"media MIME inventory drifted: {mime_counts}")
    if disposition_counts != expected_fallback_counts:
        raise MediaRenderError(f"media fallback inventory drifted: {disposition_counts}")
    if exact_occurrences != 3322 or fallback_occurrences != 30 or webp_required_urls != 136 or webp_required_occurrences != 1665:
        raise MediaRenderError("media exact/fallback occurrence or browser-format totals drifted")
    if generated_jpeg_fallback_urls != 1 or generated_jpeg_fallback_occurrences != 14:
        raise MediaRenderError(
            "non-WebP browser fallback coverage drifted: "
            f"urls={generated_jpeg_fallback_urls}, occurrences={generated_jpeg_fallback_occurrences}"
        )

    return {
        "schema": "phdnews-content-media-render-validation/v1",
        "source": {
            "repository": provenance["source"].get("repository"),
            "commit": provenance["source"].get("commit"),
            "git_tree_sha": provenance["source_tree_sha"],
        },
        "destination": {
            "repository": provenance["destination_repository"],
            "asset_root": ASSET_PREFIX,
            "verification_scope": "current checkout; every resolved destination Git blob SHA is checked",
        },
        "summary": {
            "media_bearing_payloads": len(payload_paths),
            "unique_media_urls": len(index),
            "asset_url_occurrences": total_occurrences,
            "exact_source_paths": found_count,
            "exact_source_occurrences": exact_occurrences,
            "missing_exact_source_paths": missing_count,
            "missing_exact_source_occurrences": missing_occurrences,
            "verified_fallback_paths": len(fallbacks),
            "fallback_occurrences": fallback_occurrences,
            "resolved_urls_for_webp_capable_browsers": len(results),
            "resolved_occurrences_for_webp_capable_browsers": sum(x["occurrences"] for x in results),
            "mime_type_counts": mime_counts,
            "webp_required_unique_urls": webp_required_urls,
            "webp_required_occurrences": webp_required_occurrences,
            "generated_jpeg_fallback_unique_urls": generated_jpeg_fallback_urls,
            "generated_jpeg_fallback_occurrences": generated_jpeg_fallback_occurrences,
            "fallback_dispositions": disposition_counts,
            "unresolved_urls_for_webp_capable_browsers": 0,
            "mime_mismatches": 0,
            "destination_blob_sha_mismatches": 0,
        },
        "boundary": {
            "exact_missing_paths_recovered": 0,
            "same_identity_alternate_renditions_are_not_claimed_byte_identical_to_missing_variants": True,
            "webp_only_fallback_requires_webp_capable_browser": True,
            "generated_jpeg_derivative_covers_non_webp_browsers": True,
            "generated_derivative_is_not_claimed_byte_identical_to_source": True,
            "renderer_refuses_webp_when_browser_support_is_false": True,
            "no_cross_identity_or_different_rendition_substitution": True,
        },
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and render source-backed local content-media assets.")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT_PATH)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="write the deterministic validation report")
    mode.add_argument("--check", action="store_true", help="compare the committed report with current assets")
    args = parser.parse_args()
    expected = build_report()
    rendered = json.dumps(expected, ensure_ascii=False, indent=2) + "\n"
    if args.write:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered, encoding="utf-8")
        print(f"Validated {expected['summary']['unique_media_urls']} media URLs and wrote {args.report}")
        return 0
    try:
        current = args.report.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"media render validation report is missing: {args.report}: {exc}") from exc
    if current != rendered:
        raise SystemExit(f"media render validation report is stale: {args.report}")
    print(f"Verified {expected['summary']['unique_media_urls']} media URLs against {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
