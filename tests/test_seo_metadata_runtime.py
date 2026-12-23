import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NODE_TEST = ROOT / "tests" / "js" / "seo-metadata.test.mjs"


@unittest.skipUnless(shutil.which("node"), "Node.js is required for SEO runtime tests")
class SeoMetadataRuntimeTests(unittest.TestCase):
    def test_renderer_neutral_seo_metadata_projection(self):
        subprocess.run([shutil.which("node"), "--test", str(NODE_TEST)], check=True, cwd=ROOT)


if __name__ == "__main__":
    unittest.main()
