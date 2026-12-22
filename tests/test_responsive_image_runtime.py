import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NODE_TEST = ROOT / "tests" / "js" / "responsive-image.test.mjs"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for browser runtime tests")
class ResponsiveImageRuntimeTests(unittest.TestCase):
    def test_picture_and_post_picture_rendering_contract(self):
        subprocess.run([shutil.which("node"), "--test", str(NODE_TEST)], check=True, cwd=ROOT)


if __name__ == "__main__":
    unittest.main()
