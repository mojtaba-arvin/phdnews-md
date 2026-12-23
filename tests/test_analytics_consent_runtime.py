import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NODE_TEST = ROOT / "tests" / "js" / "analytics-consent.test.mjs"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for analytics runtime tests")
class AnalyticsConsentRuntimeTests(unittest.TestCase):
    def test_consent_gated_analytics_provider_plan(self):
        subprocess.run([shutil.which("node"), "--test", str(NODE_TEST)], check=True, cwd=ROOT)


if __name__ == "__main__":
    unittest.main()
