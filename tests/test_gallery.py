"""Check the published gallery offline, without PyMOL or third-party imports."""

import json
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.gallery import render

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/gallery"
ASSETS = ROOT / "assets/gallery"
ENTRIES = json.loads((SOURCE / "index.json").read_text(encoding="ascii"))


class PublishedGallery(unittest.TestCase):
    def test_navigation(self):
        homepage = (ROOT / "README.md").read_text(encoding="ascii")
        slugs = [entry["slug"] for entry in ENTRIES]
        self.assertEqual(len(slugs), len(set(slugs)))
        self.assertEqual(re.findall(r"assets/gallery/([^/]+)/cover\.png", homepage), slugs)
        self.assertEqual({p.parent.name for p in SOURCE.glob("*/README.md")}, set(slugs))
        for slug in slugs:
            self.assertIn(f'href="scripts/gallery/{slug}/"', homepage)
        for page in [ROOT / "README.md", *SOURCE.glob("*/README.md")]:
            text = page.read_text(encoding="ascii")
            for link in re.findall(r'(?:\]\(|(?:href|src)=")([^"\s)]+)', text):
                if link.startswith(("https://", "http://")):
                    continue
                target, _, anchor = link.partition("#")
                destination = page.parent / target if target else page
                self.assertTrue(destination.exists(), f"Broken link in {page}: {link}")
                if anchor:
                    headings = re.findall(
                        r"^#+ (.+)$", destination.read_text("ascii"), re.MULTILINE
                    )
                    self.assertIn(anchor, [title.lower().replace(" ", "-") for title in headings])

    def test_entry_points_and_panels(self):
        published = set()
        for index, entry in enumerate(ENTRIES):
            slug = entry["slug"]
            guide = (SOURCE / slug / "README.md").read_text(encoding="ascii")
            scripts = entry["scripts"]
            panels = [name for group in scripts.values() for name in group]
            self.assertIn(entry["cover"], panels)
            self.assertEqual(len(panels), len(set(panels)))
            self.assertIn(f"www.rcsb.org/structure/{entry['pdb']}", guide)
            for script, names in scripts.items():
                path = f"scripts/gallery/{slug}/{script}.pml"
                self.assertIn(f'pymol -kcqy -d "@configs/.pymolrc" {path}', guide)
                text = (ROOT / path).read_text(encoding="ascii")
                exports = re.findall(r"^png ([^,]+),", text, re.MULTILINE)
                self.assertEqual(exports, [f"build/gallery/{slug}/{p}.png" for p in names])
                self.assertIn(f"save build/gallery/{slug}/{script}.pse", text)
            for panel in [*panels, "cover"]:
                path = ASSETS / slug / f"{panel}.png"
                if panel != "cover":
                    self.assertIn(f"../../../assets/gallery/{slug}/{panel}.png", guide)
                published.add(path)
                width = (960 if index == 0 else 384) if panel == "cover" else 2400
                data = path.read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n", path)
                self.assertTrue(data.endswith(b"\0\0\0\0IEND\xaeB\x60\x82"), path)
                # Width, height, bit depth and color type (RGBA) in IHDR.
                self.assertEqual(
                    struct.unpack_from(">IIBB", data, 16), (width, width * 3 // 4, 8, 6), path
                )
                if panel != "cover":
                    # PNG records physical resolution in pixels per meter.
                    ppm = round(600 / 0.0254)
                    self.assertIn(b"pHYs" + struct.pack(">IIB", ppm, ppm, 1), data, path)
        self.assertEqual(set(ASSETS.rglob("*.png")), published)
        self.assertLessEqual(sum(p.stat().st_size for p in ASSETS.glob("*/cover.png")), 1024**2)

    def test_shared_settings(self):
        for path in SOURCE.rglob("*.pml"):
            commands = path.read_text(encoding="ascii")
            for include in re.findall(r"^@(\S+)", commands, re.MULTILINE):
                self.assertTrue((ROOT / include).is_file(), include)
            self.assertNotRegex(commands, r"(?im)^\s*(?:reinitialize|bg_color|space|preset)\b")
            for setting in re.findall(r"(?im)^\s*set\s+(\w+)", commands):
                self.assertIn(setting, {"cartoon_color", "surface_color"}, path)


class RenderFailures(unittest.TestCase):
    def test_partial_session_verification_cannot_produce_covers(self):
        with (
            patch.object(subprocess, "run"),
            patch.object(render, "render"),
            patch.object(render, "pymol", return_value=["Checked one session"]),
            patch.object(render, "make_cover") as make_cover,
            patch("builtins.print"),
            self.assertRaisesRegex(RuntimeError, "did not finish checking"),
        ):
            render.main()
        make_cover.assert_not_called()

    def test_pymol_can_exit_zero_after_a_script_error(self):
        for message in [
            " Error: invalid command",
            "Selector-Error: missing",
            "Traceback (most recent call last):",
        ]:
            result = subprocess.CompletedProcess(["pymol"], 0, stdout=message)
            with (
                patch.object(subprocess, "run", return_value=result),
                patch("builtins.print"),
                self.assertRaises(RuntimeError),
            ):
                render.pymol("view.pml")

    def test_missing_and_stale_exports_fail(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(render, "BUILD", Path(tmp)):
            out = Path(tmp) / "example"
            out.mkdir()
            (out / "view.pse").write_bytes(b"previous session")
            with patch.object(render, "pymol"), self.assertRaisesRegex(RuntimeError, "view.pse"):
                render.render("example", "view", ["first"])

            def save_session(_):
                (out / "new.pse").write_bytes(b"new session")

            with (
                patch.object(render, "pymol", save_session),
                self.assertRaisesRegex(RuntimeError, "first.png"),
            ):
                render.render("example", "new", ["first"])
