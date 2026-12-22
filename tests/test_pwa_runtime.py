import hashlib
import json
import re
import struct
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PWA_ROOT = ROOT / "runtime" / "pwa"


class PwaRuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((PWA_ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
        cls.worker = (PWA_ROOT / "sw.js").read_text(encoding="utf-8")
        cls.registration = (PWA_ROOT / "register.js").read_text(encoding="utf-8")
        cls.offline_page = (PWA_ROOT / "offline.html").read_text(encoding="utf-8")
        cls.source_artifacts = json.loads(
            (ROOT / "migration" / "snapshots" / "build" / "pwa-runtime-artifacts.json").read_text(encoding="utf-8")
        )
        cls.asset_inventory = json.loads(
            (ROOT / "migration" / "inventory" / "assets" / "static-and-build-asset-inventory.json").read_text(encoding="utf-8")
        )

    def test_manifest_preserves_pinned_source_metadata(self):
        source_manifest_text = next(
            item["content"] for item in self.source_artifacts["files"]
            if item["path"] == "gatsby-site/public/manifest.webmanifest"
        )
        source_manifest = json.loads(source_manifest_text)
        for key in (
            "name", "short_name", "categories", "description", "lang", "dir",
            "start_url", "scope", "background_color", "theme_color", "display"
        ):
            self.assertEqual(self.manifest[key], source_manifest[key], key)

        self.assertEqual(
            [icon["sizes"] for icon in self.manifest["icons"]],
            [icon["sizes"] for icon in source_manifest["icons"]]
        )
        self.assertEqual(self.manifest["related_applications"][0]["url"], "/manifest.webmanifest")
        self.assertNotIn("cacheDigest", self.manifest)

    def test_manifest_icons_have_pinned_asset_inventory_entries(self):
        source_paths = {item["path"] for item in self.asset_inventory["files"]}
        for icon in self.manifest["icons"]:
            self.assertIn("any", icon["purpose"].split())
            self.assertIn("maskable", icon["purpose"].split())
            self.assertTrue(icon["src"].startswith("ico/"))
            size = icon["sizes"].split("x", 1)[0]
            self.assertIn("gatsby-site/static/ico/" + size + ".png", source_paths)

    def test_manifest_icon_bytes_match_pinned_source_blobs_and_dimensions(self):
        source_blobs = {
            item["path"]: item["blob_sha"]
            for item in self.asset_inventory["files"]
        }
        for icon in self.manifest["icons"]:
            size = int(icon["sizes"].split("x", 1)[0])
            icon_path = PWA_ROOT / icon["src"]
            with self.subTest(size=size):
                self.assertTrue(icon_path.is_file(), f"missing {icon_path}")
                content = icon_path.read_bytes()
                git_blob = hashlib.sha1(
                    b"blob " + str(len(content)).encode("ascii") + b"\0" + content
                ).hexdigest()
                source_path = f"gatsby-site/static/ico/{size}.png"
                self.assertEqual(git_blob, source_blobs[source_path])
                self.assertEqual(content[:8], b"\x89PNG\r\n\x1a\n")
                self.assertGreaterEqual(len(content), 24)
                width, height = struct.unpack(">II", content[16:24])
                self.assertEqual((width, height), (size, size))


    def test_worker_preserves_offline_and_cache_contract_without_generated_hashes(self):
        for required in (
            "skipWaiting", "clients.claim", "setPathResources", "clearPathResources",
            "enableOfflineShell", "disableOfflineShell", "offlineShellEnabled",
            "lastNavigationRequest", "indexedDB", "staleWhileRevalidate",
            "cacheFirst", "page-data", "OFFLINE_SHELL_URL", "APP_SHELL_URL"
        ):
            self.assertIn(required, self.worker)
        self.assertNotIn("workbox-v4.3.1", self.worker)
        self.assertNotRegex(self.worker, r"app-[0-9a-f]{20,}\.js")
        self.assertIn("MESSAGE_APIS.indexOf(api) === -1", self.worker)
        self.assertIn("Malformed PWA API path.", self.worker)
        self.assertIn("url.origin !== self.location.origin", self.worker)

    def test_registration_matches_route_update_and_update_ready_contract(self):
        self.assertIn('"/sw.js"', self.registration)
        self.assertIn("registration.update()", self.registration)
        self.assertIn("data-update-available", self.registration)
        self.assertIn("phdnews:pwa-update-ready", self.registration)
        self.assertIn(": 1000", self.registration)
        self.assertIn('gatsbyApi: "setPathResources"', (PWA_ROOT / "README.md").read_text(encoding="utf-8"))

    def test_javascript_sources_parse_when_node_is_available(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not installed in this test environment.")

        subprocess.run(
            [node, "--check", str(PWA_ROOT / "sw.js")],
            check=True,
            capture_output=True,
            text=True,
        )
        subprocess.run(
            [node, "--input-type=module", "--check"],
            input=self.registration,
            check=True,
            capture_output=True,
            text=True,
        )

        result = subprocess.run(
            [node, "--test", str(ROOT / "tests" / "js" / "pwa-runtime.test.mjs")],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode:
            self.fail(
                "Node PWA runtime tests failed:\\n"
                + result.stdout
                + result.stderr
            )

    def test_offline_page_is_localized_and_self_contained(self):
        self.assertIn('<html lang="fa" dir="rtl">', self.offline_page)
        self.assertNotIn("https://", self.offline_page)
        self.assertIn("تلاش دوباره", self.offline_page)


if __name__ == "__main__":
    unittest.main()
