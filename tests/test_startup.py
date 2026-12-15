"""Exercise the installed Python hook offline and, when available, in PyMOL."""

import contextlib
import io
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

CONFIGS = Path(__file__).resolve().parents[1] / "configs"
PALETTE = b'var colorbrewer = {Blues: {3: ["#fafafa", "#aaaaaa", "#2255ff"]}};'
REPO_URL = "https://github.com/Pymol-Scripts/Pymol-script-repo.git"
PYMOL = shutil.which("pymol")
requires_git = unittest.skipUnless(shutil.which("git"), "requires Git")


class Startup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="PyMOL startup ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.repo = self.home / "Pymol-script-repo"
        self.upstream = self.home / "upstream"
        self.cache = self.home / "cache"
        self.palette = self.cache / "pymolscripts/colorbrewer.json"
        self.marker = self.cache / ".pymol_script_repo_last_update"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(
            HOME=str(self.home),
            USERPROFILE=str(self.home),
            XDG_CACHE_HOME=str(self.cache),
            XDG_CONFIG_HOME=str(self.home),
            PYMOLSCRIPTS_OFFLINE="0",
            https_proxy="http://127.0.0.1:1",
            NO_PROXY="",
            no_proxy="",
            GIT_ALLOW_PROTOCOL="file",
            GIT_CONFIG_NOSYSTEM="1",
            GIT_AUTHOR_NAME="Fixture",
            GIT_COMMITTER_NAME="Fixture",
            GIT_AUTHOR_EMAIL="test@example.invalid",
            GIT_COMMITTER_EMAIL="test@example.invalid",
        )
        self.network = []

    def git(self, folder, *args):
        subprocess.run(["git", *args], cwd=folder, check=True, env=self.env, capture_output=True)

    def new_revision(self, name, contents):
        """Save a test snapshot in the disposable local upstream."""
        if not self.upstream.exists():
            (self.upstream / "modules").mkdir(parents=True)
            self.git(self.upstream, "init", "-b", "master")
        (self.upstream / name).write_text(contents)
        self.git(self.upstream, "add", "--", name)
        self.git(self.upstream, "commit", "-qm", "Test snapshot")

    def start(self, response=PALETTE, git_error=None):
        """Provide only PyMOL's color API and replace external I/O."""
        colors = {}
        cmd = SimpleNamespace(
            set_color=colors.__setitem__,
            auto_arg=[{}],
            get_color_indices=list,
            Shortcut=list,
        )
        run = subprocess.run

        def git(argv, **kwargs):
            if git_error:
                raise git_error
            if any(op in argv for op in ("clone", "fetch", "pull")):
                self.network.append("git")
                # Only redirect transport. Git still records the original URL.
                rewrite = f"url.{self.upstream.as_uri()}.insteadOf={REPO_URL}"
                argv = ["git", "-c", rewrite, *argv[1:]]
            return run(argv, **kwargs)

        def fetch(*args, **kwargs):
            self.network.append("http")
            if isinstance(response, Exception):
                raise response
            return io.BytesIO(response)

        with (
            patch.dict(os.environ, self.env, clear=True),
            patch.dict(sys.modules, {"pymol": SimpleNamespace(cmd=cmd)}),
            patch.object(sys, "path", sys.path.copy()),
            patch("subprocess.run", git),
            patch.object(urllib.request, "urlopen", fetch),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            os.environ.pop("PYMOL_GIT_MOD", None)
            runpy.run_path(str(CONFIGS / ".pymolrc.py"))
            self.modules = os.environ.get("PYMOL_GIT_MOD")
            self.completion = cmd.auto_arg[0]
        return colors

    def test_missing_git_does_not_block_palette_loading(self):
        colors = self.start(git_error=FileNotFoundError("git"))
        self.assertEqual(colors["Blues_3_3"], [34, 85, 255])
        for command in ("color", "set_color"):
            self.assertIn("Blues_3_3", self.completion[command][0]())
        self.assertIsNone(self.modules)
        self.assertFalse(self.marker.exists())

    def test_failed_clone_is_not_registered_or_marked_current(self):
        self.start()
        self.assertIsNone(self.modules)
        self.assertFalse(self.marker.exists())
        self.assertFalse(self.repo.exists())

    @requires_git
    def test_successful_clone_and_palette_are_reused_for_a_week(self):
        self.new_revision("modules/example.py", "example")
        colors = self.start()
        self.assertTrue(self.marker.is_file())
        self.assertEqual(self.modules, str(self.repo / "modules"))
        self.network.clear()
        self.assertEqual(self.start(), colors)
        self.assertEqual(self.network, [])

    def test_unusable_cache_does_not_block_startup(self):
        self.cache.write_text("not a directory")
        self.assertEqual(self.start()["Blues_3_1"], [250, 250, 250])

    def test_failed_refresh_keeps_last_good_palette(self):
        expected = self.start()
        saved = self.palette.read_bytes()
        os.utime(self.palette, (1000, 1000))
        for bad in (
            b"<html>unavailable</html>",
            b"var colorbrewer = {broken};",
            PALETTE.replace(b"2255ff", b"zzzzzz"),
            PALETTE.replace(b"3:", b"8:"),
            TimeoutError("offline"),
        ):
            with self.subTest(response=bad):
                self.network.clear()
                self.assertEqual(self.start(bad), expected)
                self.assertIn("http", self.network)
                self.assertEqual(self.palette.read_bytes(), saved)
                self.assertEqual(self.palette.stat().st_mtime, 1000)

    @requires_git
    def test_offline_uses_stale_cache_and_local_checkout_without_network(self):
        self.new_revision("modules/example.py", "example")
        expected = self.start()
        os.utime(self.palette, (1000, 1000))
        os.utime(self.marker, (1000, 1000))
        self.env["PYMOLSCRIPTS_OFFLINE"] = "1"
        self.network.clear()
        self.assertEqual(self.start(), expected)
        self.assertEqual(self.modules, str(self.repo / "modules"))
        self.assertEqual(self.network, [])
        self.assertEqual(self.marker.stat().st_mtime, 1000)

    def test_bad_palette_does_not_leave_partial_colors(self):
        self.assertEqual(self.start(PALETTE.replace(b"2255ff", b"zzzzzz")), {})
        self.assertFalse(self.palette.exists())

    @requires_git
    def test_existing_checkout_always_needs_verified_origin(self):
        (self.repo / "modules").mkdir(parents=True)
        self.git(self.repo, "init", "-b", "master")
        self.start()
        self.assertIsNone(self.modules)
        self.git(self.repo, "remote", "add", "origin", "https://example.invalid/unrelated")
        self.marker.touch()
        self.network.clear()
        for offline in ("1", "0"):
            with self.subTest(offline=offline):
                self.env["PYMOLSCRIPTS_OFFLINE"] = offline
                self.start()
                self.assertIsNone(self.modules)
                self.assertEqual(self.network, [])

    @requires_git
    def test_no_git_means_no_unverified_import_path(self):
        self.new_revision("modules/example.py", "example")
        colors = self.start()
        self.assertEqual(self.start(git_error=FileNotFoundError("git")), colors)
        self.assertIsNone(self.modules)

    @requires_git
    def test_clone_isolated_from_callers_git_environment(self):
        self.new_revision("modules/example.py", "example")
        foreign = self.home / "caller"
        foreign.mkdir()
        self.env.update(
            GIT_DIR=str(foreign),
            GIT_WORK_TREE=str(foreign),
            GIT_OBJECT_DIRECTORY=str(foreign),
            GIT_ALTERNATE_OBJECT_DIRECTORIES=str(foreign),
            GIT_NAMESPACE="caller",
            GIT_SHALLOW_FILE=str(foreign / "shallow"),
        )
        self.start()
        self.assertEqual(list(foreign.iterdir()), [])
        self.assertEqual(self.modules, str(self.repo / "modules"))
        self.assertTrue(self.marker.is_file())

    @requires_git
    def test_fast_forward_protects_an_ignored_file(self):
        self.new_revision("modules/example.py", "example")
        self.start()
        os.utime(self.marker, (1000, 1000))
        local = self.repo / "modules/private.py"
        (self.repo / ".git/info/exclude").write_text("modules/private.py\n")
        local.write_text("my settings")
        self.new_revision("modules/private.py", "upstream")
        self.start()
        self.assertEqual(local.read_text(), "my settings")
        self.assertEqual(self.marker.stat().st_mtime, 1000)
        self.assertEqual(self.modules, str(self.repo / "modules"))
        local.rename(self.home / "saved.py")
        self.start()
        self.assertEqual(local.read_text(), "upstream")
        self.assertGreater(self.marker.stat().st_mtime, 1000)

    @requires_git
    def test_does_not_pull_redirected_or_modified_checkout(self):
        (self.repo / "modules").mkdir(parents=True)
        self.git(self.repo, "init", "-b", "master")
        self.git(self.repo, "remote", "add", "origin", REPO_URL)
        other = self.home / "other"
        other.mkdir()
        self.git(self.repo, "config", "core.worktree", str(other))
        self.start()
        self.assertNotIn("git", self.network)
        self.assertIsNone(self.modules)
        self.git(self.repo, "config", "--unset", "core.worktree")
        (self.repo / "custom.py").write_text("# user file")
        self.network.clear()
        self.start()
        self.assertEqual(self.network, [])
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.modules, str(self.repo / "modules"))

        (self.repo / "custom.py").rename(self.home / "custom.py")
        self.start()
        self.assertEqual(self.network, ["git"])
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.modules, str(self.repo / "modules"))

    @unittest.skipUnless(PYMOL, "requires PyMOL")
    def test_real_autoload_reaches_user_command_offline(self):
        self.start()
        for name in (".pymolrc", ".pymolrc.py"):
            shutil.copyfile(CONFIGS / name, self.home / name)
        (self.home / ".pymolrc.local.pml").write_text("set ray_trace_mode, 2\n")
        env = self.env.copy()
        env.update(
            PYMOLSCRIPTS_OFFLINE="1",
            PYTHONUNBUFFERED="1",
        )
        result = subprocess.run(
            [
                PYMOL,
                "-cqy",
                "-d",
                'print("Startup complete", cmd.get("ray_trace_mode"), cmd.get_color_index("Blues_3_3") >= 0)',
            ],
            check=False,
            cwd=self.home,
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Startup complete 2 True", result.stdout)
        self.assertFalse(self.repo.exists())
