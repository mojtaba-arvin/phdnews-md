from __future__ import annotations

import copy
import hashlib
from pathlib import Path
import subprocess
import sys
import unittest

from scripts.phdnews_release import ReleaseError, build_release_documents
from scripts.phdnews_consumer import canonical_json

SHA = "a" * 40
POLICY = {
    "policy_version": 1,
    "article": {"allowed_statuses": ["published"]},
    "discussion": {"allowed_moderation_statuses": ["approved", "published", "public"]},
    "default": {"allowed_statuses": ["active", "published"]},
    "media_asset": {"allowed_permission_statuses": ["verified", "not_applicable"]},
    "always_excluded_types": ["migration_exception", "source_record", "extraction_run"],
}
CONTRACT = {"contract_version": 1}


def item(identity, kind, body="", **fields):
    record = {"id": identity, "type": kind, "schema_version": 1, **fields}
    return (record, Path("database/records") / (identity.replace(":", "-") + ".md"), body)


class ReleaseBuildTests(unittest.TestCase):
    def test_database_release_workflow_fails_closed_when_release_is_not_immutable(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github" / "workflows" / "database-release.yml").read_text(encoding="utf-8")
        self.assertIn("gh release create", workflow)
        self.assertIn("--jq .immutable", workflow)
        self.assertIn('if [ "$immutable" != "true" ]; then', workflow)
        self.assertIn("Ensure repository immutable releases are enabled before publishing.", workflow)

    def test_release_cli_starts_when_invoked_as_a_script(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, str(root / "scripts" / "phdnews_release.py"), "--help"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("build", result.stdout)

    def setUp(self):
        self.records = {
            "article:draft": item("article:draft", "article", "secret draft", status="draft"),
            "article:published": item("article:published", "article", "public", status="published"),
            "author:one": item("author:one", "author", name="Author"),
            "discussion:pending": item("discussion:pending", "discussion_entry", "pending", moderation_status="pending"),
            "discussion:approved": item("discussion:approved", "discussion_entry", "approved", moderation_status="approved"),
            "relationship:valid": item("relationship:valid", "relationship", **{"from":{"id":"article:published"},"to":{"id":"author:one"}}),
            "relationship:draft": item("relationship:draft", "relationship", **{"from":{"id":"article:draft"},"to":{"id":"author:one"}}),
            "site_setting:active": item("site_setting:active", "site_setting", status="active"),
            "site_setting:disabled": item("site_setting:disabled", "site_setting", status="disabled"),
        }

    def test_public_snapshot_excludes_drafts_pending_and_non_publishable_relations(self):
        snapshot, manifest = build_release_documents(self.records, SHA, POLICY, CONTRACT)
        ids = [row["id"] for row in snapshot["records"]]
        self.assertIn("article:published", ids)
        self.assertNotIn("article:draft", ids)
        self.assertNotIn("discussion:pending", ids)
        self.assertNotIn("site_setting:disabled", ids)
        self.assertIn("relationship:valid", ids)
        self.assertNotIn("relationship:draft", ids)
        self.assertEqual(manifest["publication"]["eligible_article_count"], 1)
        self.assertTrue(manifest["publication"]["production_eligible"])

    def test_manifest_digest_and_output_are_deterministic(self):
        first = build_release_documents(self.records, SHA, POLICY, CONTRACT)
        second = build_release_documents(copy.deepcopy(self.records), SHA, POLICY, CONTRACT)
        self.assertEqual(canonical_json(first[0]), canonical_json(second[0]))
        self.assertEqual(canonical_json(first[1]), canonical_json(second[1]))
        digest = hashlib.sha256(canonical_json(first[0])).hexdigest()
        self.assertEqual(first[1]["artifact"]["sha256"], digest)

    def test_zero_published_articles_is_not_production_eligible(self):
        records = {key: value for key, value in self.records.items() if key != "article:published"}
        _snapshot, manifest = build_release_documents(records, SHA, POLICY, CONTRACT)
        self.assertEqual(manifest["publication"]["eligible_article_count"], 0)
        self.assertFalse(manifest["publication"]["production_eligible"])

    def test_unknown_media_rights_and_records_referencing_them_are_excluded(self):
        records = {
            "article:uses-unknown": item("article:uses-unknown", "article", status="published", media_ids=["media_asset:unknown"]),
            "media_asset:unknown": item("media_asset:unknown", "media_asset", rights={"permission_status": "unknown"}),
            "media_asset:verified": item("media_asset:verified", "media_asset", rights={"permission_status": "verified"}),
        }
        snapshot, _manifest = build_release_documents(records, SHA, POLICY, CONTRACT)
        ids = [row["id"] for row in snapshot["records"]]
        self.assertNotIn("article:uses-unknown", ids)
        self.assertNotIn("media_asset:unknown", ids)
        self.assertIn("media_asset:verified", ids)

    def test_invalid_source_sha_fails_closed(self):
        with self.assertRaisesRegex(ReleaseError, "full lowercase 40-character"):
            build_release_documents(self.records, "main", POLICY, CONTRACT)


if __name__ == "__main__":
    unittest.main()
