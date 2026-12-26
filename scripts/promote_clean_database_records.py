#!/usr/bin/env python3
"""Promote validated migration records into the clean YAML-first database."""

from __future__ import annotations

import argparse
import copy
import difflib
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import phdnews_content as content  # noqa: E402
from scripts import media_asset_manifest  # noqa: E402
from scripts.convert_article_html_to_markdown import neutralize_unmapped_remote_images  # noqa: E402
from scripts.convert_taxonomy_html_descriptions import (  # noqa: E402
    SOURCE_BUILD_COMMIT,
    SOURCE_COMMIT,
    SOURCE_REPOSITORY,
    canonical_taxonomy_id,
)

REPORT_RELATIVE = Path("migration/reconciliation/clean-database-promotion.json")
SAFE_SUFFIX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SEO_RSS_SETTING_KEYS = frozenset({
    "siteUrl", "siteName", "siteImage", "twitterSite", "instagram", "domain",
    "rssOutput", "newsRssOutput", "topicsRssOutput", "repliesRssOutput", "maxRssItems",
})


class PromotionError(ValueError):
    pass


def source_files(root: Path) -> dict[str, list[Path]]:
    taxonomy = sorted(
        list((root / "content/taxonomies/tags").glob("*.md"))
        + list((root / "content/taxonomies/categories").glob("*.md"))
    )
    staged = root / "migration/intermediate/markdown-converted"
    site_settings = []
    for path in sorted((root / "content/site-settings").glob("*.md")):
        if not path.read_text(encoding="utf-8").startswith("---\n"):
            continue
        record, _body = content.parse_document(path)
        if record.get("type") == "site_setting" and record.get("key") in SEO_RSS_SETTING_KEYS:
            site_settings.append(path)
    return {
        "taxonomy": taxonomy,
        "taxonomy_descriptions": sorted(
            list((staged / "taxonomies/tags").glob("*.md"))
            + list((staged / "taxonomies/categories").glob("*.md"))
        ),
        "articles": sorted((staged / "articles").glob("*.md")),
        "authors": sorted((staged / "authors").glob("*.md")),
        "media_assets": sorted((root / "content/media-assets").glob("*.md")),
        "site_settings": site_settings,
    }


def taxonomy_record(source: dict, canonical_id: str, id_map: dict[str, str]) -> dict:
    kind = source.get("type")
    if kind not in {"tag", "category"} or not isinstance(source.get("name"), str) or not source["name"].strip():
        raise PromotionError(f"invalid source taxonomy identity: {source.get('id')!r}")
    record = {
        "id": canonical_id,
        "type": kind,
        "schema_version": 1,
        "locale": source.get("locale") or "fa-IR",
        "name": source["name"],
    }
    for field in ("slug", "uri_locator", "aliases", "position", "source_ids", "identifiers", "provenance"):
        if field in source and source[field] is not None:
            record[field] = source[field]
    if source.get("parent_ids") is not None:
        mapped = []
        for parent_id in source["parent_ids"]:
            if parent_id not in id_map:
                raise PromotionError(f"unmapped taxonomy parent {parent_id!r} for {canonical_id}")
            mapped.append(id_map[parent_id])
        record["parent_ids"] = mapped
    source_seo = source.get("seo") or {}
    seo = {
        key: source_seo[key]
        for key in ("title", "meta_description", "canonical_url")
        if key in source_seo and source_seo[key] not in (None, "")
    }
    if seo:
        record["seo"] = seo
    if not isinstance(record.get("provenance"), dict):
        raise PromotionError(f"taxonomy record lacks provenance: {canonical_id}")
    return record


def canonical_path(root: Path, identity: str) -> Path:
    kind, separator, suffix = identity.partition(":")
    if not separator or not SAFE_SUFFIX.fullmatch(suffix):
        raise PromotionError(f"unsafe canonical record ID: {identity!r}")
    folders = {
        "article": "articles",
        "author": "authors",
        "media_asset": "media",
        "tag": "taxonomy/tags",
        "category": "taxonomy/categories",
        "site_setting": "site-settings",
    }
    if kind not in folders:
        raise PromotionError(f"unsupported core record type: {kind}")
    return root / "database/records" / folders[kind] / f"{suffix}.md"


def digest_inputs(root: Path, paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(set(paths)):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _is_value_subset(previous, current) -> bool:
    if isinstance(previous, dict):
        return isinstance(current, dict) and all(
            key in current and _is_value_subset(value, current[key])
            for key, value in previous.items()
        )
    return previous == current


def safe_article_seo_enrichment(previous: dict, current: dict) -> bool:
    if previous.get("type") != "article" or current.get("type") != "article":
        return False
    old = copy.deepcopy(previous)
    new = copy.deepcopy(current)
    old_seo = old.pop("seo", {}) or {}
    new_seo = new.pop("seo", {}) or {}
    if not old_seo or not new_seo or not _is_value_subset(old_seo, new_seo):
        return False

    old_provenance = old.get("provenance", {}) or {}
    new_provenance = new.get("provenance", {}) or {}
    if (
        old_provenance.get("mapping_rule_version") != "article-canonicalization/1"
        or new_provenance.get("mapping_rule_version") != "article-canonicalization/2"
        or old_provenance.get("extractor_version") != "article-html-to-markdown/0.1.0"
        or new_provenance.get("extractor_version") != "article-html-to-markdown/0.2.0"
    ):
        return False
    old_provenance.pop("mapping_rule_version", None)
    new_provenance.pop("mapping_rule_version", None)
    old_provenance.pop("extractor_version", None)
    new_provenance.pop("extractor_version", None)

    old_migration = ((old.get("extensions") or {}).get("migration") or {})
    new_migration = ((new.get("extensions") or {}).get("migration") or {})
    if not (
        old_migration.get("raw_schema_org_graph_excluded") is True
        and new_migration.get("raw_schema_org_graph_excluded") is False
        and new_migration.get("raw_schema_org_graph_promoted_to_seo") is True
    ):
        return False
    old_migration.pop("raw_schema_org_graph_excluded", None)
    new_migration.pop("raw_schema_org_graph_excluded", None)
    new_migration.pop("raw_schema_org_graph_promoted_to_seo", None)
    return old == new


def safe_article_converter_version_update(previous: dict, current: dict) -> bool:
    """Allow only the explicit article converter patch-version transition."""
    if previous.get("type") != "article" or current.get("type") != "article":
        return False
    old = copy.deepcopy(previous)
    new = copy.deepcopy(current)
    old_provenance = old.get("provenance", {}) or {}
    new_provenance = new.get("provenance", {}) or {}
    if (
        old_provenance.get("mapping_rule_version") != "article-canonicalization/2"
        or new_provenance.get("mapping_rule_version") != "article-canonicalization/2"
        or old_provenance.get("extractor_version") != "article-html-to-markdown/0.2.1"
        or new_provenance.get("extractor_version") != "article-html-to-markdown/0.2.2"
    ):
        return False
    old_provenance.pop("extractor_version", None)
    new_provenance.pop("extractor_version", None)
    return old == new


def _markdown_code_ranges(text: str) -> list[tuple[int, int]]:
    """Return fenced and inline Markdown code spans so normalization cannot alter them."""
    ranges = []
    offset = 0
    fence = None
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^[ \t]*(\x60{3,}|~{3,})", line)
        if fence is None and marker:
            fence = (marker.group(1)[0], len(marker.group(1)), offset)
        elif fence is not None and marker:
            char, length, start = fence
            candidate = marker.group(1)
            if candidate[0] == char and len(candidate) >= length:
                ranges.append((start, offset + len(line)))
                fence = None
        offset += len(line)
    if fence is not None:
        ranges.append((fence[2], len(text)))
    for match in re.finditer(r"(?<!\x60)(\x60+)(?!\x60)([^\x60\n]*?)\1(?!\x60)", text):
        if not any(start <= match.start() < end for start, end in ranges):
            ranges.append((match.start(), match.end()))
    offset = 0
    for line in text.splitlines(keepends=True):
        if line.startswith("    ") or line.startswith("\t"):
            ranges.append((offset, offset + len(line)))
        offset += len(line)
    return ranges


def _trim_markdown_link_labels(markdown: str) -> str:
    """Trim HTML-derived Markdown link-label boundary spaces/tabs outside code."""
    pattern = re.compile(r"(?<![!\\])\[([^\]\n]*)\]\(([^)\n]*)\)")
    code_ranges = _markdown_code_ranges(markdown)
    for match in reversed(list(pattern.finditer(markdown))):
        if any(start < match.end() and match.start() < end for start, end in code_ranges):
            continue
        label = match.group(1)
        trimmed = label.strip(" \t")
        if trimmed != label:
            markdown = markdown[:match.start(1)] + trimmed + markdown[match.end(1):]
    return markdown


_EMPTY_STRONG_SENTINEL = "\x00phdnews-empty-strong\x00"


def _collapse_nested_strong_markup(markdown: str) -> str:
    """Collapse the legacy nested-strong form emitted as four adjacent delimiters."""
    pattern = re.compile(r"\*\*([^*\n]*?)\*\*([^*\n]*?)\*\*\*\*")
    code_ranges = _markdown_code_ranges(markdown)
    for match in reversed(list(pattern.finditer(markdown))):
        if any(start < match.end() and match.start() < end for start, end in code_ranges):
            continue
        prefix = match.group(1)
        if prefix and not prefix.endswith((" ", "\t")):
            continue
        markdown = markdown[:match.start()] + "**" + match.group(1) + match.group(2) + "**" + markdown[match.end():]
    return markdown


def _strong_boundary_skeleton(markdown: str):
    """Return a boundary-insensitive skeleton and separator-preservation profile."""
    markdown = _trim_markdown_link_labels(markdown)
    code_ranges = _markdown_code_ranges(markdown)
    delimiters = []
    for match in re.finditer(r"\*\*", markdown):
        if any(start <= match.start() < end for start, end in code_ranges):
            continue
        backslashes = 0
        cursor = match.start() - 1
        while cursor >= 0 and markdown[cursor] == "\\":
            backslashes += 1
            cursor -= 1
        if backslashes % 2:
            continue
        delimiters.append((match.start(), match.end()))
    if len(delimiters) % 2:
        return None
    if not delimiters:
        return markdown, []

    pieces = []
    profiles = []
    cursor = 0
    for index in range(0, len(delimiters), 2):
        open_start, open_end = delimiters[index]
        close_start, close_end = delimiters[index + 1]
        if any(start < close_end and open_start < end for start, end in code_ranges):
            return None
        inner = markdown[open_end:close_start]
        leading_match = re.match(r"[ \t]*", inner)
        trailing_match = re.search(r"[ \t]*$", inner)
        leading = leading_match.group(0) if leading_match else ""
        trailing = trailing_match.group(0) if trailing_match else ""
        core_end = len(inner) - len(trailing) if trailing else len(inner)
        core = inner[len(leading):core_end]
        before_match = re.search(r"[ \t]*$", markdown[:open_start])
        after_match = re.match(r"[ \t]*", markdown[close_end:])
        before = before_match.group(0) if before_match else ""
        after = after_match.group(0) if after_match else ""

        segment = markdown[cursor:open_start]
        pieces.append(segment.rstrip(" \t") if index == 0 else segment.strip(" \t"))
        if core.strip(" \t"):
            pieces.append("**" + core + "**")
            profiles.append((core, before, after))
            cursor = close_end
        else:
            boundary_whitespace = before + inner + after
            pieces.append(boundary_whitespace if boundary_whitespace else _EMPTY_STRONG_SENTINEL)
            cursor = close_end + len(after)

    pieces.append(markdown[cursor:].lstrip(" \t"))
    return "".join(pieces), profiles


def _empty_strong_only_difference(previous: str, current: str) -> bool:
    matcher = difflib.SequenceMatcher(a=previous, b=current, autojunk=False)
    for operation, start, stop, new_start, new_stop in matcher.get_opcodes():
        if operation == "equal":
            continue
        old_part = previous[start:stop]
        new_part = current[new_start:new_stop]
        if old_part == _EMPTY_STRONG_SENTINEL and new_part in {"", " "}:
            continue
        if new_part == _EMPTY_STRONG_SENTINEL and old_part in {"", " "}:
            continue
        return False
    return True


def safe_markdown_emphasis_normalization(previous: str, current: str) -> bool:
    """Allow only strong-boundary whitespace restoration/relocation and link-label trimming."""
    if not isinstance(previous, str) or not isinstance(current, str):
        return False
    old = _strong_boundary_skeleton(_collapse_nested_strong_markup(previous))
    new = _strong_boundary_skeleton(_collapse_nested_strong_markup(current))
    if old is None or new is None:
        return False
    old_skeleton, old_profiles = old
    new_skeleton, new_profiles = new
    if not _empty_strong_only_difference(old_skeleton, new_skeleton):
        return False
    if len(old_profiles) != len(new_profiles):
        return False
    for (old_core, old_before, old_after), (new_core, new_before, new_after) in zip(old_profiles, new_profiles):
        if old_core != new_core:
            return False
        if new_before.count(" ") < old_before.count(" ") or new_before.count("\t") < old_before.count("\t"):
            return False
        if new_after.count(" ") < old_after.count(" ") or new_after.count("\t") < old_after.count("\t"):
            return False
    return True




def safe_media_derivative_enrichment(previous: dict, current: dict) -> bool:
    # This compares migration-staging v1 shapes; canonical v2 records are restored
    # from the noncanonical build-input/provenance manifest before this function runs.
    """Allow only one provenance-verified additive JPEG derivative for a missing rendition."""
    if previous.get("type") != "media_asset" or current.get("type") != "media_asset":
        return False
    if previous.get("id") != current.get("id"):
        return False
    identity = str(previous.get("id", ""))
    media_id = identity.split(":", 1)[1] if identity.startswith("media_asset:") else identity
    if not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", media_id):
        return False

    old = copy.deepcopy(previous)
    new = copy.deepcopy(current)
    old_variants = old.pop("variants", []) or []
    new_variants = new.pop("variants", []) or []
    old_legacy = old.pop("legacy", {}) or {}
    new_legacy = new.pop("legacy", {}) or {}
    if old != new or not isinstance(old_variants, list) or not isinstance(new_variants, list):
        return False
    if len(new_variants) != len(old_variants) + 1:
        return False
    if any(variant not in new_variants for variant in old_variants):
        return False
    added = [variant for variant in new_variants if variant not in old_variants]
    if len(added) != 1 or not isinstance(added[0], dict):
        return False
    variant = added[0]

    old_missing = old_legacy.get("missing_exact_variants")
    new_missing = new_legacy.get("missing_exact_variants")
    if not isinstance(old_missing, list) or not isinstance(new_missing, list) or len(old_missing) != len(new_missing):
        return False
    changed = []
    for before, after in zip(old_missing, new_missing):
        if not isinstance(before, dict) or not isinstance(after, dict):
            return False
        if before == after:
            continue
        if any(after.get(key) != value for key, value in before.items()):
            return False
        if set(after) - set(before) != {"generated_fallback", "resolution_status"}:
            return False
        if after.get("resolution_status") != "resolved_with_generated_jpeg_and_webp_fallbacks":
            return False
        changed.append((before, after))
    if len(changed) != 1:
        return False
    before, after = changed[0]
    source_path = before.get("source_path", "")
    prefix = f"docs/i/{media_id}/500x889/"
    if not isinstance(source_path, str) or not source_path.startswith(prefix) or not source_path.endswith(".jpg"):
        return False
    stem = Path(source_path).stem
    expected_webp = prefix + stem + ".webp"
    expected_asset = (
        f"migration/assets/generated/content-media-fallbacks/{media_id}/"
        f"500x889/{stem}.jpg"
    )
    if before.get("fallback_source_path") != expected_webp:
        return False
    if variant.get("rendition") != "500x889-generated-jpeg-fallback":
        return False
    if variant.get("asset_path") != expected_asset or variant.get("mime_type") != "image/jpeg":
        return False
    if variant.get("width") != 500 or variant.get("height") != 889:
        return False
    if not isinstance(variant.get("byte_size"), int) or variant["byte_size"] <= 0:
        return False
    if not re.fullmatch(r"[0-9a-f]{64}", str(variant.get("sha256", ""))):
        return False
    if not re.fullmatch(r"[0-9a-f]{40}", str(variant.get("git_blob_sha1", ""))):
        return False

    generated = after.get("generated_fallback")
    if not isinstance(generated, dict):
        return False
    if (
        generated.get("asset_path") != expected_asset
        or generated.get("mime_type") != "image/jpeg"
        or generated.get("byte_size") != variant.get("byte_size")
        or generated.get("sha256") != variant.get("sha256")
        or generated.get("git_blob_sha1") != variant.get("git_blob_sha1")
        or generated.get("width") != 500
        or generated.get("height") != 889
        or generated.get("source_asset_path") != f"migration/assets/legacy/phdnews-m/{expected_webp}"
        or generated.get("browser_coverage") != "all_browsers"
        or generated.get("disposition") != "generated_jpeg_derivative"
        or generated.get("encoder", {}).get("version") != "13.0.0"
    ):
        return False
    if not re.fullmatch(r"[0-9a-f]{40}", str(generated.get("source_git_blob_sha1", ""))):
        return False
    if not re.fullmatch(r"[0-9a-f]{64}", str(generated.get("source_sha256", ""))):
        return False
    if not isinstance(generated.get("source_size_bytes"), int) or generated["source_size_bytes"] <= 0:
        return False

    old_legacy_without_missing = copy.deepcopy(old_legacy)
    new_legacy_without_missing = copy.deepcopy(new_legacy)
    old_legacy_without_missing.pop("missing_exact_variants", None)
    new_legacy_without_missing.pop("missing_exact_variants", None)
    return old_legacy_without_missing == new_legacy_without_missing


def build_plan(root: Path) -> tuple[dict, dict[Path, str], dict[str, int]]:
    files = source_files(root)
    if not files["taxonomy"] or not files["articles"] or not files["authors"] or not files["media_assets"]:
        raise PromotionError("one or more pinned migration input directories are empty")

    taxonomy_sources = []
    id_map: dict[str, str] = {}
    canonical_taxonomy_ids: set[str] = set()
    for path in files["taxonomy"]:
        source, _body = content.parse_document(path)
        old_id = source.get("id")
        uri = source.get("uri_locator")
        if not isinstance(old_id, str) or not uri:
            raise PromotionError(f"source taxonomy record lacks stable ID or uri_locator: {path}")
        term_type = "hashtag" if source.get("type") == "tag" else source.get("type")
        new_id = canonical_taxonomy_id({"term_type": term_type, "term_uri": uri})
        if old_id in id_map and id_map[old_id] != new_id:
            raise PromotionError(f"source taxonomy ID maps to multiple canonical IDs: {old_id}")
        if new_id in canonical_taxonomy_ids:
            raise PromotionError(f"duplicate canonical taxonomy identity: {new_id}")
        id_map[old_id] = new_id
        canonical_taxonomy_ids.add(new_id)
        taxonomy_sources.append((path, source, new_id))

    staged_descriptions: dict[str, str] = {}
    for path in files["taxonomy_descriptions"]:
        kind = "tag" if path.parent.name == "tags" else "category"
        identity = f"{kind}:{path.stem}"
        if identity not in canonical_taxonomy_ids:
            raise PromotionError(f"staged taxonomy description has no source record: {path}")
        if identity in staged_descriptions:
            raise PromotionError(f"duplicate staged taxonomy description: {identity}")
        staged_descriptions[identity] = path.read_text(encoding="utf-8").strip() + "\n"

    existing, load_errors = content.load_dataset()
    if load_errors:
        raise PromotionError("existing canonical dataset is invalid:\n" + "\n".join(load_errors[:30]))
    media_manifest = media_asset_manifest.load_media_manifest(root)

    planned = dict(existing)
    outputs: dict[Path, str] = {}
    actions = Counter()
    imported_ids: set[str] = set()

    def register(record: dict, body: str, action: str, source_path: Path) -> None:
        identity = record.get("id")
        if not isinstance(identity, str) or identity in imported_ids:
            raise PromotionError(f"duplicate imported record identity: {identity!r}")
        imported_ids.add(identity)
        if record.get("type") == "article":
            body = neutralize_unmapped_remote_images(body)
        target = canonical_path(root, identity)
        prior = planned.get(identity)
        if prior:
            prior_record, prior_path, prior_body = prior
            if prior_path != target:
                raise PromotionError(f"canonical path collision for {identity}: {prior_path} != {target}")
            comparable_prior = prior_record
            if prior_record.get("type") == "media_asset" and prior_record.get("schema_version") == 2:
                manifest_entry = (media_manifest.get("assets") or {}).get(identity)
                if not manifest_entry:
                    raise PromotionError(f"media build-input manifest entry is missing for {identity}")
                comparable_prior = media_asset_manifest.restore_v1_media_record(prior_record, manifest_entry)
            record_equal = comparable_prior == record
            seo_enrichment = safe_article_seo_enrichment(comparable_prior, record)
            converter_version_update = safe_article_converter_version_update(comparable_prior, record)
            media_enrichment = safe_media_derivative_enrichment(comparable_prior, record)
            if not record_equal and not seo_enrichment and not converter_version_update and not media_enrichment:
                if prior_record.get("type") == "media_asset" and record.get("type") == "media_asset":
                    print("media derivative promotion diagnostic: " + json.dumps({
                        "prior_id": prior_record.get("id"),
                        "current_id": record.get("id"),
                        "prior_type": prior_record.get("type"),
                        "current_type": record.get("type"),
                        "prior_variant_count": len(comparable_prior.get("variants") or []),
                        "current_variant_count": len(record.get("variants") or []),
                        "prior_variants": comparable_prior.get("variants"),
                        "current_variants": record.get("variants"),
                        "prior_missing_exact_variants": (comparable_prior.get("legacy") or {}).get("missing_exact_variants"),
                        "current_missing_exact_variants": (record.get("legacy") or {}).get("missing_exact_variants"),
                    }, ensure_ascii=False, sort_keys=True))
                changed_fields = sorted(
                    key for key in set(comparable_prior) | set(record)
                    if comparable_prior.get(key) != record.get(key)
                )
                raise PromotionError(
                    f"refusing to overwrite existing canonical record {identity} "
                    f"from {source_path}; changed fields: {changed_fields}"
                )
            normalized_prior_body = (
                neutralize_unmapped_remote_images(prior_body)
                if record.get("type") == "article" else prior_body
            )
            body_equal = prior_body == body
            body_normalization = normalized_prior_body == body
            if not body_normalization:
                body_normalization = safe_markdown_emphasis_normalization(prior_body, body)
            if not body_equal and not body_normalization:
                body_diff = list(difflib.unified_diff(
                    prior_body.splitlines(),
                    body.splitlines(),
                    fromfile="canonical",
                    tofile="staged",
                    lineterm="",
                ))
                diagnostic = "\n".join(body_diff[:40])
                raise PromotionError(
                    f"refusing to overwrite existing canonical record {identity} "
                    f"from {source_path}; body difference:\n{diagnostic}"
                )
            if not record_equal or not body_equal:
                planned[identity] = (record, target, body)
                actions["update"] += 1
                outputs[target] = content.serialize_document(record, body)
                return
            actions["unchanged"] += 1
            outputs[target] = target.read_text(encoding="utf-8")
            return
        planned[identity] = (record, target, body)
        actions[action] += 1
        outputs[target] = content.serialize_document(record, body)

    for path, source, identity in taxonomy_sources:
        candidate = taxonomy_record(source, identity, id_map)
        body = staged_descriptions.get(identity, "")
        prior = planned.get(identity)
        if prior:
            prior_record, prior_path, prior_body = prior
            if prior_path != canonical_path(root, identity):
                raise PromotionError(f"canonical path collision for {identity}")
            if body and prior_body.strip() and prior_body != body:
                if not safe_markdown_emphasis_normalization(prior_body, body):
                    raise PromotionError(f"staged taxonomy body conflicts with curated canonical body: {identity}")
                planned[identity] = (prior_record, prior_path, body)
                outputs[prior_path] = content.serialize_document(prior_record, body)
                actions["update"] += 1
            elif body and not prior_body.strip():
                planned[identity] = (prior_record, prior_path, body)
                outputs[prior_path] = content.serialize_document(prior_record, body)
                actions["update"] += 1
            else:
                outputs[prior_path] = prior_path.read_text(encoding="utf-8")
                actions["unchanged"] += 1
            imported_ids.add(identity)
        else:
            register(candidate, body, "create", path)

    staged_suffixes = {f"{'tag' if p.parent.name == 'tags' else 'category'}:{p.stem}" for p in files["taxonomy_descriptions"]}
    if staged_suffixes != set(staged_descriptions):
        raise PromotionError("taxonomy description inventory is inconsistent")

    for family in ("articles", "authors", "media_assets"):
        for path in files[family]:
            record, body = content.parse_document(path)
            expected_kind = {"articles": "article", "authors": "author", "media_assets": "media_asset"}[family]
            if record.get("type") != expected_kind:
                raise PromotionError(f"{path}: expected {expected_kind}, got {record.get('type')!r}")
            register(record, body, "create", path)

    site_setting_keys = set()
    for path in files["site_settings"]:
        record, body = content.parse_document(path)
        if record.get("type") != "site_setting" or record.get("key") not in SEO_RSS_SETTING_KEYS:
            raise PromotionError(f"{path}: unexpected site setting in SEO/RSS promotion")
        if record["key"] in site_setting_keys:
            raise PromotionError(f"duplicate SEO/RSS site setting key: {record['key']}")
        site_setting_keys.add(record["key"])
        register(record, body, "create", path)
    if (root / "content/site-settings").exists() and site_setting_keys != SEO_RSS_SETTING_KEYS:
        missing = sorted(SEO_RSS_SETTING_KEYS - site_setting_keys)
        raise PromotionError(f"SEO/RSS site setting inventory mismatch; missing keys: {missing}")

    schemas, registry = content.load_schema_registry()
    schema_errors, reference_errors, body_errors = [], [], []
    for record, path, body in planned.values():
        kind = record.get("type")
        if kind not in schemas:
            schema_errors.append(f"{path}: unsupported canonical record type {kind!r}")
            continue
        schema_errors.extend(content.validate_record(record, path, schemas, registry))
        reference_errors.extend(content.validate_references(record, planned, path))
        body_errors.extend(content.validate_body_links(body, planned, path))
    errors = schema_errors + reference_errors + body_errors
    if errors:
        raise PromotionError("canonical promotion validation failed:\n" + "\n".join(errors[:100]))

    input_paths = [p for group in files.values() for p in group]
    type_counts = Counter(record.get("type", "unknown") for record, _path, _body in planned.values())
    report = {
        "schema_version": 1,
        "status": "passed",
        "source": {
            "repository": SOURCE_REPOSITORY,
            "source_commit": SOURCE_COMMIT,
            "build_commit": SOURCE_BUILD_COMMIT,
        },
        "input_sha256": digest_inputs(root, input_paths),
        "source_counts": {key: len(value) for key, value in sorted(files.items())},
        "canonical_counts_after": dict(sorted(type_counts.items())),
        "canonical_record_count_after": len(planned),
        "promoted_record_count": len(imported_ids),
        "generated_file_count": len(outputs),
        "validation": {
            "schema_errors": 0,
            "reference_errors": 0,
            "body_link_errors": 0,
            "validated_records": len(planned),
        },
    }
    return report, outputs, dict(sorted(actions.items()))


def atomic_write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(value, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def report_bytes(report: dict) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def apply_plan(report: dict, outputs: dict[Path, str], report_path: Path) -> None:
    for path, value in sorted(outputs.items(), key=lambda item: item[0].as_posix()):
        atomic_write(path, value)
    atomic_write(report_path, report_bytes(report))


def check_plan(report: dict, outputs: dict[Path, str], report_path: Path) -> list[str]:
    errors = []
    for path, expected in sorted(outputs.items(), key=lambda item: item[0].as_posix()):
        if not path.is_file():
            errors.append(f"missing canonical output: {path}")
        elif path.read_text(encoding="utf-8") != expected:
            errors.append(f"canonical output differs from deterministic plan: {path}")
    if not report_path.is_file() or report_path.read_text(encoding="utf-8") != report_bytes(report):
        errors.append(f"promotion report differs from deterministic plan: {report_path}")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="atomically write validated canonical records and report")
    mode.add_argument("--check", action="store_true", help="verify canonical records and report match the deterministic plan")
    parser.add_argument("--report", default=REPORT_RELATIVE.as_posix())
    args = parser.parse_args(argv)
    report_path = Path(args.report)
    if not report_path.is_absolute():
        report_path = ROOT / report_path
    try:
        report, outputs, actions = build_plan(ROOT)
        if args.write:
            apply_plan(report, outputs, report_path)
        elif args.check:
            errors = check_plan(report, outputs, report_path)
            if errors:
                raise PromotionError("\n".join(errors[:100]))
        print(json.dumps({
            "status": report["status"],
            "actions": actions,
            "canonical_record_count_after": report["canonical_record_count_after"],
            "generated_file_count": report["generated_file_count"],
            "report": report_path.relative_to(ROOT).as_posix() if report_path.is_relative_to(ROOT) else str(report_path),
            "mode": "write" if args.write else "check" if args.check else "dry_run",
        }, ensure_ascii=False, indent=2))
        return 0
    except (PromotionError, OSError, content.ContentError) as exc:
        print(f"clean database promotion failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
