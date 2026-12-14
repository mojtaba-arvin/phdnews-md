#!/usr/bin/env python3
"""Compare generated GraphQL IR response paths with the committed path inventory."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


REPORT_PATH_PATTERN = re.compile(r"^- response `([^`]+)`", re.MULTILINE)


def inventory_paths(report_text: str) -> set[str]:
    paths = set(REPORT_PATH_PATTERN.findall(report_text))
    if not paths:
        raise ValueError("no response paths found in the expanded-field inventory")
    return paths


def ir_paths(ir: dict) -> tuple[set[str], int, int]:
    documents = ir.get("documents")
    if not isinstance(documents, list):
        raise ValueError("IR must contain a documents array")
    paths: set[str] = set()
    operation_count = 0
    for document in documents:
        for operation in document.get("operations", []):
            operation_count += 1
            for field in operation.get("fields", []):
                path = field.get("response_path")
                if not isinstance(path, str) or not path:
                    raise ValueError("every IR field must have a non-empty response_path")
                paths.add(path)
    return paths, len(documents), operation_count


def compare(ir: dict, report_text: str) -> tuple[bool, list[str], list[str], int, int, int]:
    expected = inventory_paths(report_text)
    actual, document_count, operation_count = ir_paths(ir)
    return (
        actual == expected,
        sorted(expected - actual),
        sorted(actual - expected),
        document_count,
        operation_count,
        len(expected),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=Path, default=Path("migration/intermediate/graphql-template-selection-ir.json"))
    parser.add_argument("--inventory", type=Path, default=Path("migration/reports/graphql-expanded-field-path-inventory.md"))
    args = parser.parse_args()
    try:
        ir = json.loads(args.ir.read_text(encoding="utf-8"))
        report = args.inventory.read_text(encoding="utf-8")
        matched, missing, unexpected, documents, operations, expected_count = compare(ir, report)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"validation error: {exc}", file=sys.stderr)
        return 2
    if matched:
        print(f"matched {expected_count} unique response paths across {documents} documents and {operations} operations")
        return 0
    print(f"path mismatch: {len(missing)} missing from IR; {len(unexpected)} unexpected in IR", file=sys.stderr)
    for path in missing:
        print(f"missing: {path}", file=sys.stderr)
    for path in unexpected:
        print(f"unexpected: {path}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
