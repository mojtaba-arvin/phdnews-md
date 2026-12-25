from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

import yaml

from scripts import media_asset_manifest
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "assets/fonts/vazir"


def read_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise AssertionError(f"missing frontmatter: {path}")
    _, frontmatter, _body = text.split("---", 2)
    return yaml.safe_load(frontmatter)


class VazirFontAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads((ASSET_DIR / "manifest.json").read_text(encoding="utf-8"))

    def test_all_eight_files_match_size_sha256_and_git_blob_identity(self) -> None:
        self.assertEqual(self.manifest["source"]["commit"], "68833b2c255d96d38b517acdf327b6367e9e8d67")
        self.assertEqual(self.manifest["source"]["tag"], "v30.1.0")
        self.assertEqual(len(self.manifest["faces"]), 2)
        listed = []
        sums = {}
        for line in (ASSET_DIR / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
            digest, filename = line.split(maxsplit=1)
            sums[filename.strip()] = digest
        for face in self.manifest["faces"]:
            self.assertEqual(len(face["files"]), 4)
            for item in face["files"]:
                path = ROOT / item["path"]
                data = path.read_bytes()
                self.assertEqual(len(data), item["byte_size"], item["path"])
                self.assertEqual(hashlib.sha256(data).hexdigest(), item["sha256"], item["path"])
                blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
                self.assertEqual(blob, item["git_blob_sha1"], item["path"])
                self.assertEqual(sums[path.name], item["sha256"], item["path"])
                listed.append(path.name)
        self.assertEqual(len(listed), 8)
        self.assertEqual(len(set(listed)), 8)

    def test_local_stylesheet_preserves_two_faces_and_uses_no_external_urls(self) -> None:
        css = (ASSET_DIR / "font-face.css").read_text(encoding="utf-8")
        self.assertEqual(css.count("@font-face"), 2)
        self.assertIn("font-family: 'Vazir'", css)
        self.assertIn("font-weight: normal", css)
        self.assertIn("font-weight: bold", css)
        self.assertEqual(css.count("font-display: swap"), 2)
        self.assertNotIn("cdnjs.cloudflare.com", css)
        self.assertNotIn("http://", css)
        self.assertNotIn("https://", css)
        for face in self.manifest["faces"]:
            for item in face["files"]:
                self.assertIn("url('./" + Path(item["path"]).name + "')", css)

    def test_persian_glyphs_load_and_render_as_nonempty_outlines(self) -> None:
        sample = "فارسی‌زبان دکتری دانشگاه ایران ۱۲۳۴۵۶۷۸۹"
        outline_characters = [char for char in sample if not char.isspace() and char not in {"\u200c", "\u200d"}]
        for face in self.manifest["faces"]:
            ttf = next(item for item in face["files"] if item["format"] == "ttf")
            font = TTFont(str(ROOT / ttf["path"]))
            cmap = {}
            for table in font["cmap"].tables:
                if table.isUnicode():
                    cmap.update(table.cmap)
            for char in sample:
                if not char.isspace():
                    self.assertIn(ord(char), cmap, f"{face['name']} is missing U+{ord(char):04X}")
            glyph_set = font.getGlyphSet()
            for char in outline_characters:
                glyph_name = cmap[ord(char)]
                pen = SVGPathPen(glyph_set)
                glyph_set[glyph_name].draw(pen)
                self.assertTrue(pen.getCommands(), f"{face['name']} has no outline for U+{ord(char):04X}")

    def test_license_and_canonical_media_relationships_are_present(self) -> None:
        license_text = (ASSET_DIR / "OFL.txt").read_text(encoding="utf-8")
        self.assertIn("SIL OPEN FONT LICENSE Version 1.1", license_text)
        self.assertIn("The Vazir Project Authors", license_text)
        for face in self.manifest["faces"]:
            media = read_frontmatter(ROOT / "database/records/media" / f"vazir-{face['name']}.md")
            self.assertEqual(media["id"], face["media_asset_id"])
            self.assertEqual(media["media_type"], "font")
            self.assertEqual(media["rights"]["license"], "SIL Open Font License 1.1")
            self.assertEqual(media["rights"]["permission_status"], "verified")
            build_inputs = media_asset_manifest.media_build_inputs(ROOT, media["id"], media)
            self.assertEqual({v["path"] for v in build_inputs.get("variants", []) if v.get("path")}, {v["path"] for v in face["files"]})
            if media.get("schema_version") == 2:
                self.assertNotIn("asset_path", media)
                self.assertNotIn("legacy", media)
            relationship = read_frontmatter(ROOT / "database/relationships/presentation" / (face["relationship_id"].split(":", 1)[1] + ".md"))
            self.assertEqual(relationship["relationship_type"], "uses_font_face")
            self.assertEqual(relationship["from"]["id"], "design_token:font-family.vazir")
            self.assertEqual(relationship["to"]["id"], face["media_asset_id"])
        token = read_frontmatter(ROOT / "database/records/design/tokens/font-family.vazir.md")
        self.assertIn("assets/fonts/vazir/manifest.json", token["description"])
        self.assertIn("assets/fonts/vazir/font-face.css", token["description"])


if __name__ == "__main__":
    unittest.main()
