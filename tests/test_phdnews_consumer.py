from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.phdnews_consumer import ConsumerError, canonical_json, project_snapshot


SOURCE_SHA = "a" * 40
CONTRACT = {
    "contract_version": 1,
    "projection_format": "phdnews-consumer-projection",
    "supported_schema_versions": {
        "article": [1], "author": [1], "media_asset": [1, 2],
        "discussion_entry": [1], "category": [1], "tag": [1], "topic": [1],
        "relationship": [1], "page_definition": [1], "menu": [1], "icon": [1],
        "icon_map": [1], "migration_exception": [1], "design_token": [1],
        "theme": [1], "responsive_contract": [1], "site_setting": [1],
        "creative": [1], "placement": [1],
    },
    "supported_body_grammar_versions": [1],
    "read_only": True,
}


def record(identity, kind, schema=1, grammar=1, body="", **extra):
    value = {"id": identity, "type": kind, "schema_version": schema, **extra}
    if grammar is not None:
        value["body_grammar_version"] = grammar
    return {"id": identity, "path": f"database/records/{kind}/{identity.split(':', 1)[-1]}.md",
            "record": value, "body": body}


def snapshot(records):
    counts = {}
    schemas = set()
    grammars = set()
    for item in records:
        kind = item["record"]["type"]
        counts[kind] = counts.get(kind, 0) + 1
        schemas.add((kind, item["record"]["schema_version"]))
        if item["record"].get("body_grammar_version") is not None:
            grammars.add(item["record"]["body_grammar_version"])
    return {
        "format": "phdnews-markdown-database-export",
        "format_version": 1,
        "source_commit_sha": SOURCE_SHA,
        "record_count": len(records),
        "record_type_counts": {key: counts[key] for key in sorted(counts)},
        "schema_versions": [
            {"record_type": kind, "schema_version": version}
            for kind, version in sorted(schemas)
        ],
        "body_grammar_versions": sorted(grammars),
        "records": records,
    }


class PinnedConsumerTests(unittest.TestCase):
    def setUp(self):
        self.records = sorted([
            record("article:one", "article", body="A canonical article."),
            record("category:research", "category", body=""),
            record("creative:ad-1", "creative", body=""),
            record("design_token:breakpoint", "design_token", body=""),
            record("discussion_entry:reply", "discussion_entry", body="A discussion reply."),
            record("icon:home", "icon", body=""),
            record("media_asset:hero", "media_asset", body=""),
            record("media_asset:hero-v2", "media_asset", schema=2, body="", source_url="https://example.com/hero.webp", rights={"permission_status": "unknown"}),
            record("menu:primary", "menu", body=""),
            record("page_definition:home", "page_definition", body=""),
            record("placement:slot-1", "placement", body=""),
            record("relationship:article-category", "relationship", body=""),
            record("responsive_contract:desktop", "responsive_contract", body=""),
            record("site_setting:sitename", "site_setting", body=""),
            record("tag:research", "tag", body=""),
            record("topic:policy", "topic", body=""),
        ], key=lambda item: item["id"])
        self.snapshot = snapshot(self.records)

    def test_projection_is_deterministic_and_bound_to_exact_snapshot_sha(self):
        first = project_snapshot(self.snapshot, CONTRACT)
        second = project_snapshot(copy.deepcopy(self.snapshot), CONTRACT)
        self.assertEqual(canonical_json(first), canonical_json(second))
        self.assertEqual(first["source_commit_sha"], SOURCE_SHA)
        self.assertEqual(first["record_count"], 16)
        self.assertEqual(first["records"][0]["id"], "article:one")
        self.assertEqual(first["records"][0]["body"], "A canonical article.")
        digest = first["projection_sha256"]
        without_digest = {key: value for key, value in first.items() if key != "projection_sha256"}
        self.assertEqual(digest, hashlib.sha256(canonical_json(without_digest)).hexdigest())

    def test_projection_covers_supported_families_as_opaque_read_only_records(self):
        projected = project_snapshot(self.snapshot, CONTRACT)
        self.assertEqual(
            {item["type"] for item in projected["records"]},
            {
                "article", "category", "creative", "design_token", "discussion_entry",
                "icon", "media_asset", "menu", "page_definition", "placement",
                "relationship", "responsive_contract", "site_setting", "tag", "topic",
            },
        )
        self.assertEqual(projected["records"][0]["record"]["id"], "article:one")

    def test_media_v2_is_accepted_without_migration_local_locators(self):
        projected = project_snapshot(self.snapshot, CONTRACT)
        media = next(item for item in projected["records"] if item["id"] == "media_asset:hero-v2")
        self.assertEqual(media["schema_version"], 2)
        self.assertEqual(media["record"]["source_url"], "https://example.com/hero.webp")
        self.assertNotIn("asset_path", media["record"])
        self.assertNotIn("legacy", media["record"])

    def test_unsupported_schema_and_body_grammar_fail_closed(self):
        bad_schema = copy.deepcopy(self.snapshot)
        bad_schema["records"][0]["record"]["schema_version"] = 2
        with self.assertRaisesRegex(ConsumerError, "unsupported schema version"):
            project_snapshot(bad_schema, CONTRACT)
        bad_grammar = copy.deepcopy(self.snapshot)
        bad_grammar["records"][0]["record"]["body_grammar_version"] = 2
        with self.assertRaisesRegex(ConsumerError, "unsupported body grammar"):
            project_snapshot(bad_grammar, CONTRACT)

    def test_duplicate_ids_and_mismatched_envelopes_are_rejected(self):
        duplicate = copy.deepcopy(self.snapshot)
        duplicate["records"].append(copy.deepcopy(duplicate["records"][-1]))
        duplicate["record_count"] += 1
        with self.assertRaisesRegex(ConsumerError, "duplicate canonical record ID"):
            project_snapshot(duplicate, CONTRACT)
        mismatch = copy.deepcopy(self.snapshot)
        mismatch["records"][0]["id"] = "article:other"
        with self.assertRaisesRegex(ConsumerError, "record envelope ID"):
            project_snapshot(mismatch, CONTRACT)

    def test_invalid_source_sha_is_rejected(self):
        invalid = copy.deepcopy(self.snapshot)
        invalid["source_commit_sha"] = "main"
        with self.assertRaisesRegex(ConsumerError, "full lowercase source commit SHA"):
            project_snapshot(invalid, CONTRACT)

    def test_snapshot_input_is_not_mutated(self):
        before = canonical_json(self.snapshot)
        project_snapshot(self.snapshot, CONTRACT)
        self.assertEqual(canonical_json(self.snapshot), before)


if __name__ == "__main__":
    unittest.main()
