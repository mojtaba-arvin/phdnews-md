from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_component_compatibility import (  # noqa: E402
    COMPONENTS,
    is_compatible,
    validate_commit_ref,
    validate_manifest_compatibility,
    validate_matrix,
)

MATRIX = json.loads((ROOT / "component-compatibility.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "component-compatibility.schema.json").read_text(encoding="utf-8"))
MANIFEST = json.loads((ROOT / "bootstrap-manifest.json").read_text(encoding="utf-8"))


class ComponentCompatibilityTests(unittest.TestCase):
    def test_current_compatibility_matrix_is_valid(self):
        self.assertEqual(validate_matrix(MATRIX, SCHEMA), [])

    def test_bootstrap_version_marker_matches_matrix(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(version, MATRIX["components"]["github-repository-bootstrap"]["version"])

    def test_supported_combinations_retain_historical_and_current_exact_pairs(self):
        expected = [
            {
                "github-repository-bootstrap": "0.1.0-dev.18",
                "github-agent-gateway": "0.1.0-dev.31",
            },
            {
                "github-repository-bootstrap": "0.1.0-dev.19",
                "github-agent-gateway": "0.1.2",
            },
            {
                "github-repository-bootstrap": "0.2.1",
                "github-agent-gateway": "0.1.2",
            },
            {
                "github-repository-bootstrap": "0.2.6",
                "github-agent-gateway": "0.2.0",
            },
            {
                "github-repository-bootstrap": "0.2.7",
                "github-agent-gateway": "0.2.0",
            },
            {
                "github-repository-bootstrap": "0.2.11",
                "github-agent-gateway": "0.2.0",
            },
            {
                "github-repository-bootstrap": "0.2.25",
                "github-agent-gateway": "0.3.3",
            },
            {
                "github-repository-bootstrap": "1.1.4",
                "github-agent-gateway": "0.4.0",
            },
        ]
        actual = [item["components"] for item in MATRIX["supported_combinations"]]
        self.assertEqual(actual, expected)
        for combination in MATRIX["supported_combinations"]:
            with self.subTest(combination=combination["id"]):
                self.assertTrue(is_compatible(combination, MATRIX["components"]))

    def test_supported_combination_versions_must_be_semver(self):
        matrix = json.loads(json.dumps(MATRIX))
        matrix["supported_combinations"][0]["components"]["github-agent-gateway"] = "main"
        errors = validate_matrix(matrix, SCHEMA)
        self.assertTrue(any("supported_combinations[0].components.github-agent-gateway is not valid SemVer" in error for error in errors))

    def test_installed_task_workflow_matches_pinned_gateway_template_normalized_sha1(self):
        workflow = (ROOT / ".github/workflows/agent-task.yml").read_bytes().replace(b"\r\n", b"\n")
        workflow_text = workflow.decode("utf-8")
        start_marker = b"      # BEGIN BOOTSTRAP-MANAGED TASK OWNER OVERLAY\n"
        end_marker = b"      # END BOOTSTRAP-MANAGED TASK OWNER OVERLAY\n"
        self.assertEqual(workflow.count(start_marker), 1)
        self.assertEqual(workflow.count(end_marker), 1)
        start = workflow.index(start_marker)
        end = workflow.index(end_marker) + len(end_marker)
        gateway_template_workflow = workflow[:start] + workflow[end:]
        digest = hashlib.sha1(gateway_template_workflow).hexdigest()
        self.assertIn("workflow_dispatch:", workflow_text)
        self.assertIn("gateway_request_id", workflow_text)
        manifest = json.loads((ROOT / "bootstrap-manifest.json").read_text(encoding="utf-8"))
        components = manifest["desired_state"]["components"]
        version_pair = {
            "github-repository-bootstrap": components["github-repository-bootstrap"]["version"],
            "github-agent-gateway": components["github-agent-gateway"]["version"],
        }
        supported_pair = next(item for item in MATRIX["supported_combinations"] if item["components"] == version_pair)
        expected = supported_pair.get("contracts", {}).get(
            "installed_task_workflow_normalized_sha1",
            MATRIX["components"]["github-agent-gateway"]["contracts"].get(
                "installed_task_workflow_normalized_sha1",
                MATRIX["components"]["github-agent-gateway"]["contracts"]["task_workflow_normalized_sha1"],
            ),
        )
        self.assertEqual(digest, expected)

    def test_bootstrap_owner_overlay_is_ephemeral_and_uses_authenticated_owner_context(self):
        workflow = (ROOT / ".github/workflows/agent-task.yml").read_text(encoding="utf-8")
        start = workflow.index("      # BEGIN BOOTSTRAP-MANAGED TASK OWNER OVERLAY")
        end = workflow.index("      # END BOOTSTRAP-MANAGED TASK OWNER OVERLAY", start)
        overlay = workflow[start:end]
        self.assertIn("task_owner_authorization.py", overlay)
        self.assertIn("GITHUB_ACTOR_ID: ${{ github.actor_id }}", overlay)
        self.assertIn("REPOSITORY_OWNER_ID: ${{ github.event.repository.owner.id }}", overlay)
        self.assertIn("REPOSITORY_OWNER_TYPE: ${{ github.event.repository.owner.type }}", overlay)
        self.assertIn('"$RUNNER_TEMP/agent-policy.runtime.json"', overlay)
        self.assertNotIn("contents: write", overlay)

    def test_manifest_v2_is_supported_and_legacy_v1_is_not_a_current_combination(self):
        combo = dict(MATRIX["supported_combinations"][0])
        self.assertEqual(combo["manifest_schema"], 2)
        self.assertTrue(is_compatible(combo, MATRIX["components"]))
        combo["manifest_schema"] = 1
        self.assertFalse(is_compatible(combo, MATRIX["components"]))

    def test_current_manifest_and_component_pins_match_matrix(self):
        self.assertEqual(validate_manifest_compatibility(MANIFEST, MATRIX), [])

    def test_manifest_schema_matrix_disagreement_is_rejected(self):
        manifest = json.loads(json.dumps(MANIFEST))
        manifest["schema_version"] = 1
        errors = validate_manifest_compatibility(manifest, MATRIX)
        self.assertTrue(any("schema_version" in error for error in errors))

    def test_manifest_accepts_current_supported_component_pair_with_immutable_commits(self):
        manifest = json.loads(json.dumps(MANIFEST))
        bootstrap = manifest["desired_state"]["components"]["github-repository-bootstrap"]
        bootstrap["version"] = "1.1.4"
        bootstrap["commit"] = "eae313d3dbb3ec8febcd55c6ce1160ecd8b641d1"
        gateway = manifest["desired_state"]["components"]["github-agent-gateway"]
        gateway["version"] = "0.4.0"
        gateway["commit"] = "1adf15e1a814099b07c9430b4a83ce0162de8e26"
        gateway["contracts"]["task_workflow_normalized_sha1"] = "d785de3bae92c46763cdb5890e0360d54d39caf1"
        self.assertEqual(validate_manifest_compatibility(manifest, MATRIX), [])

    def test_manifest_rejects_unsupported_mixed_component_pair(self):
        manifest = json.loads(json.dumps(MANIFEST))
        bootstrap = manifest["desired_state"]["components"]["github-repository-bootstrap"]
        bootstrap["version"] = "0.2.6"
        bootstrap["commit"] = "dd88da09f93df369efea093e99c3cc1a148c1951"
        errors = validate_manifest_compatibility(manifest, MATRIX)
        self.assertTrue(errors)

    def test_manifest_rejects_gateway_version_below_compatibility_floor(self):
        manifest = json.loads(json.dumps(MANIFEST))
        manifest["desired_state"]["components"]["github-agent-gateway"]["version"] = "0.1.1"
        errors = validate_manifest_compatibility(manifest, MATRIX)
        self.assertTrue(any("not one explicitly supported compatibility combination" in error for error in errors))

    def test_manifest_gateway_commit_must_remain_immutable(self):
        manifest = json.loads(json.dumps(MANIFEST))
        manifest["desired_state"]["components"]["github-agent-gateway"]["commit"] = "main"
        errors = validate_manifest_compatibility(manifest, MATRIX)
        self.assertTrue(any("full lowercase 40-character SHA" in error for error in errors))

    def test_unknown_task_contract_is_rejected(self):
        combo = dict(MATRIX["supported_combinations"][0])
        combo["task_contract"] = "task-v2"
        self.assertFalse(is_compatible(combo, MATRIX["components"]))

    def test_intentionally_incompatible_protocol_is_rejected(self):
        combo = MATRIX["unsupported_combinations"][0]
        self.assertFalse(is_compatible(combo, MATRIX["components"]))

    def test_install_refs_require_full_immutable_commit_sha(self):
        self.assertTrue(validate_commit_ref("0" * 40))
        for value in ("main", "v1.0.0", "abc1234", "0" * 39, "A" * 40):
            with self.subTest(value=value):
                self.assertFalse(validate_commit_ref(value))

    def test_invalid_component_sha_fails_matrix_validation(self):
        matrix = json.loads(json.dumps(MATRIX))
        matrix["components"]["github-repository-bootstrap"]["commit"] = "main"
        errors = validate_matrix(matrix, SCHEMA)
        self.assertTrue(any("components.github-repository-bootstrap.commit" in error and "does not match pattern" in error for error in errors))

    def test_unsupported_combination_cannot_be_mislabeled_as_supported(self):
        matrix = json.loads(json.dumps(MATRIX))
        incompatible = matrix["unsupported_combinations"][0]
        matrix["supported_combinations"].append(incompatible)
        errors = validate_matrix(matrix, SCHEMA)
        self.assertTrue(any("supported_combinations contains an incompatible" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
