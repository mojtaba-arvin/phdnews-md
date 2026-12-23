from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from scripts import phdnews_preview_composite as composite


class CompositePreviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.site = self.root / "site"
        self.site.mkdir()
        self.generated = self.root / "generated"
        self.generated.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, root: Path, relative: str, value: str):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        return path

    def pr_output(self, name: str):
        output = self.root / name
        output.mkdir()
        self.write(output, "index.html", '<!doctype html><html><head><meta name="robots" content="noindex, nofollow, noarchive, nosnippet, noimageindex"></head><body><h1>Preview</h1></body></html>')
        self.write(output, "articles/one/index.html", '<!doctype html><html><head><meta name="robots" content="noindex, nofollow, noarchive, nosnippet, noimageindex"></head><body>Article</body></html>')
        self.write(output, "robots.txt", "User-agent: *\\nAllow: /\\n")
        self.write(output, ".nojekyll", "")
        return output

    def test_replace_stable_preserves_every_pr_preview_byte_for_byte(self):
        self.write(self.site, "index.html", "old stable")
        self.write(self.site, "previews/pr-12/index.html", "pr twelve")
        self.write(self.site, "previews/pr-13/articles/a.html", "pr thirteen")
        self.write(self.generated, "index.html", "new stable")
        self.write(self.generated, "robots.txt", "User-agent: *\\nAllow: /\\n")
        self.write(self.generated, ".nojekyll", "")

        composite.replace_stable(self.site, self.generated)

        self.assertEqual((self.site / "index.html").read_text(), "new stable")
        self.assertEqual((self.site / "previews/pr-12/index.html").read_text(), "pr twelve")
        self.assertEqual((self.site / "previews/pr-13/articles/a.html").read_text(), "pr thirteen")

    def test_add_pr_replaces_only_its_own_subtree_and_excludes_nested_robots(self):
        self.write(self.site, "index.html", "stable")
        self.write(self.site, "previews/pr-10/index.html", "other preview")
        generated = self.pr_output("pr-build")
        digest = composite.add_pr(
            self.site, generated, "12", "a" * 40, "b" * 40, "0.3.0"
        )

        index = (self.site / "previews/pr-12/index.html").read_text(encoding="utf-8")
        self.assertIn("Pull request preview", index)
        self.assertIn("PR #12", index)
        self.assertIn("a" * 40, index)
        self.assertIn("b" * 40, index)
        self.assertIn("renderer <code>0.3.0</code>", index)
        self.assertTrue((self.site / "previews/pr-12/articles/one/index.html").is_file())
        self.assertFalse((self.site / "previews/pr-12/robots.txt").exists())
        self.assertFalse((self.site / "previews/pr-12/.nojekyll").exists())
        self.assertEqual((self.site / "previews/pr-10/index.html").read_text(), "other preview")
        self.assertEqual((self.site / "index.html").read_text(), "stable")
        self.assertEqual(len(digest), 64)

        replacement = self.pr_output("pr-build-new")
        shutil.rmtree(replacement / "articles")
        (replacement / "index.html").write_text(
            '<!doctype html><html><head><meta name="robots" content="noindex, nofollow, noarchive, nosnippet, noimageindex"></head><body>updated</body></html>',
            encoding="utf-8",
        )
        composite.add_pr(self.site, replacement, "12", "c" * 40, "b" * 40, "0.3.0")
        self.assertIn("updated", (self.site / "previews/pr-12/index.html").read_text())
        self.assertFalse((self.site / "previews/pr-12/articles/one/index.html").exists())

    def test_remove_pr_does_not_remove_stable_or_sibling_previews(self):
        self.write(self.site, "index.html", "stable")
        self.write(self.site, "previews/pr-12/index.html", "twelve")
        self.write(self.site, "previews/pr-13/index.html", "thirteen")
        self.assertTrue(composite.remove_pr(self.site, "12"))
        self.assertFalse((self.site / "previews/pr-12").exists())
        self.assertTrue((self.site / "previews/pr-13/index.html").is_file())
        self.assertEqual((self.site / "index.html").read_text(), "stable")
        self.assertFalse(composite.remove_pr(self.site, "12"))

    def test_preview_inventory_records_exact_head_base_and_renderer(self):
        generated = self.pr_output("inventory")
        composite.add_pr(self.site, generated, "12", "a" * 40, "b" * 40, "0.3.0")
        self.assertEqual(
            composite.preview_inventory(self.site),
            {
                "12": {
                    "number": "12",
                    "head_sha": "a" * 40,
                    "base_sha": "b" * 40,
                    "renderer_version": "0.3.0",
                }
            },
        )

    def test_inventory_mismatch_detects_missing_or_stale_active_pr_previews(self):
        generated = self.pr_output("inventory-mismatch")
        composite.add_pr(self.site, generated, "12", "a" * 40, "b" * 40, "0.3.0")
        expected = [{"number": 12, "head_sha": "a" * 40, "base_sha": "b" * 40}]
        self.assertTrue(composite.inventory_matches(self.site, expected, "0.3.0"))
        self.assertFalse(composite.inventory_matches(self.site, expected, "0.3.1"))
        self.assertFalse(
            composite.inventory_matches(
                self.site,
                [{"number": 12, "head_sha": "c" * 40, "base_sha": "b" * 40}],
                "0.3.0",
            )
        )
        self.assertFalse(
            composite.inventory_matches(
                self.site,
                expected + [{"number": 13, "head_sha": "d" * 40, "base_sha": "b" * 40}],
                "0.3.0",
            )
        )

    def test_clear_pr_previews_preserves_the_stable_root(self):
        self.write(self.site, "index.html", "stable")
        self.write(self.site, "previews/pr-12/index.html", "twelve")
        self.write(self.site, "previews/pr-13/index.html", "thirteen")
        self.assertEqual(composite.clear_pr_previews(self.site), 2)
        self.assertEqual(composite.preview_inventory(self.site), {})
        self.assertEqual((self.site / "index.html").read_text(), "stable")
        self.assertFalse((self.site / "previews").exists())
        self.assertEqual(composite.clear_pr_previews(self.site), 0)

    def test_clear_pr_previews_rejects_a_symlinked_preview_tree(self):
        self.write(self.site, "index.html", "stable")
        (self.site / "previews").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(composite.CompositeError):
            composite.clear_pr_previews(self.site)

    def test_prune_removes_only_inactive_preview_paths(self):
        self.write(self.site, "previews/pr-1/index.html", "one")
        self.write(self.site, "previews/pr-2/index.html", "two")
        self.write(self.site, "previews/pr-3/index.html", "three")
        removed = composite.prune_prs(self.site, {"1", "3"})
        self.assertEqual(removed, ["2"])
        self.assertTrue((self.site / "previews/pr-1/index.html").is_file())
        self.assertFalse((self.site / "previews/pr-2").exists())
        self.assertTrue((self.site / "previews/pr-3/index.html").is_file())

    def test_pr_number_and_sha_are_validated(self):
        with self.assertRaises(composite.CompositeError):
            composite.remove_pr(self.site, "../escape")
        with self.assertRaises(composite.CompositeError):
            composite.add_pr(self.site, self.pr_output("bad-sha"), "12", "not-a-sha", "b" * 40, "0.3.0")

    def test_pr_content_is_escaped_in_the_visible_metadata_banner(self):
        generated = self.pr_output("escape")
        composite.add_pr(self.site, generated, "12", "a" * 40, "b" * 40, "0.3.0")
        index = (self.site / "previews/pr-12/index.html").read_text()
        self.assertNotIn("<script>", index)
        self.assertIn("Pull request preview", index)

    def test_tree_digest_is_deterministic_and_tracks_file_content(self):
        first = self.root / "first"
        second = self.root / "second"
        first.mkdir()
        second.mkdir()
        self.write(first, "b/index.html", "second")
        self.write(first, "a/index.html", "first")
        self.write(second, "a/index.html", "first")
        self.write(second, "b/index.html", "second")

        digest = composite.tree_digest(first)
        self.assertEqual(digest, composite.tree_digest(second))
        (second / "b/index.html").write_text("changed", encoding="utf-8")
        self.assertNotEqual(digest, composite.tree_digest(second))

    def test_symlinks_are_rejected_before_copy_or_publish(self):
        generated = self.pr_output("symlink")
        (generated / "escape").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(composite.CompositeError):
            composite.add_pr(self.site, generated, "12", "a" * 40, "b" * 40, "0.3.0")


if __name__ == "__main__":
    unittest.main()
