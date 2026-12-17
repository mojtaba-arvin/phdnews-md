#!/usr/bin/env python3
"""Reconcile Build taxonomy membership edges against provisional Markdown terms."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_taxonomy_markdown_drafts import parse_document, validate_documents  # noqa: E402

EXPECTED_TYPE = {"category": "category", "hashtag": "tag"}


def normalize_uri(value: str) -> str:
    """Normalize URL path encoding without changing case or path semantics."""
    parsed = urlsplit(value.strip())
    path = unicodedata.normalize("NFC", unquote(parsed.path or value.strip()))
    if not path.startswith("/"):
        path = "/" + path
    if path != "/" and not path.endswith("/"):
        path += "/"
    return path


def load_taxonomy_records(draft_root: Path) -> list[dict]:
    records = []
    for path in sorted(draft_root.rglob("*.md")):
        frontmatter, _ = parse_document(path.read_text(encoding="utf-8"), label=str(path))
        if frontmatter.get("type") not in {"category", "tag", "topic"}:
            continue
        records.append({
            "id": frontmatter["id"],
            "type": frontmatter["type"],
            "uri_locator": frontmatter.get("uri_locator"),
            "aliases": frontmatter.get("aliases", []),
            "path": path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path),
        })
    return records


def build_uri_index(records: list[dict]) -> dict[str, list[dict]]:
    index: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        values = [record.get("uri_locator"), *record.get("aliases", [])]
        for value in values:
            if isinstance(value, str) and value.strip().startswith("/"):
                index[normalize_uri(value)].append(record)
    return {key: sorted({item["id"]: item for item in values}.values(), key=lambda x: x["id"])
            for key, values in index.items()}


def _taxonomy_endpoint(row: dict) -> tuple[str | None, str | None, str | None]:
    if row["from_type"] in EXPECTED_TYPE:
        return "from", row["from_type"], row["from_key"]
    if row["to_type"] in EXPECTED_TYPE and row["to_key_kind"] == "uri_locator":
        return "to", row["to_type"], row["to_key"]
    return None, None, None


def reconcile_edges(rows: list[dict], records: list[dict]) -> tuple[list[dict], dict]:
    uri_index = build_uri_index(records)
    reconciled = []
    seen_edges: set[tuple[str, ...]] = set()
    duplicate_edges = []
    for row in rows:
        signature = tuple(row[key] for key in ("from_type", "from_key", "relation", "to_type", "to_key"))
        if signature in seen_edges:
            duplicate_edges.append(list(signature))
        seen_edges.add(signature)
        side, endpoint_type, locator = _taxonomy_endpoint(row)
        matches = uri_index.get(normalize_uri(locator), []) if locator else []
        expected = EXPECTED_TYPE.get(endpoint_type)
        type_matches = [item for item in matches if item["type"] == expected]
        if not locator:
            disposition, reason, target = "unavailable", "taxonomy URI locator is absent", None
        elif len(matches) > 1 and len(type_matches) != 1:
            disposition, reason, target = "ambiguous", "locator maps to multiple taxonomy records", None
        elif len(type_matches) == 1 and len(matches) == 1:
            disposition, reason, target = "resolved", "exact normalized URI locator match", type_matches[0]
        elif len(type_matches) == 1 and len(matches) > 1:
            disposition, reason, target = "ambiguous", "locator has multiple candidate records", None
        elif matches:
            disposition, reason, target = "unresolved", "locator resolves only to the wrong taxonomy type", None
        else:
            disposition, reason, target = "unresolved", "no taxonomy draft matches the URI locator", None

        edge_payload = {
            "from_type": row["from_type"], "from_key": row["from_key"],
            "relation": row["relation"], "to_type": row["to_type"], "to_key": row["to_key"],
            "to_key_kind": row["to_key_kind"], "observations": int(row["observations"]),
            "source_payload_paths": json.loads(row["source_payload_paths_json"]),
            "evidence_path": row["evidence_path"],
            "taxonomy_endpoint_side": side,
            "taxonomy_endpoint_type": endpoint_type,
            "taxonomy_uri_locator": locator,
            "taxonomy_record_id": target["id"] if target else None,
            "taxonomy_record_path": target["path"] if target else None,
            "disposition": disposition,
            "disposition_reason": reason,
            "edge_id": hashlib.sha256("\0".join(signature).encode("utf-8")).hexdigest(),
        }
        reconciled.append(edge_payload)

    counts = {name: sum(item["disposition"] == name for item in reconciled)
              for name in ("resolved", "ambiguous", "unresolved", "unavailable")}
    counts["wrong_type"] = sum(
        item["disposition"] == "unresolved" and "wrong taxonomy type" in item["disposition_reason"]
        for item in reconciled
    )
    counts["duplicate_edges"] = len(duplicate_edges)
    return sorted(reconciled, key=lambda x: x["edge_id"]), {
        "edge_count": len(reconciled), "dispositions": counts,
        "duplicate_edge_signatures": duplicate_edges,
    }


def build_indexes(edges: list[dict]) -> tuple[dict, dict]:
    forward: dict[str, list[dict]] = defaultdict(list)
    reverse: dict[str, list[dict]] = defaultdict(list)
    for edge in edges:
        term_id = edge["taxonomy_record_id"]
        if not term_id:
            continue
        counterpart_type = edge["to_type"] if edge["taxonomy_endpoint_side"] == "from" else edge["from_type"]
        counterpart_key = edge["to_key"] if edge["taxonomy_endpoint_side"] == "from" else edge["from_key"]
        reference = {
            "edge_id": edge["edge_id"], "relation": edge["relation"],
            "counterpart_type": counterpart_type, "counterpart_key": counterpart_key,
            "observations": edge["observations"],
        }
        forward[term_id].append(reference)
        reverse[f"{counterpart_type}:{counterpart_key}"].append({
            "edge_id": edge["edge_id"], "relation": edge["relation"],
            "taxonomy_record_id": term_id, "observations": edge["observations"],
        })
    return (
        {key: sorted(value, key=lambda x: (x["relation"], x["counterpart_type"], x["counterpart_key"]))
         for key, value in sorted(forward.items())},
        {key: sorted(value, key=lambda x: (x["relation"], x["taxonomy_record_id"]))
         for key, value in sorted(reverse.items())},
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=ROOT / "migration/mappings/build-taxonomy-membership-ledger.csv")
    parser.add_argument("--draft-root", type=Path, default=ROOT / "migration/intermediate/markdown-drafts/taxonomies")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "migration/intermediate")
    parser.add_argument("--report", type=Path, default=ROOT / "migration/reports/taxonomy-membership-reconciliation.json")
    args = parser.parse_args()

    drafts = sorted(args.draft_root.rglob("*.md"))
    validation = validate_documents(drafts)
    if not validation["success"]:
        raise SystemExit("Taxonomy draft validation failed; refusing to build membership indexes.")
    records = load_taxonomy_records(args.draft_root)
    with args.ledger.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"from_type", "from_key", "relation", "to_type", "to_key", "to_key_kind",
                    "observations", "source_payload_paths_json", "evidence_path"}
        if not required.issubset(reader.fieldnames or []):
            raise SystemExit("Membership ledger is missing required columns.")
        rows = list(reader)
    edges, summary = reconcile_edges(rows, records)
    forward, reverse = build_indexes(edges)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    outputs = {
        "taxonomy-membership-reconciliation.jsonl": "".join(
            json.dumps(edge, ensure_ascii=False, sort_keys=True) + "\n" for edge in edges
        ),
        "taxonomy-membership-by-term.json": json.dumps(forward, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        "taxonomy-membership-by-counterpart.json": json.dumps(reverse, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    }
    for name, content in outputs.items():
        (args.output_dir / name).write_text(content, encoding="utf-8")
    report = {
        "schema_version": 1,
        "inputs": {
            "ledger": args.ledger.relative_to(ROOT).as_posix() if args.ledger.is_relative_to(ROOT) else str(args.ledger),
            "ledger_sha256": hashlib.sha256(args.ledger.read_bytes()).hexdigest(),
            "draft_count": len(drafts),
            "draft_validation": validation,
        },
        "summary": summary,
        "indexes": {"taxonomy_terms": len(forward), "counterparts": len(reverse)},
        "outputs": sorted(outputs),
        "identity_policy": "URI locators resolve Build evidence only; they are not WordPress IDs or foreign keys.",
        "success": summary["dispositions"]["ambiguous"] == 0 and summary["dispositions"]["unresolved"] == 0
                   and summary["dispositions"]["unavailable"] == 0 and summary["dispositions"]["wrong_type"] == 0
                   and summary["dispositions"]["duplicate_edges"] == 0,
    }
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
