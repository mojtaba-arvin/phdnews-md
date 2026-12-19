#!/usr/bin/env python3
"""Promote source-backed advertising creatives and placements into the clean database."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.phdnews_content import (  # noqa: E402
    load_dataset, load_schema_registry, parse_document, serialize_document, validate_record,
)

SOURCE_COMMIT = "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4"
BUILD_COMMIT = "31e75b2f20d89b7b19db34a005246ea83cd8fae3"
RECORDED_AT = "2026-12-19T00:00:00Z"
REPORT_PATH = ROOT / "migration/reconciliation/advertising-promotion-report.json"
CREATIVE_DIR = ROOT / "content/advertising/creatives"
PLACEMENT_DIR = ROOT / "content/advertising/placements"
CANONICAL = ROOT / "database/records/advertising"
RELATIONSHIPS = ROOT / "database/relationships/advertising"


def document(record: dict) -> str:
    return serialize_document(record, "")


def relationship_id(source_id: str, relation: str, target_id: str) -> str:
    key = "\\0".join((source_id, relation, target_id)).encode()
    return "relationship:" + hashlib.sha256(key).hexdigest()[:20]


def provenance(source: dict, source_path: str) -> dict:
    prior = dict(source.get("provenance") or {})
    prior.setdefault("origin", "legacy_migration")
    prior.setdefault("recorded_at", RECORDED_AT)
    prior.setdefault("source_repository", "p1458/phdnews")
    prior.setdefault("source_commit", SOURCE_COMMIT)
    prior.setdefault("source_build_commit", BUILD_COMMIT)
    prior.setdefault("extraction_run", "pinned-build-advertising-extraction")
    prior.setdefault("extractor_version", "phdnews-md-advertising-promoter-v1")
    prior.setdefault("mapping_rule_version", "advertising-source-mapping-v1")
    prior.setdefault("source_path", source_path)
    return prior


def load_staged(path: Path) -> dict:
    record, _ = parse_document(path)
    if not isinstance(record, dict):
        raise ValueError(f"{path}: staged frontmatter is not an object")
    return record


def build():
    staged_creatives = sorted(CREATIVE_DIR.glob("ad-*.md"), key=lambda p: int(p.stem.split("-")[-1]))
    staged_placements = sorted(PLACEMENT_DIR.glob("ap-*.md"), key=lambda p: int(p.stem.split("-")[-1]))
    if len(staged_creatives) != 14 or len(staged_placements) != 38:
        raise ValueError(f"inventory drift: creatives={len(staged_creatives)} placements={len(staged_placements)}")

    files: dict[str, str] = {}
    creatives, placements = {}, {}
    for path in staged_creatives:
        record = load_staged(path)
        if record.get("type") != "creative" or not record.get("id", "").startswith("creative:"):
            raise ValueError(f"{path}: unexpected creative identity/type")
        if record["id"] in creatives:
            raise ValueError(f"duplicate creative identity {record['id']}")
        record["provenance"] = provenance(record, str(path.relative_to(ROOT)))
        target = f"records/advertising/creatives/{record['id'].split(':', 1)[1]}.md"
        files[target] = document(record)
        creatives[record["id"]] = record

    for path in staged_placements:
        record = load_staged(path)
        if record.get("type") != "placement" or not record.get("id", "").startswith("placement:"):
            raise ValueError(f"{path}: unexpected placement identity/type")
        if record["id"] in placements:
            raise ValueError(f"duplicate placement identity {record['id']}")
        record["provenance"] = provenance(record, str(path.relative_to(ROOT)))
        files[f"records/advertising/placements/{record['id'].split(':', 1)[1]}.md"] = document(record)
        placements[record["id"]] = record

    relationships = {}
    for placement in placements.values():
        for position, creative_id in enumerate(placement.get("creative_ids", [])):
            creative = creatives.get(creative_id)
            if creative is None:
                raise ValueError(f"{placement['id']}: unresolved creative {creative_id}")
            rid = relationship_id(placement["id"], "uses_creative", creative_id)
            rel = {
                "id": rid, "type": "relationship", "schema_version": 1,
                "relationship_type": "uses_creative",
                "from": {"id": placement["id"], "type": "placement"},
                "to": {"id": creative_id, "type": "creative"},
                "position": position,
                "relationship_metadata": {
                    "slot_key": placement.get("slot_key"),
                    "source_call_site": (placement.get("legacy") or {}).get("source_call_site"),
                    "source_component": (placement.get("legacy") or {}).get("source_component"),
                },
                "provenance": provenance(
                    placement,
                    (placement.get("provenance") or {}).get("source_path", "content/advertising/placements"),
                ),
            }
            relationships[rid] = rel
            files[f"relationships/advertising/{rid.split(':', 1)[1]}.md"] = document(rel)

    # Validate the combined existing canonical dataset plus all proposed records.
    existing, errors = load_dataset()
    if errors:
        raise ValueError("existing canonical dataset is invalid: " + "; ".join(errors[:20]))
    schemas, registry = load_schema_registry()
    proposed = {}
    for path, raw in files.items():
        record, _ = parse_document_from_text(raw, path)
        if record["id"] in proposed:
            raise ValueError(f"duplicate proposed canonical identity {record['id']}")
        if record["id"] in existing:
            prior, prior_path, prior_body = existing[record["id"]]
            if prior != record or prior_body.strip():
                raise ValueError(f"refusing to overwrite differing canonical identity {record['id']}")
            expected_path = ROOT / "database" / path
            if prior_path != expected_path:
                raise ValueError(f"canonical identity {record['id']} exists at unexpected path {prior_path}")
        schema_errors = validate_record(record, path, schemas, registry)
        if schema_errors:
            raise ValueError("; ".join(schema_errors))
        proposed[record["id"]] = record

    all_records = {identity: value[0] for identity, value in existing.items()}
    all_records.update(proposed)
    for record_id, record in proposed.items():
        if record["type"] == "creative":
            for media_id in record.get("media_ids", []):
                if all_records.get(media_id, {}).get("type") != "media_asset":
                    raise ValueError(f"{record_id}: unresolved media asset {media_id}")
        if record["type"] == "placement":
            for creative_id in record.get("creative_ids", []):
                if all_records.get(creative_id, {}).get("type") != "creative":
                    raise ValueError(f"{record_id}: unresolved creative {creative_id}")
        if record["type"] == "relationship":
            for side in ("from", "to"):
                endpoint = record[side]
                if all_records.get(endpoint["id"], {}).get("type") != endpoint["type"]:
                    raise ValueError(f"{record_id}: unresolved typed endpoint {endpoint}")

    active = sum(item.get("status") == "active" for item in placements.values())
    inactive = len(placements) - active
    call_sites = {
        (item.get("legacy") or {}).get("source_call_site")
        for item in placements.values()
        if (item.get("legacy") or {}).get("source_call_site")
    }
    source_validation = json.loads(
        (ROOT / "migration/reports/navigation-ad-placement-validation.json").read_text(encoding="utf-8")
    ).get("advertising", {})
    staged_report = json.loads(
        (ROOT / "migration/reports/additional-canonical-promotion.json").read_text(encoding="utf-8")
    ).get("advertising", {})
    if (
        staged_report.get("active_component_call_sites") != 29
        or staged_report.get("active_placements") != 33
        or staged_report.get("inactive_placements") != 5
        or not source_validation.get("implementation_source_blobs_match")
        or not source_validation.get("placement_ids_unique")
        or not source_validation.get("placement_ids_contiguous")
        or not source_validation.get("all_placement_components_valid")
    ):
        raise ValueError("pinned advertising source validation or 29/33/5 inventory has drifted")
    report = {
        "schema_version": 1,
        "status": "passed",
        "source_pins": {"source_repository": "p1458/phdnews", "source_commit": SOURCE_COMMIT, "build_commit": BUILD_COMMIT},
        "canonical": {
            "creative_records": len(creatives), "placement_records": len(placements),
            "typed_relationship_records": len(relationships),
            "active_placements": active, "inactive_placements": inactive,
            "active_component_call_sites": staged_report["active_component_call_sites"],
            "unique_placement_source_call_site_locators": len(call_sites),
            "implementation_source_blobs_match": source_validation["implementation_source_blobs_match"],
            "placement_ids_unique": source_validation["placement_ids_unique"],
            "placement_ids_contiguous": source_validation["placement_ids_contiguous"],
            "all_placement_components_valid": source_validation["all_placement_components_valid"],
            "ad13_active_placement_unconfirmed": staged_report["ad13_active_placement_unconfirmed"],
            "advertiser_records": 0, "campaign_records": 0,
            "tracking_metrics_observed": False,
        },
        "boundaries": [
            "No advertiser identity or campaign is inferred.",
            "No impression, click, conversion, or tracking telemetry is inferred.",
            "Ad13 active placement remains unconfirmed where source evidence is ambiguous.",
            "HTML creative payloads remain untrusted and are not executable.",
            "Staged extraction records remain unchanged; canonical records are separately serialized.",
        ],
        "generated_files": sorted(files),
    }
    return files, report


def parse_document_from_text(raw: str, path: str):
    temp = ROOT / ".advertising-promotion-validation.md"
    try:
        temp.write_text(raw, encoding="utf-8")
        return parse_document(temp)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files, report = build()
    expected = {str(ROOT / "database" / path): raw for path, raw in files.items() if path.startswith("records/")}
    expected.update({str(ROOT / "database" / path): raw for path, raw in files.items() if path.startswith("relationships/")})
    report_text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.dry_run:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    if args.check:
        mismatches = [path for path, raw in expected.items() if not Path(path).exists() or Path(path).read_text(encoding="utf-8") != raw]
        if not REPORT_PATH.exists() or REPORT_PATH.read_text(encoding="utf-8") != report_text:
            mismatches.append(str(REPORT_PATH))
        if mismatches:
            raise SystemExit("advertising promotion is not deterministic: " + ", ".join(mismatches[:20]))
        print(f"advertising promotion check passed: {len(expected)} records")
        return
    for path, raw in expected.items():
        target = Path(path)
        if target.exists():
            if target.read_text(encoding="utf-8") != raw:
                raise SystemExit(f"refusing to overwrite differing canonical file {target}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(raw, encoding="utf-8")
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report_text, encoding="utf-8")
    print(f"promoted {len(expected)} advertising records")


if __name__ == "__main__":
    main()
