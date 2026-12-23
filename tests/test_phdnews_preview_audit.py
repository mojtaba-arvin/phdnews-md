from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import audit_phdnews_preview as audit


ROBOTS = "noindex, nofollow, noarchive, nosnippet, noimageindex"
VALID_HTML = (
    "<!doctype html><html lang=\"en\"><head>"
    "<meta charset=\"utf-8\">"
    f"<meta name=\"robots\" content=\"{ROBOTS}\">"
    "</head><body><main>Preview</main></body></html>"
)


class PreviewNoindexAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "index.html").write_text(VALID_HTML, encoding="utf-8")
        (self.root / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
        (self.root / ".nojekyll").write_text("", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def audit_fails(self, expected: str):
        with self.assertRaises(audit.AuditError) as caught:
            audit.audit_site(self.root)
        self.assertIn(expected, str(caught.exception))

    def test_accepts_crawler_readable_noindex_site(self):
        result = audit.audit_site(self.root)
        self.assertEqual(result["html_pages"], 1)
        self.assertTrue(result["noindex"])
        self.assertEqual(result["robots_txt"], "allow-all")

    def test_rejects_missing_noindex_directive(self):
        (self.root / "index.html").write_text(
            "<!doctype html><html><head><title>Preview</title></head><body>x</body></html>",
            encoding="utf-8",
        )
        self.audit_fails("expected exactly one robots meta directive")

    def test_rejects_malformed_head(self):
        (self.root / "index.html").write_text(
            f"<!doctype html><html><head><meta name=\"robots\" content=\"{ROBOTS}\">"
            "<body>x</body></html>",
            encoding="utf-8",
        )
        self.audit_fails("well-formed <head>")

    def test_rejects_duplicate_or_conflicting_robots_directives(self):
        html = VALID_HTML.replace(
            "</head>",
            '<meta name="robots" content="index, follow"></head>',
        )
        (self.root / "index.html").write_text(html, encoding="utf-8")
        self.audit_fails("expected exactly one robots meta directive")

    def test_rejects_production_or_other_canonical_urls(self):
        html = VALID_HTML.replace(
            "</head>",
            '<link rel="canonical" href="https://phdnews.org/articles/example"></head>',
        )
        (self.root / "index.html").write_text(html, encoding="utf-8")
        self.audit_fails("canonical links are forbidden")

    def test_rejects_robots_rules_that_block_crawler_access(self):
        (self.root / "robots.txt").write_text(
            "User-agent: *\nDisallow: /\n", encoding="utf-8"
        )
        self.audit_fails("must explicitly Allow: /")

    def test_rejects_sitemap_and_machine_state_artifacts(self):
        (self.root / "sitemap.xml").write_text("<urlset/>", encoding="utf-8")
        (self.root / "manifest.json").write_text("{}", encoding="utf-8")
        self.audit_fails("forbidden machine/search artifact")

    def test_rejects_raw_database_json(self):
        data = self.root / "database"
        data.mkdir()
        (data / "records.json").write_text("{}", encoding="utf-8")
        self.audit_fails("machine-readable data or discovery files")

    def test_rejects_active_scripts_and_event_handlers(self):
        html = VALID_HTML.replace(
            "<main>Preview</main>",
            '<img src="photo.png" onerror="alert(1)"><script>alert(1)</script>',
        )
        (self.root / "index.html").write_text(html, encoding="utf-8")
        self.audit_fails("active")

    def test_audits_every_generated_html_page(self):
        family = self.root / "articles" / "example" / "index.html"
        family.parent.mkdir(parents=True)
        family.write_text(
            "<!doctype html><html><head><title>Missing robots</title></head><body>x</body></html>",
            encoding="utf-8",
        )
        self.audit_fails("articles/example/index.html: expected exactly one robots meta directive")

    def test_rejects_social_canonical_metadata(self):
        html = VALID_HTML.replace(
            "</head>",
            '<meta property="og:url" content="https://phdnews.org/articles/example"></head>',
        )
        (self.root / "index.html").write_text(html, encoding="utf-8")
        self.audit_fails("social canonical URL metadata is forbidden")

    def test_accepts_safe_inline_svg_icons(self):
        (self.root / "home.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M1 1h22v22H1z" fill="currentColor"/></svg>',
            encoding="utf-8",
        )
        self.assertTrue(audit.audit_site(self.root)["noindex"])

    def test_rejects_active_svg_elements_and_event_handlers(self):
        (self.root / "bad.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"><script>alert(1)</script></svg>',
            encoding="utf-8",
        )
        self.audit_fails("active SVG element <script>")

    def test_rejects_external_svg_references(self):
        (self.root / "external.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><use href="https://attacker.example/icon.svg#x"/></svg>',
            encoding="utf-8",
        )
        self.audit_fails("external or data SVG reference")

    def test_rejects_rss_discovery_links(self):
        html = VALID_HTML.replace(
            "</head>",
            '<link rel="alternate" type="application/rss+xml" href="/feed.xml"></head>',
        )
        (self.root / "index.html").write_text(html, encoding="utf-8")
        self.audit_fails("RSS/Atom discovery links are forbidden")

    def test_rejects_empty_html_inventory(self):
        (self.root / "index.html").unlink()
        self.audit_fails("contains no HTML pages")

    def test_rejects_symlinked_artifact_files(self):
        target = self.root / "outside.txt"
        target.write_text("outside", encoding="utf-8")
        (self.root / "linked.txt").symlink_to(target)
        self.audit_fails("symlink is forbidden")


if __name__ == "__main__":
    unittest.main()
