#!/usr/bin/env python3
"""Build a deterministic, read-only consumer projection from a pinned PhDNews snapshot."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any


class ConsumerError(ValueError):
    pass


def canonical_json(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\\n").encode("utf-8")


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ConsumerError(f"cannot read JSON input {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ConsumerError(f"JSON input must be an object: {path}")
    return value


def project_snapshot(snapshot: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    if snapshot.get("format") != "phdnews-markdown-database-export" or snapshot.get("format_version") != 1:
        raise ConsumerError("unsupported snapshot format or format version")
    source_sha = snapshot.get("source_commit_sha")
    if not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ConsumerError("snapshot must carry a full lowercase source commit SHA")
    if contract.get("contract_version") != 1 or contract.get("read_only") is not True:
        raise ConsumerError("unsupported or non-read-only consumer contract")
    if contract.get("projection_format") != "phdnews-consumer-projection":
        raise ConsumerError("unsupported consumer projection format")

    records = snapshot.get("records")
    if not isinstance(records, list):
        raise ConsumerError("snapshot records must be an array")
    if type(snapshot.get("record_count")) is not int or snapshot["record_count"] != len(records):
        raise ConsumerError("snapshot record_count does not match records")

    supported_schemas = contract.get("supported_schema_versions")
    supported_grammars = contract.get("supported_body_grammar_versions")
    if not isinstance(supported_schemas, dict) or not isinstance(supported_grammars, list):
        raise ConsumerError("consumer contract version allowlists are malformed")

    projected = []
    seen = set()
    type_counts: dict[str, int] = {}
    observed_schemas = set()
    observed_grammars = set()
    previous_id = None

    for item in records:
        if not isinstance(item, dict):
            raise ConsumerError("each snapshot record must be an object")
        record = item.get("record")
        identity = item.get("id")
        body = item.get("body")
        if not isinstance(record, dict) or not isinstance(identity, str) or record.get("id") != identity:
            raise ConsumerError("record envelope ID must match its canonical record ID")
        if identity in seen:
            raise ConsumerError(f"duplicate canonical record ID: {identity}")
        if previous_id is not None and identity <= previous_id:
            raise ConsumerError("snapshot records must be in strictly ascending ID order")
        seen.add(identity)
        previous_id = identity
        if not isinstance(body, str):
            raise ConsumerError(f"record body must be text: {identity}")

        record_type = record.get("type")
        schema_version = record.get("schema_version")
        if not isinstance(record_type, str) or type(schema_version) is not int:
            raise ConsumerError(f"record lacks a supported type/schema version: {identity}")
        allowed_versions = supported_schemas.get(record_type)
        if not isinstance(allowed_versions, list) or schema_version not in allowed_versions:
            raise ConsumerError(
                f"unsupported schema version for {record_type}: {schema_version} ({identity})"
            )
        observed_schemas.add((record_type, schema_version))
        grammar_version = record.get("body_grammar_version")
        if grammar_version is not None:
            if type(grammar_version) is not int or grammar_version not in supported_grammars:
                raise ConsumerError(
                    f"unsupported body grammar version: {grammar_version} ({identity})"
                )
            observed_grammars.add(grammar_version)

        type_counts[record_type] = type_counts.get(record_type, 0) + 1
        projected.append({
            "id": identity,
            "type": record_type,
            "schema_version": schema_version,
            "body_grammar_version": grammar_version,
            "record": record,
            "body": body,
        })

    if snapshot.get("record_type_counts") != {key: type_counts[key] for key in sorted(type_counts)}:
        raise ConsumerError("snapshot record_type_counts do not match its records")
    declared_schemas = snapshot.get("schema_versions")
    expected_schemas = [
        {"record_type": kind, "schema_version": version}
        for kind, version in sorted(observed_schemas)
    ]
    if declared_schemas != expected_schemas:
        raise ConsumerError("snapshot schema_versions do not match its records")
    if snapshot.get("body_grammar_versions") != sorted(observed_grammars):
        raise ConsumerError("snapshot body_grammar_versions do not match its records")

    document = {
        "format": "phdnews-consumer-projection",
        "format_version": 1,
        "consumer_contract_version": contract["contract_version"],
        "source_commit_sha": source_sha,
        "record_count": len(projected),
        "record_type_counts": {key: type_counts[key] for key in sorted(type_counts)},
        "schema_versions": expected_schemas,
        "body_grammar_versions": sorted(observed_grammars),
        "records": projected,
    }
    document["projection_sha256"] = hashlib.sha256(canonical_json(document)).hexdigest()
    return document


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Pinned database export JSON")
    parser.add_argument("--output", required=True, help="Projection JSON path, or - for stdout")
    parser.add_argument(
        "--contract",
        default="schemas/phdnews/consumer-contract-v1.json",
        help="Versioned consumer contract JSON",
    )
    args = parser.parse_args()
    try:
        input_path = Path(args.input).expanduser().resolve()
        contract_path = Path(args.contract).expanduser().resolve()
        snapshot = load_json(input_path)
        contract = load_json(contract_path)
        projection = project_snapshot(snapshot, contract)
        serialized = canonical_json(projection)
        if args.output == "-":
            sys.stdout.buffer.write(serialized)
            return 0
        output_path = Path(args.output).expanduser().resolve()
        if output_path in {input_path, contract_path}:
            raise ConsumerError("projection output must not overwrite its input or contract")
        root = Path(__file__).resolve().parents[1]
        for protected in (root / "database" / "records", root / "database" / "relationships"):
            if output_path == protected or protected in output_path.parents:
                raise ConsumerError("projection output must not overwrite canonical database records")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(serialized)
        return 0
    except ConsumerError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
