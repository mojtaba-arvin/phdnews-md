#!/usr/bin/env python3
"""Generate a deterministic JPEG derivative for the pinned WebP-only media fallback."""
from __future__ import annotations

import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
from typing import Any

import yaml
from PIL import Image, ImageOps, __version__ as PILLOW_VERSION, features


ROOT = Path(__file__).resolve().parents[1]
MEDIA_ID = "628dc425-b5ac-48cd-a4f2-c382d06bb153"
RENDITION = "500x889"
BASENAME = "نتایج-دکتری-1401"
MISSING_SOURCE_PATH = f"docs/i/{MEDIA_ID}/{RENDITION}/{BASENAME}.jpg"
SOURCE_REPO_PATH = f"docs/i/{MEDIA_ID}/{RENDITION}/{BASENAME}.webp"
SOURCE_ASSET_PATH = f"migration/assets/legacy/phdnews-m/{SOURCE_REPO_PATH}"
GENERATED_ASSET_PATH = (
    f"migration/assets/generated/content-media-fallbacks/{MEDIA_ID}/{RENDITION}/{BASENAME}.jpg"
)
SOURCE_MEDIA_RECORD_PATH = ROOT / f"content/media-assets/{MEDIA_ID}.md"
MEDIA_RECORD_PATH = ROOT / f"database/records/media/{MEDIA_ID}.md"
FALLBACK_REPORT_PATH = ROOT / "migration/reports/content-media-format-fallbacks.json"
UNRESOLVED_REPORT_PATH = ROOT / "migration/reports/content-media-unresolved-assets.json"
EXPECTED_SOURCE_BLOB_SHA = "39615e1b28d884fc368266e50b795df0dd431b3d"
EXPECTED_SOURCE_SIZE = 14774
EXPECTED_DIMENSIONS = (500, 889)
PINNED_PILLOW_VERSION = "13.0.0"
JPEG_QUALITY = 92
JPEG_SUBSAMPLING = 0
JPEG_OPTIMIZE = False
JPEG_PROGRESSIVE = False
JPEG_DPI = (72, 72)
JPEG_MATTE = (255, 255, 255)


class DerivativeError(ValueError):
    """Raised when the source or generated derivative violates the pinned contract."""


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encoder_metadata() -> dict[str, Any]:
    if PILLOW_VERSION != PINNED_PILLOW_VERSION:
        raise DerivativeError(
            f"Pillow version drift: expected {PINNED_PILLOW_VERSION}, found {PILLOW_VERSION}"
        )
    jpeg_codec = features.version_codec("jpg")
    if not jpeg_codec:
        raise DerivativeError("Pillow does not expose a JPEG codec version")
    return {
        "name": "Pillow",
        "version": PILLOW_VERSION,
        "jpeg_codec_version": jpeg_codec,
        "format": "JPEG",
        "quality": JPEG_QUALITY,
        "subsampling": JPEG_SUBSAMPLING,
        "optimize": JPEG_OPTIMIZE,
        "progressive": JPEG_PROGRESSIVE,
        "dpi": list(JPEG_DPI),
        "metadata": "EXIF and ICC profile stripped",
        "alpha_matte": "#ffffff",
        "resize": "none",
    }


def encode_jpeg(source_bytes: bytes, expected_dimensions: tuple[int, int]) -> bytes:
    """Encode one source image with pinned, metadata-free JPEG parameters."""
    if PILLOW_VERSION != PINNED_PILLOW_VERSION:
        raise DerivativeError(
            f"Pillow version drift: expected {PINNED_PILLOW_VERSION}, found {PILLOW_VERSION}"
        )
    try:
        with Image.open(BytesIO(source_bytes)) as opened:
            if getattr(opened, "n_frames", 1) != 1:
                raise DerivativeError("animated source media cannot be converted as a single JPEG")
            opened.load()
            image = ImageOps.exif_transpose(opened)
            if image.size != expected_dimensions:
                raise DerivativeError(
                    f"source dimensions {image.size} do not match {expected_dimensions}"
                )
            if "A" in image.getbands() or "transparency" in image.info:
                rgba = image.convert("RGBA")
                background = Image.new("RGBA", rgba.size, JPEG_MATTE + (255,))
                image = Image.alpha_composite(background, rgba).convert("RGB")
            else:
                image = image.convert("RGB")
            output = BytesIO()
            image.save(
                output,
                format="JPEG",
                quality=JPEG_QUALITY,
                subsampling=JPEG_SUBSAMPLING,
                optimize=JPEG_OPTIMIZE,
                progressive=JPEG_PROGRESSIVE,
                dpi=JPEG_DPI,
                exif=b"",
                icc_profile=None,
            )
            result = output.getvalue()
    except DerivativeError:
        raise
    except Exception as exc:
        raise DerivativeError(f"cannot decode or encode source image: {exc}") from exc

    try:
        with Image.open(BytesIO(result)) as generated:
            generated.load()
            if generated.format != "JPEG" or generated.size != expected_dimensions:
                raise DerivativeError(
                    f"generated derivative is {generated.format} {generated.size}, "
                    f"expected JPEG {expected_dimensions}"
                )
    except DerivativeError:
        raise
    except Exception as exc:
        raise DerivativeError(f"generated JPEG cannot be reopened: {exc}") from exc
    return result


def read_frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise DerivativeError(f"media record has no YAML frontmatter: {path}")
    try:
        frontmatter, remainder = text[4:].split("\n---", 1)
    except ValueError as exc:
        raise DerivativeError(f"media record frontmatter is not closed: {path}") from exc
    body = remainder[4:] if remainder.startswith("\n---") else remainder
    record = yaml.safe_load(frontmatter)
    if not isinstance(record, dict):
        raise DerivativeError(f"media record frontmatter must be an object: {path}")
    return record, body


def write_frontmatter(path: Path, record: dict[str, Any], body: str) -> None:
    rendered = yaml.safe_dump(record, sort_keys=False, allow_unicode=True, width=120)
    text = "---\n" + rendered + "---\n" + body.lstrip("\n")
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def generated_metadata(source_bytes: bytes, output_bytes: bytes) -> dict[str, Any]:
    return {
        "asset_path": GENERATED_ASSET_PATH,
        "mime_type": "image/jpeg",
        "byte_size": len(output_bytes),
        "sha256": sha256(output_bytes),
        "git_blob_sha1": git_blob_sha(output_bytes),
        "width": EXPECTED_DIMENSIONS[0],
        "height": EXPECTED_DIMENSIONS[1],
        "source_asset_path": SOURCE_ASSET_PATH,
        "source_sha256": sha256(source_bytes),
        "source_git_blob_sha1": git_blob_sha(source_bytes),
        "source_size_bytes": len(source_bytes),
        "encoder": encoder_metadata(),
        "browser_coverage": "all_browsers",
        "disposition": "generated_jpeg_derivative",
    }


def update_fallback_report(root: Path, metadata: dict[str, Any]) -> None:
    path = root / FALLBACK_REPORT_PATH.relative_to(ROOT)
    report = json.loads(path.read_text(encoding="utf-8"))
    options = report.setdefault("fallbacks", [])
    options = [
        item for item in options
        if not (
            item.get("missing_source_path") == MISSING_SOURCE_PATH
            and item.get("disposition") == "generated_jpeg_derivative"
        )
    ]
    options.append({
        "missing_source_path": MISSING_SOURCE_PATH,
        "media_id": MEDIA_ID,
        "rendition": RENDITION,
        "occurrences": 14,
        "fallback_source_path": SOURCE_REPO_PATH,
        "fallback_destination_path": GENERATED_ASSET_PATH,
        "source_blob_sha": metadata["source_git_blob_sha1"],
        "destination_blob_sha": metadata["git_blob_sha1"],
        "source_sha256": metadata["source_sha256"],
        "destination_sha256": metadata["sha256"],
        "source_size_bytes": metadata["source_size_bytes"],
        "size_bytes": metadata["byte_size"],
        "mime_type": "image/jpeg",
        "width": metadata["width"],
        "height": metadata["height"],
        "browser_coverage": "all_browsers",
        "disposition": "generated_jpeg_derivative",
        "generated": True,
        "encoder": metadata["encoder"],
    })
    report["fallbacks"] = options
    report["method"] = (
        "A source-backed alternate rendition is accepted only when it has the same media UUID, "
        "exact rendition directory, basename stem, and matching source/destination Git blob SHA. "
        "A generated derivative is separately identified, generated from the pinned source WebP "
        "with the recorded Pillow/JPEG parameters, and verified by source/destination hashes and "
        "exact dimensions. The missing original path is never represented as recovered."
    )
    summary = report.setdefault("summary", {})
    summary.update({
        "missing_exact_paths": 3,
        "affected_url_occurrences": 30,
        "verified_same_identity_alternate_renditions": 3,
        "fully_covered_by_jpeg_fallback": 3,
        "webp_only_fallbacks": 0,
        "generated_jpeg_derivatives": 1,
        "fallback_options": 4,
        "exact_missing_paths_recovered": 0,
    })
    investigation = report.setdefault("source_tree_investigation", {})
    for item in investigation.get("items", []):
        if item.get("source_repo_path") == MISSING_SOURCE_PATH:
            item["generated_derivative"] = {
                "path": GENERATED_ASSET_PATH,
                "source_path": SOURCE_REPO_PATH,
                "source_blob_sha": metadata["source_git_blob_sha1"],
                "destination_blob_sha": metadata["git_blob_sha1"],
                "source_sha256": metadata["source_sha256"],
                "destination_sha256": metadata["sha256"],
                "mime_type": "image/jpeg",
                "width": metadata["width"],
                "height": metadata["height"],
                "browser_coverage": "all_browsers",
                "disposition": "generated_jpeg_derivative",
                "encoder": metadata["encoder"],
            }
    write_json(path, report)


def update_unresolved_report(root: Path, metadata: dict[str, Any]) -> None:
    path = root / UNRESOLVED_REPORT_PATH.relative_to(ROOT)
    report = json.loads(path.read_text(encoding="utf-8"))
    for item in report.get("unresolved", []):
        if item.get("source_repo_path") != MISSING_SOURCE_PATH:
            continue
        item["resolution_status"] = "resolved_with_generated_jpeg_and_webp_fallbacks"
        item["fallback_source_path"] = SOURCE_REPO_PATH
        item["fallback_destination_path"] = GENERATED_ASSET_PATH
        item["fallback_source_blob_sha"] = metadata["source_git_blob_sha1"]
        item["fallback_destination_blob_sha"] = metadata["git_blob_sha1"]
        item["fallback_size_bytes"] = metadata["byte_size"]
        item["fallback_browser_coverage"] = "all_browsers"
        item["fallback_disposition"] = "generated_jpeg_derivative"
        item["fallback_sha256"] = metadata["sha256"]
        item["generated_derivative"] = metadata
        item["webp_fallback"] = {
            "source_path": SOURCE_REPO_PATH,
            "destination_path": SOURCE_ASSET_PATH,
            "blob_sha": metadata["source_git_blob_sha1"],
            "size_bytes": metadata["source_size_bytes"],
            "browser_coverage": "webp_capable_browsers_only",
            "disposition": "same_identity_webp_only_fallback",
        }
    summary = report.setdefault("summary", {})
    summary.update({
        "jpeg_fallbacks": 3,
        "jpeg_fallback_occurrences": 30,
        "webp_only_fallbacks": 0,
        "webp_only_fallback_occurrences": 0,
        "generated_jpeg_derivatives": 1,
        "exact_missing_paths_recovered": 0,
    })
    write_json(path, report)


def update_source_media_record(root: Path, metadata: dict[str, Any]) -> None:
    path = root / SOURCE_MEDIA_RECORD_PATH.relative_to(ROOT)
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise DerivativeError(f"source media record has no JSON frontmatter: {path}")
    try:
        frontmatter, body = text[4:].split("\n---", 1)
        record = json.loads(frontmatter)
    except (ValueError, json.JSONDecodeError) as exc:
        raise DerivativeError(f"source media record frontmatter is invalid: {path}") from exc
    if not isinstance(record, dict) or record.get("id") != f"media_asset:{MEDIA_ID}":
        raise DerivativeError(f"source media record identity mismatch: {path}")
    variants = record.setdefault("variants", [])
    variant = {
        "rendition": "500x889-generated-jpeg-fallback",
        "asset_path": GENERATED_ASSET_PATH,
        "mime_type": "image/jpeg",
        "byte_size": metadata["byte_size"],
        "sha256": metadata["sha256"],
        "git_blob_sha1": metadata["git_blob_sha1"],
        "width": metadata["width"],
        "height": metadata["height"],
    }
    variants[:] = [
        item for item in variants
        if item.get("rendition") != "500x889-generated-jpeg-fallback"
    ]
    variants.append(variant)
    legacy = record.setdefault("legacy", {})
    missing = legacy.setdefault("missing_exact_variants", [])
    for item in missing:
        if item.get("source_path") == MISSING_SOURCE_PATH:
            item["generated_fallback"] = metadata
            item["resolution_status"] = "resolved_with_generated_jpeg_and_webp_fallbacks"
    rendered = "---\n" + json.dumps(record, ensure_ascii=False, indent=2) + "\n---\n" + body.lstrip("\n")
    path.write_text(rendered, encoding="utf-8")


def update_media_record(root: Path, metadata: dict[str, Any]) -> None:
    path = root / MEDIA_RECORD_PATH.relative_to(ROOT)
    record, body = read_frontmatter(path)
    variants = record.setdefault("variants", [])
    variant = {
        "rendition": "500x889-generated-jpeg-fallback",
        "asset_path": GENERATED_ASSET_PATH,
        "mime_type": "image/jpeg",
        "byte_size": metadata["byte_size"],
        "sha256": metadata["sha256"],
        "git_blob_sha1": metadata["git_blob_sha1"],
        "width": metadata["width"],
        "height": metadata["height"],
    }
    variants[:] = [
        item for item in variants
        if item.get("rendition") != "500x889-generated-jpeg-fallback"
    ]
    variants.append(variant)
    legacy = record.setdefault("legacy", {})
    missing = legacy.setdefault("missing_exact_variants", [])
    for item in missing:
        if item.get("source_path") == MISSING_SOURCE_PATH:
            item["generated_fallback"] = metadata
            item["resolution_status"] = "resolved_with_generated_jpeg_and_webp_fallbacks"
    write_frontmatter(path, record, body)


def generate(root: Path = ROOT, *, write: bool = True) -> dict[str, Any]:
    source_path = root / SOURCE_ASSET_PATH
    if not source_path.is_file():
        raise DerivativeError(f"pinned source WebP is missing: {SOURCE_ASSET_PATH}")
    source_bytes = source_path.read_bytes()
    actual_source_blob = git_blob_sha(source_bytes)
    if actual_source_blob != EXPECTED_SOURCE_BLOB_SHA:
        raise DerivativeError(
            f"pinned source WebP Git blob SHA mismatch: {actual_source_blob} != {EXPECTED_SOURCE_BLOB_SHA}"
        )
    if len(source_bytes) != EXPECTED_SOURCE_SIZE:
        raise DerivativeError(
            f"pinned source WebP size mismatch: {len(source_bytes)} != {EXPECTED_SOURCE_SIZE}"
        )
    output_bytes = encode_jpeg(source_bytes, EXPECTED_DIMENSIONS)
    metadata = generated_metadata(source_bytes, output_bytes)
    destination = root / GENERATED_ASSET_PATH
    if write:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(output_bytes)
        update_fallback_report(root, metadata)
        update_unresolved_report(root, metadata)
        update_source_media_record(root, metadata)
        update_media_record(root, metadata)
    else:
        if not destination.is_file() or destination.read_bytes() != output_bytes:
            raise DerivativeError(f"generated JPEG is missing or not deterministic: {GENERATED_ASSET_PATH}")
    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="generate the derivative and update provenance")
    mode.add_argument("--check", action="store_true", help="verify the committed derivative is reproducible")
    args = parser.parse_args()
    metadata = generate(write=args.write)
    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
