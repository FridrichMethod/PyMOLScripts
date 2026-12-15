"""Exercise the BirA preparation script offline with stubbed external tools."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path("scripts/gallery/bira/prepare_apbs.sh")


@unittest.skipUnless(os.name == "posix" and shutil.which("bash"), "requires Bash")
class ApbsPreparation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="BirA preparation ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "build/gallery/bira/2ewn-A"
        (self.root / SCRIPT.parent).mkdir(parents=True)
        shutil.copyfile(Path(__file__).resolve().parents[1] / SCRIPT, self.root / SCRIPT)
        self.chain = "".join(f"ATOM  {i:5}  CA  ALA A{i:4}\n" for i in range(3, 321))
        self.source = self.root / "input.pdb"
        self.source.write_text(
            self.chain + "ATOM    321  CA  ALA B   3\nHETATM  322  C   BTX A 501\n"
        )
        self.stub("curl", 'cp "$FIXTURES/input.pdb" 2ewn.pdb')
        self.stub("pdb2pqr30", "cp 2ewn_chain.pdb 2ewn.pqr")
        self.stub("apbs", "exit 0")

    def stub(self, name, script):
        tool = self.root / name
        tool.write_text("#!/bin/sh\nset -eu\n" + script + "\n")
        tool.chmod(0o755)

    def prepare(self, *args):
        result = subprocess.run(
            ["bash", SCRIPT, *args],
            check=False,
            cwd=self.root,
            env=dict(os.environ, FIXTURES=str(self.root), PATH=f"{self.root}:{os.environ['PATH']}"),
            capture_output=True,
            text=True,
        )
        self.assertEqual(list(self.out.glob(".prep.*")), [])
        return result

    def test_fixed_entry_and_chain(self):
        self.assertEqual(self.prepare("2ewn", "A").returncode, 2)
        self.source.write_text("ATOM      1  CA  ALA B   3\n")
        self.assertIn("318 alpha carbons", self.prepare().stderr)
        self.stub("curl", "exit 22")
        self.assertEqual(self.prepare().returncode, 22)

    def test_failed_preparation_cannot_reuse_an_old_map(self):
        self.out.mkdir(parents=True)
        old = ("2ewn.dx", "2ewn-PE0.dx", "2ewn.pqr")
        for name in old:
            (self.out / name).write_text("previous")
        for solver in ("exit 0", "echo 0 > 2ewn.dx", "exit 1"):
            with self.subTest(solver=solver):
                self.stub("apbs", solver)
                self.assertNotEqual(self.prepare().returncode, 0)
        self.stub("pdb2pqr30", "touch 2ewn.pqr")
        self.assertIn("318 alpha carbons", self.prepare().stderr)
        for name in old:
            self.assertEqual((self.out / name).read_text(), "previous")

    def test_both_solver_filenames_and_fixed_physics(self):
        grid = self.root / "grid.dx"
        grid.write_bytes(b"0 0 0\n" * ((161 * 161 * 193) // 3) + b"0\n")
        for name in ("2ewn-PE0.dx", "2ewn.dx"):
            with self.subTest(name=name):
                self.stub("apbs", f'cp "$FIXTURES/grid.dx" {name}')
                result = self.prepare()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((self.out / "2ewn.dx").stat().st_size, grid.stat().st_size)
                self.assertEqual((self.out / "2ewn.pqr").read_text(), self.chain)
                settings = (self.out / "2ewn.in").read_text()
                for charge in ("+1", "-1"):
                    self.assertIn(f"ion charge {charge} conc 0.150 radius 2.0", settings)
                self.assertIn("temp 298.15", settings)
                self.assertIn("lpbe", settings)
