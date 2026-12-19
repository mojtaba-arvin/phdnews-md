#!/usr/bin/env python3
"""Resolve source-backed advertising placements without a frontend dependency."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.phdnews_content import load_dataset  # noqa: E402

RULES_PATH = ROOT / "database/runtime/advertising-placement-rules.json"


def load_rules() -> dict:
    rules = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    pins = rules.get("source_pins", {})
    if pins.get("source_commit") != "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4":
        raise ValueError("advertising rules are not pinned to the reviewed source commit")
    if pins.get("build_commit") != "31e75b2f20d89b7b19db34a005246ea83cd8fae3":
        raise ValueError("advertising rules are not pinned to the reviewed build commit")
    return rules


def _source_order(record: dict) -> tuple:
    call_site = (record.get("page_scope") or {}).get("source_call_site") or (
        record.get("legacy") or {}
    ).get("source_call_site", "")
    try:
        source_file, line = call_site.rsplit(":", 1)
        return source_file, int(line), int(record.get("position", 0))
    except (ValueError, TypeError):
        return call_site, 0, int(record.get("position", 0))


def _rule_allows(record: dict, rule: dict | None, page_context: str,
                 page_number: int | None, no_topics_ad: bool | None) -> bool:
    if record.get("status") != "active":
        return False
    record_context = (record.get("page_scope") or {}).get("context", "")
    if record_context != page_context and not record_context.startswith(page_context + "/"):
        return False
    if not rule:
        return True
    if rule.get("page_context") != page_context:
        return False
    kind = rule.get("kind")
    if kind == "page_number_equals":
        return page_number == rule.get("value")
    if kind == "page_number_not_equals":
        return page_number is not None and page_number != rule.get("value")
    if kind == "suppress_when_truthy":
        return not bool(no_topics_ad)
    raise ValueError(f"unsupported advertising placement rule: {kind}")


def resolve_placements(records: dict, page_context: str, *, page_number: int | None = None,
                       no_topics_ad: bool | None = None, rules: dict | None = None) -> list[dict]:
    rules = rules or load_rules()
    by_id = {rule["placement_id"]: rule for rule in rules.get("placement_rules", [])}
    placements = [
        record for record in records.values()
        if record.get("type") == "placement"
        and _rule_allows(record, by_id.get(record["id"]), page_context, page_number, no_topics_ad)
    ]
    return sorted(placements, key=_source_order)


def resolve_creative_link(creative: dict, current_path: str, rules: dict | None = None) -> dict | None:
    rules = rules or load_rules()
    configured = {
        item["creative_id"]: item
        for item in rules["creative_link_rules"]["same_route_anchor_creatives"]
    }
    rule = configured.get(creative.get("id"))
    if not rule:
        return None
    current = unquote(current_path or "")
    destination = rule["destination_url"]
    if current == destination:
        return {
            "href": "#" + rule["anchor"],
            "navigation": "same_route_anchor",
            "handler": rule["same_route_handler"],
        }
    return {
        "href": destination + "#" + rule["anchor"],
        "navigation": "internal_route",
        "handler": None,
    }


def filter_current_route_links(targets: list[dict], current_path: str) -> list[dict]:
    current = unquote(current_path or "")
    return [target for target in targets if unquote(target.get("to", "")) != current]


def resolve_ad14_link_overrides(current_path: str, rules: dict | None = None) -> dict:
    rules = rules or load_rules()
    current = unquote(current_path or "")
    return rules["creative_link_rules"]["ad14_link_overrides"].get(current, {})


def load_canonical_records() -> dict:
    records, errors = load_dataset()
    if errors:
        raise ValueError("canonical database could not be loaded: " + "; ".join(errors[:20]))
    return {identity: value[0] for identity, value in records.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--context", required=True)
    parser.add_argument("--page-number", type=int)
    parser.add_argument("--no-topics-ad", action="store_true", default=None)
    parser.add_argument("--current-path")
    args = parser.parse_args()
    rules = load_rules()
    records = load_canonical_records()
    placements = resolve_placements(
        records, args.context, page_number=args.page_number,
        no_topics_ad=args.no_topics_ad, rules=rules,
    )
    print(json.dumps({
        "page_context": args.context,
        "page_number": args.page_number,
        "no_topics_ad": args.no_topics_ad,
        "placements": [
            {
                "id": item["id"],
                "component": (item.get("page_scope") or {}).get("component"),
                "source_call_site": (item.get("page_scope") or {}).get("source_call_site"),
                "position": item.get("position"),
                "creative_ids": item.get("creative_ids", []),
            }
            for item in placements
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
