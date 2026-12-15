"""Exercise the gallery's standalone style in a real PyMOL process."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYMOL = shutil.which("pymol")


@unittest.skipUnless(PYMOL, "PyMOL not found")
class GalleryStyle(unittest.TestCase):
    def test_antialiasing_uses_supported_settings(self):
        # util.performance(0) already sets shader antialiasing in Incentive PyMOL.
        ray = 'print("Ray AA", cmd.get_setting_int("antialias"))'
        shader = (
            'print("Shader AA", cmd.get_setting_int("antialias_shader") '
            'if pymol.invocation.options.incentive_product else "unsupported")'
        )
        # Incentive PyMOL writes ~/.pymoltimestamp even with -k.
        with tempfile.TemporaryDirectory() as home:
            result = subprocess.run(
                [PYMOL, "-kcqy", "-d", "@configs/.pymolrc", "-d", ray, "-d", shader],
                check=False,
                cwd=ROOT,
                env=dict(os.environ, HOME=home, USERPROFILE=home),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("Setting-Warning: antialias_shader", result.stdout)
        self.assertIn("Ray AA 2", result.stdout.splitlines())
        self.assertRegex(result.stdout, r"(?m)^Shader AA (2|unsupported)$")
