from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Node.js is required for browser-compatible runtime adapter tests")
class DiscussionSubscriptionRuntimeTests(unittest.TestCase):
    def test_javascript_discussion_and_subscription_adapters(self):
        result = subprocess.run(
            [NODE, "--test", str(ROOT / "tests" / "js" / "discussion-subscription.test.mjs")],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode:
            self.fail(
                "Node discussion/subscription runtime tests failed:\n"
                + result.stdout
                + result.stderr
            )


if __name__ == "__main__":
    unittest.main()
