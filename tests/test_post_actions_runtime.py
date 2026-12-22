import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NODE_TEST = ROOT / "tests" / "js" / "post-actions.test.mjs"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for browser runtime tests")
class PostActionRuntimeTests(unittest.TestCase):
    def test_download_copy_and_share_runtime_contracts(self):
        subprocess.run(
            [shutil.which("node"), "--test", str(NODE_TEST)],
            check=True,
            cwd=ROOT,
        )


if __name__ == "__main__":
    unittest.main()
