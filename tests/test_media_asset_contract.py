from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import migrate_media_asset_contract
from scripts import phdnews_content
from scripts.media_asset_manifest import (
    MANIFEST_KIND,
    MANIFEST_RELATIVE,
    build_manifest_entry,
    manifest_json,
    media_build_inputs,
    migrate_media_record,
    restore_v1_media_record,
    validate_media_manifest,
)


def v1_record():
    return {
        "id": "media_asset:round-trip",
        "type": "media_asset",
        "schema_version": 1,
        "media_type": "image",
        "original_filename": "cover.webp",
        "mime_type": "image/webp",
        "byte_size": 1024,
        "sha256": "a" * 64,
        "git_blob_sha1": "b" * 40,
        "asset_path": "migration/assets/legacy/source/cover.webp",
        "source_url": "https://example.com/cover.webp",
        "variants": [
            {"rendition": "640x360", "asset_path": "migration/assets/legacy/source/cover-640.webp",
             "mime_type": "image/webp", "byte_size": 512},
            {"rendition": "640x360", "asset_path": "migration/assets/legacy/source/cover-640.jpg",
             "mime_type": "image/jpeg", "byte_size": 480},
        ],
        "rights": {"permission_status": "unknown"},
        "provenance": {
            "origin": "legacy_migration",
            "recorded_at": "2026-12-25T00:00:00Z",
            "source_repository": "p1458/phdnews",
            "source_commit": "c" * 40,
            "source_build_commit": "d" * 40,
            "source_path": "docs/i/cover.webp",
            "extraction_run": "migration-run:media-v1",
            "extractor_version": "1.0.0",
            "mapping_rule_version": "media-v1",
        },
        "legacy": {
            "source_repository": "phdnews/m",
            "source_commit": "e" * 40,
            "exact_source_paths": ["docs/i/cover.webp", "docs/i/cover-640.webp"],
            "missing_exact_variants": [{"source_path": "docs/i/missing.webp", "resolution_status": "open"}],
            "source_identity_basis": "stable source path",
        },
    }


class MediaAssetContractTests(unittest.TestCase):
    def test_v1_to_v2_migration_round_trips_every_locator_and_provenance_field(self):
        original = v1_record()
        migrated, entry = migrate_media_record(original)

        self.assertEqual(migrated["schema_version"], 2)
        self.assertNotIn("asset_path", migrated)
        self.assertNotIn("legacy", migrated)
        self.assertNotIn("source_path", migrated["provenance"])
        self.assertTrue(all("asset_path" not in item for item in migrated["variants"]))
        self.assertEqual(migrated["source_url"], original["source_url"])
        self.assertEqual(migrated["rights"], original["rights"])
        self.assertEqual(migrated["provenance"]["source_repository"], original["provenance"]["source_repository"])
        self.assertEqual(migrated["provenance"]["source_commit"], original["provenance"]["source_commit"])

        restored = restore_v1_media_record(migrated, entry)
        self.assertEqual(restored, original)
        self.assertEqual(entry["source_provenance"]["legacy"]["exact_source_paths"], original["legacy"]["exact_source_paths"])
        self.assertEqual(entry["source_provenance"]["source_path"], original["provenance"]["source_path"])

    def test_restore_preserves_absence_of_legacy_and_source_path_fields(self):
        original = v1_record()
        original.pop("legacy")
        original["provenance"].pop("source_path")
        migrated, entry = migrate_media_record(original)
        restored = restore_v1_media_record(migrated, entry)
        self.assertEqual(restored, original)
        self.assertNotIn("legacy", restored)
        self.assertNotIn("source_path", restored["provenance"])

    def test_manifest_validation_requires_exact_ids_and_rejects_unsafe_paths(self):
        original = v1_record()
        migrated, entry = migrate_media_record(original)
        records = {migrated["id"]: (migrated, Path("media.md"), "")}
        manifest = {"schema_version": 1, "kind": MANIFEST_KIND, "assets": {migrated["id"]: entry}}
        self.assertEqual(validate_media_manifest(records, manifest), [])

        unsafe = json.loads(manifest_json(manifest))
        unsafe["assets"][migrated["id"]]["build_inputs"]["primary_path"] = "../outside.webp"
        errors = validate_media_manifest(records, unsafe)
        self.assertTrue(any("unsafe migration build input path" in error for error in errors))
        missing = {"schema_version": 1, "kind": MANIFEST_KIND, "assets": {}}
        self.assertTrue(any("manifest entries missing" in error for error in validate_media_manifest(records, missing)))

    def test_build_input_lookup_reads_the_noncanonical_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest_path = root / MANIFEST_RELATIVE
            manifest_path.parent.mkdir(parents=True)
            manifest_path.write_text(manifest_json({
                "schema_version": 1,
                "kind": MANIFEST_KIND,
                "assets": {"media_asset:round-trip": build_manifest_entry(v1_record())},
            }), encoding="utf-8")
            self.assertEqual(
                media_build_inputs(root, "media_asset:round-trip")["primary_path"],
                "migration/assets/legacy/source/cover.webp",
            )

    def test_end_to_end_migration_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            media_dir = root / "database/records/media"
            media_dir.mkdir(parents=True)
            record_path = media_dir / "round-trip.md"
            original = v1_record()
            record_path.write_text(phdnews_content.serialize_document(original, "Body."), encoding="utf-8")
            with patch.object(migrate_media_asset_contract, "ROOT", root):
                first = migrate_media_asset_contract.run(write=True)
                migrated, body = phdnews_content.parse_document(record_path)
                self.assertEqual(migrated["schema_version"], 2)
                self.assertEqual(body, "Body.\n")
                second = migrate_media_asset_contract.run(write=False)
            self.assertEqual(first["migrated_records"], 1)
            self.assertEqual(second["migrated_records"], 0)
            manifest = json.loads((root / MANIFEST_RELATIVE).read_text(encoding="utf-8"))
            restored = restore_v1_media_record(migrated, manifest["assets"][original["id"]])
            self.assertEqual(restored, original)


if __name__ == "__main__":
    unittest.main()
