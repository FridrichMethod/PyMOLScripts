"""Tests for the local-edit guard of install.sh and install.ps1.

Each installer checks every selected file before writing. Missing files and dangling
links are replaced. An exact upstream match is left alone and recorded.
Updates accept matches to the record or upstream, known unrecorded historical
pairs and the download-mode legacy fallback, allowing LF or CRLF. Other local edits
stop the run with exit 3 and no writes unless --force (-Force) is given.

Run from the repository root:  python3 -m unittest discover -s tests -v
"""

import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from support import (
    CAN_CHMOD,
    NAMES,
    OLD_MTIME,
    ON_WINDOWS,
    PWSH,
    PYMOL_RUNS,
    REPO,
    SKILLS,
    WINDOWS_POWERSHELL,
    InstallerBase,
    PowerShellRunner,
    ShRunner,
    configs,
    legacy_ref,
    with_skill,
)

BACKUP = re.compile(r"^(\.pymolrc(?:\.py)?)\.local-(\d{14})(?:-\d+)?$")


def historical_pairs():
    """Reconstruct the original config pairs without a Git history or network."""
    fixtures = REPO / "tests" / "fixtures" / "v0.1.0"
    rc = (fixtures / "pymolrc.txt").read_bytes()
    hook = (fixtures / "pymolrc.py.txt").read_bytes()
    pairs = {"v0.1.0": {".pymolrc": rc, ".pymolrc.py": hook}}

    # Keep one LF copy of each file and apply the small historical changes.
    rc = rc.replace(b"ray_trace_depth_factor, 1\n", b"ray_trace_depth_factor, 1.2\n")
    rc = rc.replace(b"ray_trace_fog_start, 0.6", b"ray_trace_fog_start, 0.4")
    rc = rc.replace(b"set transparency, 0.5\n", b"")
    hook = hook.replace(
        b'    js_text = urllib.request.urlopen(url).read().decode("utf-8")\n',
        b"    try:\n"
        b'        js_text = urllib.request.urlopen(url, timeout=5).read().decode("utf-8")\n'
        b"    except Exception as exc:\n"
        b'        print(f"Warning: unable to load ColorBrewer palettes ({exc}). Skipping.")\n'
        b"        return\n",
    )
    pairs["v0.1.1"] = {".pymolrc": rc, ".pymolrc.py": hook}
    rc = rc.replace(b"backface_cull, 1", b"backface_cull, 0")
    pairs["41785ca"] = {".pymolrc": rc, ".pymolrc.py": hook}
    return pairs


class LocalEditContract(InstallerBase):
    """The guard both installers share; a runner mixin says how to run one."""

    def setUp(self):
        super().setUp()
        self.v1 = configs("v1")
        self.v2 = configs("v2")
        self.edited = self.v1[".pymolrc"] + b"set ray_trace_mode, 1\r\n"

    def install_v1_then_publish_v2(self):
        """Install v1 by download (so it is recorded), then publish v2."""
        self.server.publish("testref", self.v1)
        self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.server.publish("testref", self.v2)
        self.server.requests.clear()

    def backups(self, directory):
        return sorted(p for p in directory.iterdir() if BACKUP.match(p.name))

    def override_line(self, result):
        lines = [line for line in result.stderr.decode().splitlines() if self.force_flag in line]
        self.assertTrue(lines, self.describe(result))
        return lines[-1].strip()

    def publish_installers(self):
        """The current installer at main and, at every ref the tests download
        configs from, one from before --force existed, which rejects it."""
        self.server.publish_script("main", self.script_name)
        for ref in ("testref", "oldref"):
            self.server.files[f"/base/{ref}/{self.script_name}"] = self.old_installer

    def override_env(self):
        """self.env with PYMOLSCRIPTS_REF and PYMOLSCRIPTS_BASE_URL pointing
        where the local server publishes nothing, so that a printed override
        line works only when it sets both itself. Unsetting them instead
        would let a broken line fall back to the real base URL."""
        return dict(
            self.env,
            PYMOLSCRIPTS_REF="wrongref",
            PYMOLSCRIPTS_BASE_URL=f"{self.server.base_url}/wrong",
        )

    def run_override(self, line):
        self.publish_installers()
        result = self.run_hint(line, env=self.override_env())
        self.assertEqual(result.returncode, 0, self.describe(result))
        return result

    # --- recording ----------------------------------------------------------

    def test_install_records_what_it_wrote(self):
        self.server.publish("testref", self.v1)
        self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assert_installed(self.prefix, self.v1)
        self.assert_recorded(self.prefix, self.v1)
        self.assert_no_temp_left(self.prefix)
        if not ON_WINDOWS:
            for path in [self.state_root, *self.state_root.rglob("*")]:
                if path.is_dir():
                    mode = stat.S_IMODE(os.stat(path).st_mode)
                    self.assertEqual(mode, 0o700, f"{path}: {oct(mode)}")

    def test_update_replaces_files_matching_the_record(self):
        self.install_v1_then_publish_v2()
        result = self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assert_installed(self.prefix, self.v2)
        self.assert_recorded(self.prefix, self.v2)
        out = result.stdout.decode()
        for name in NAMES:
            self.assertIn(f"updated {self.prefix / name}", out)
        self.assert_no_temp_left(self.prefix)

    def test_deleted_file_is_reinstalled(self):
        self.install_v1_then_publish_v2()
        self.server.publish("testref", self.v1)
        os.remove(self.prefix / ".pymolrc")
        result = self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertEqual(
            result.stdout.decode().splitlines(),
            [f"PyMOLScripts: installed {self.prefix / '.pymolrc'}"],
        )
        self.assert_installed(self.prefix, self.v1)
        self.assert_recorded(self.prefix, self.v1)

    def test_edit_equal_to_upstream_is_recorded_without_rewriting(self):
        self.install_v1_then_publish_v2()
        for name, body in self.v2.items():
            (self.prefix / name).write_bytes(body)
        self.age(*(self.prefix / name for name in NAMES), self.prefix)
        before = self.snapshot(self.prefix)
        result = self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertIn("already current", result.stdout.decode())
        self.assertEqual(self.snapshot(self.prefix), before)
        self.assertEqual(os.stat(self.prefix).st_mtime_ns, OLD_MTIME * 10**9, "wrote into DIR")
        self.assert_recorded(self.prefix, self.v2)

    def test_unrecorded_current_files_are_recorded_without_rewriting(self):
        # Every host the installer reached before the guard existed.
        self.seed(self.prefix, self.v1)
        self.server.publish("testref", self.v1)
        self.age(*(self.prefix / name for name in NAMES), self.prefix)
        before = self.tree(self.prefix)
        result = self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertIn("already current", result.stdout.decode())
        self.assertEqual(self.tree(self.prefix), before, "wrote into DIR")
        self.assert_recorded(self.prefix, self.v1)
        self.assertEqual(self.server.config_requests(legacy_ref(self.script_name)), [])
        records = self.tree(self.state_root)
        self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertEqual(self.tree(self.state_root), records, "rewrote a record")
        self.assertEqual(self.tree(self.prefix), before, "wrote into DIR")

    def test_line_ending_only_change_is_not_an_edit(self):
        # PyMOL's File > Edit pymolrc saves the CRLF configs with LF on a no-op save.
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.v1[".pymolrc"].replace(b"\r", b""))
        self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assert_installed(self.prefix, self.v2)
        self.assert_recorded(self.prefix, self.v2)

    def test_embedded_carriage_return_is_a_local_edit(self):
        self.install_v1_then_publish_v2()
        edited = self.v1[".pymolrc"].replace(b"set ", b"set\r ")
        (self.prefix / ".pymolrc").write_bytes(edited)
        self.stopped(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertEqual((self.prefix / ".pymolrc").read_bytes(), edited)
        self.assert_recorded(self.prefix, self.v1)

    def test_line_ending_only_difference_from_upstream_restores_the_file(self):
        self.server.publish("testref", self.v1)
        self.seed(self.prefix, {name: body.replace(b"\r", b"") for name, body in self.v1.items()})
        result = self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertIn(f"updated {self.prefix / '.pymolrc'}", result.stdout.decode())
        self.assert_installed(self.prefix, self.v1)
        self.assert_recorded(self.prefix, self.v1)

    # --- historical installs and the legacy ref ---------------------------

    def test_unrecorded_historical_pairs_upgrade_without_legacy_downloads(self):
        if self.script_name == "install.sh" and not (shutil.which("sha256sum") or shutil.which("shasum")):
            self.skipTest("recognizing historical pairs needs sha256sum or shasum")
        self.server.publish("testref", self.v2)
        sources = {"checkout": self.checkout(self.v2), "download": self.lone()}
        for version, pair in historical_pairs().items():
            for mode, script in sources.items():
                with self.subTest(version=version, mode=mode):
                    dest = self.root / f"{version}-{mode}"
                    # Original CRLF bytes and PyMOL's LF-only editor save.
                    newline = b"\r\n" if mode == "checkout" else b"\n"
                    self.seed(dest, {k: v.replace(b"\n", newline) for k, v in pair.items()})
                    self.server.requests.clear()
                    self.install(script, self.prefix_flag, str(dest))
                    self.assert_installed(dest, self.v2)
                    self.assert_recorded(dest, self.v2)
                    self.assert_no_temp_left(dest)
                    self.assertEqual(self.server.config_requests(legacy_ref(self.script_name)), [])

    def test_historical_files_must_be_an_intact_unrecorded_pair(self):
        pairs = historical_pairs()
        first, later = pairs["v0.1.0"], pairs["v0.1.1"]
        self.server.publish(legacy_ref(self.script_name), pairs["41785ca"])
        self.server.publish("testref", self.v2)
        cases = {
            "mixed": {".pymolrc": later[".pymolrc"], ".pymolrc.py": first[".pymolrc.py"]},
            "edited": {**later, ".pymolrc.py": later[".pymolrc.py"] + b"# local\n"},
            "embedded-cr": {**first, ".pymolrc.py": first[".pymolrc.py"].replace(b"import json", b"import\r json")},
            "mixed-lines": {**first, ".pymolrc": first[".pymolrc"].replace(b"\n", b"\r\n", 1)},
            "missing": {".pymolrc": first[".pymolrc"]},
            "recorded": first,
            "one-record": first,
        }
        for case, pair in cases.items():
            with self.subTest(case=case):
                dest = self.root / case
                self.seed(dest, pair)
                if case == "recorded":
                    self.write_record(dest, self.v1)
                if case == "one-record":
                    self.write_record(dest, {".pymolrc.py": first[".pymolrc.py"]})
                before, records = self.tree(dest), self.tree(self.state_root)
                self.stopped(self.lone(), self.prefix_flag, str(dest))
                self.assertEqual(self.tree(dest), before)
                self.assertEqual(self.tree(self.state_root), records)

    def test_historical_pair_with_a_symlink_requires_review(self):
        pair = historical_pairs()["v0.1.1"]
        target = self.root / "original"
        target.write_bytes(pair[".pymolrc"])
        self.seed(self.prefix, {".pymolrc.py": pair[".pymolrc.py"]})
        self.symlink(target, self.prefix / ".pymolrc")
        before = self.tree(self.prefix)
        self.stopped(self.checkout(self.v2), self.prefix_flag, str(self.prefix))
        self.assertEqual(self.tree(self.prefix), before)
        self.assertEqual(target.read_bytes(), pair[".pymolrc"])
        self.assertFalse(self.state_root.exists())

    def test_unrecorded_legacy_version_is_updated(self):
        legacy = configs("legacy")
        ref = legacy_ref(self.script_name)
        self.server.publish(ref, legacy)
        self.server.publish("testref", self.v2)
        self.seed(self.prefix, {".pymolrc": legacy[".pymolrc"], ".pymolrc.py": self.v2[".pymolrc.py"]})
        result = self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertEqual(
            result.stdout.decode().splitlines(),
            [f"PyMOLScripts: updated {self.prefix / '.pymolrc'}"],
        )
        self.assert_installed(self.prefix, self.v2)
        self.assert_recorded(self.prefix, self.v2)
        # Only the file that differs from upstream is compared with the legacy ref.
        self.assertEqual(self.server.config_requests(ref), [f"/base/{ref}/configs/.pymolrc"])

    def test_installers_share_one_legacy_ref(self):
        self.assertEqual(legacy_ref("install.sh"), legacy_ref("install.ps1"))

    def test_unrecorded_differing_file_stops(self):
        ref = legacy_ref(self.script_name)
        self.server.publish(ref, configs("legacy"))
        self.server.publish("testref", self.v2)
        self.seed(self.prefix, {".pymolrc": b"my own rc\n", ".pymolrc.py": self.v2[".pymolrc.py"]})
        result = self.stopped(self.lone(), self.prefix_flag, str(self.prefix))
        err = result.stderr.decode()
        self.assertIn(str(self.prefix / ".pymolrc"), err)
        self.assertIn(f"{self.server.base_url}/testref/configs/.pymolrc", err)
        self.assertNotIn(str(self.prefix / ".pymolrc.py"), err)
        self.assertEqual((self.prefix / ".pymolrc").read_bytes(), b"my own rc\n")
        self.assertFalse(self.state_root.exists(), "wrote a record")

    def test_legacy_is_not_fetched_when_a_record_exists(self):
        self.install_v1_then_publish_v2()
        self.server.publish(legacy_ref(self.script_name), self.v1)
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        self.stopped(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertEqual(
            sorted(self.server.requests),
            sorted(f"/base/testref/configs/{name}" for name in NAMES),
        )

    def test_failed_legacy_download_is_an_error(self):
        self.server.publish("testref", self.v2)
        self.seed(self.prefix, {".pymolrc": b"unknown\n"})
        result = self.run_installer(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertIn(legacy_ref(self.script_name), result.stderr.decode())
        self.assertEqual(sorted(p.name for p in self.prefix.iterdir()), [".pymolrc"])
        self.assertEqual((self.prefix / ".pymolrc").read_bytes(), b"unknown\n")
        self.assertFalse(self.state_root.exists(), "wrote a record")
        self.assert_no_temp_left(self.prefix)

    def test_checkout_mode_never_fetches_the_legacy_ref(self):
        self.seed(self.prefix, {".pymolrc": b"unknown\n"})
        self.stopped(self.checkout(self.v2), self.prefix_flag, str(self.prefix))
        self.assertEqual(self.server.requests, [])

    # --- stopping -----------------------------------------------------------

    def test_local_edit_stops_with_exit_3_and_changes_nothing(self):
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        record_dir = self.record_path(self.prefix, NAMES[0]).parent
        self.age(*(self.prefix / name for name in NAMES), self.prefix)
        self.age(*record_dir.iterdir(), record_dir)
        before, records = self.tree(self.prefix), self.tree(self.state_root)
        result = self.stopped(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertEqual(self.tree(self.prefix), before, "wrote into DIR")
        self.assertEqual(self.tree(self.state_root), records, "wrote a record")
        self.assert_no_temp_left(self.prefix)
        err = result.stderr.decode()
        self.assertIn(str(self.prefix / ".pymolrc"), err)
        self.assertNotIn(str(self.prefix / ".pymolrc.py"), err)
        hint = self.edit_hint(result)
        if hint is not None:
            self.assertIn(str(self.record_path(self.prefix, ".pymolrc")), hint)
            self.assertIn(str(self.prefix / ".pymolrc"), hint)
        self.assertIn(str(self.prefix / ".pymolrc.local.pml"), err)
        self.assertIn(self.force_flag, err)

    def edit_hint(self, result):
        """The printed command that shows the one edit, checked to have the
        form this platform gets; None where it gets none (no diff)."""
        hints = [line.split("see the edit: ", 1)[1] for line in result.stderr.decode().splitlines()
                 if "see the edit: " in line]
        if self.script_name == "install.ps1" and ON_WINDOWS:
            form = "Compare-Object "
        elif shutil.which("diff", path=self.env.get("PATH")):
            form = "diff -u "
        else:
            self.assertEqual(hints, [], self.describe(result))
            return None
        self.assertEqual(len(hints), 1, self.describe(result))
        self.assertTrue(hints[0].startswith(form), hints[0])
        return hints[0]

    def test_edit_hint_runs_for_an_emptied_file(self):
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(b"")
        hint = self.edit_hint(self.stopped(self.lone(), self.prefix_flag, str(self.prefix)))
        if hint is None:
            self.skipTest("diff not found")
        result = self.run_hint(hint)
        # diff exits 1 when the files differ; Compare-Object exits 0.
        self.assertIn(result.returncode, (0, 1) if hint.startswith("diff ") else (0,), self.describe(result))
        self.assertEqual(result.stderr, b"", self.describe(result))
        self.assertIn(b"set bg_rgb, v1", result.stdout, self.describe(result))

    def test_each_edited_file_is_named_in_a_short_ascii_message(self):
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        (self.prefix / ".pymolrc.py").write_bytes(b"print('mine')\n")
        result = self.stopped(self.lone(), self.prefix_flag, str(self.prefix))
        err = result.stderr.decode("ascii")  # raises on anything but ASCII
        self.assertLessEqual(len(err.splitlines()), 20, err)
        for name in NAMES:
            self.assertIn(f"{self.prefix / name}\n", err.replace("\r", "") + "\n")

    def test_override_command_carries_prefix_ref_and_base_url(self):
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        result = self.stopped(self.lone(), self.prefix_flag, str(self.prefix))
        line = self.override_line(result)
        for word in (self.prefix_flag, str(self.prefix), "PYMOLSCRIPTS_REF", "testref",
                     "PYMOLSCRIPTS_BASE_URL", self.server.base_url):
            self.assertIn(word, line)
        self.run_override(line)
        self.assert_installed(self.prefix, self.v2)
        self.assert_recorded(self.prefix, self.v2)
        backups = self.backups(self.prefix)
        self.assertEqual([p.read_bytes() for p in backups], [self.edited])

    def check_failed_downloads(self, command, destination):
        # Exercise the complete shell command. The installer alone cannot
        # catch a pipeline or cleanup step that hides a previous failure.
        script = f"/base/main/{self.script_name}"

        # PowerShell itself writes caches under HOME.
        def startup_files():
            return {p.name: p.read_bytes() for p in destination.glob(".pymolrc*")}

        before = startup_files()
        for failure in ("installer 404", "empty installer", "second config 404"):
            with self.subTest(failure=failure):
                self.server.files.clear()
                if failure == "empty installer":
                    self.server.files[script] = b""
                elif failure == "second config 404":
                    self.server.publish_script("main", self.script_name)
                    self.server.publish("testref", {".pymolrc": self.v2[".pymolrc"]})
                result = self.run_hint(command)
                self.assertNotEqual(result.returncode, 0, self.describe(result))
                self.assertEqual(startup_files(), before)
                self.assert_no_temp_left()
                self.assertEqual(list(self.tmpdir.glob("*.ps1")), [])

    def test_readme_download_command_reports_failure_and_installs(self):
        if self.script_name == "install.ps1" and self.exe != PWSH:
            self.skipTest("The README command uses PowerShell 7")
        if self.script_name == "install.sh" and not shutil.which("curl"):
            self.skipTest("The README command uses curl")
        readme = (REPO / "README.md").read_text(encoding="ascii")
        base = "https://raw.githubusercontent.com/FridrichMethod/PyMOLScripts"
        blocks = re.findall(r"```(?:sh|powershell)\n(.*?)\n```", readme, re.DOTALL)
        example = next(block for block in blocks if f"{base}/main/{self.script_name}" in block)
        command = example.replace(base, self.server.base_url)
        self.check_failed_downloads(command, self.home)
        self.server.publish("testref", self.v2)
        result = self.run_hint(command)
        self.assertEqual(result.returncode, 0, self.describe(result))
        self.assert_installed(self.home, self.v2)
        self.assert_recorded(self.home, self.v2)
        (self.home / ".pymolrc").write_bytes(self.edited)
        result = self.run_hint(command)
        self.assertNotEqual(result.returncode, 0, self.describe(result))
        self.assertEqual((self.home / ".pymolrc").read_bytes(), self.edited)

        # The same command, changed as the README says to add the skill.
        if self.script_name == "install.sh":
            phrases = old, new = "sh -s", "sh -s -- --client all"
        else:
            old, new = "-File $f", "-File $f -Client all"
            phrases = old, "-Client all"
        for phrase in phrases:
            self.assertIn(f"`{phrase}`", readme)
        self.assertEqual(command.count(old), 1)
        (self.home / ".pymolrc").write_bytes(self.v2[".pymolrc"])
        self.server.publish("testref", with_skill("v2"))
        result = self.run_hint(command.replace(old, new))
        self.assertEqual(result.returncode, 0, self.describe(result))
        self.assert_installed(self.home, with_skill("v2"))

    def test_printed_override_reports_download_failures_and_preserves_edit(self):
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        result = self.stopped(self.lone(), self.prefix_flag, str(self.prefix))
        self.check_failed_downloads(self.override_line(result), self.prefix)
        self.assert_recorded(self.prefix, self.v1)

    def test_printed_override_keeps_default_ref_in_a_different_shell(self):
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        self.server.publish("main", self.v2)
        env = self.env.copy()
        env.pop("PYMOLSCRIPTS_REF")
        result = self.stopped(self.lone(), self.prefix_flag, str(self.prefix), env=env)
        self.run_override(self.override_line(result))
        self.assert_installed(self.prefix, self.v2)
        self.assertEqual([p.read_bytes() for p in self.backups(self.prefix)], [self.edited])

    def test_override_command_runs_the_current_installer_for_an_old_ref(self):
        # An installer from before this one takes no --force (and before
        # 09544c8 there is none to fetch), so the printed line must fetch the
        # installer from main and only the configs from PYMOLSCRIPTS_REF.
        env = dict(self.env, PYMOLSCRIPTS_REF="oldref")
        self.server.publish("oldref", self.v1)
        self.install(self.lone(), self.prefix_flag, str(self.prefix), env=env)
        self.server.publish("oldref", self.v2)
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        line = self.override_line(self.stopped(self.lone(), self.prefix_flag, str(self.prefix), env=env))
        self.run_override(line)
        self.assert_installed(self.prefix, self.v2)
        self.assert_recorded(self.prefix, self.v2)
        self.assertEqual([p.read_bytes() for p in self.backups(self.prefix)], [self.edited])
        self.assertIn(f"{self.server.base_url}/main/{self.script_name}", line)
        self.assertEqual(self.server.config_requests("main"), [])

    def test_checkout_override_command_names_the_script(self):
        self.install(self.checkout(self.v1, "old"), self.prefix_flag, str(self.prefix))
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        script = self.checkout(self.v2)
        line = self.override_line(self.stopped(script, self.prefix_flag, str(self.prefix)))
        self.assertIn(str(script), line)
        self.assertIn(self.prefix_flag, line)
        self.assertNotIn("PYMOLSCRIPTS_", line)

    # --- --force --------------------------------------------------------------

    def test_force_backs_up_the_edited_file_and_updates(self):
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        self.age(self.prefix / ".pymolrc")
        start = time.strftime("%Y%m%d%H%M%S", time.localtime(time.time() - 2))
        result = self.install(self.lone(), self.prefix_flag, str(self.prefix), self.force_flag)
        end = time.strftime("%Y%m%d%H%M%S", time.localtime(time.time() + 2))
        self.assert_installed(self.prefix, self.v2)
        self.assert_recorded(self.prefix, self.v2)
        backups = self.backups(self.prefix)
        self.assertEqual(len(backups), 1, backups)
        backup = backups[0]
        name, stamp = BACKUP.match(backup.name).groups()
        self.assertEqual(name, ".pymolrc")
        self.assertTrue(start <= stamp <= end, (start, stamp, end))
        self.assertIsNone(PYMOL_RUNS.search(backup.name), "PyMOL would run the backup")
        self.assertEqual(backup.read_bytes(), self.edited)
        self.assertIn(str(backup), result.stdout.decode())

    def test_force_backup_name_gets_a_suffix_when_taken(self):
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        now = time.time()
        taken = [
            self.prefix / (".pymolrc.local-" + time.strftime("%Y%m%d%H%M%S", time.localtime(now + s)))
            for s in range(-1, 60)
        ]
        for path in taken:
            path.write_bytes(b"taken\n")
        self.install(self.lone(), self.prefix_flag, str(self.prefix), self.force_flag)
        self.assert_installed(self.prefix, self.v2)
        for path in taken:
            self.assertEqual(path.read_bytes(), b"taken\n", f"{path} was overwritten")
        new = [p for p in self.backups(self.prefix) if p not in taken]
        self.assertEqual(len(new), 1, new)
        self.assertRegex(new[0].name, r"\.local-\d{14}-\d+$")
        self.assertEqual(new[0].read_bytes(), self.edited)

    def test_force_with_nothing_edited_makes_no_backup(self):
        self.install_v1_then_publish_v2()
        self.install(self.lone(), self.prefix_flag, str(self.prefix), self.force_flag)
        self.assert_installed(self.prefix, self.v2)
        self.assert_no_temp_left(self.prefix)

    def test_link_to_unknown_content_stops(self):
        self.install_v1_then_publish_v2()
        target = self.root / "mine.pml"
        target.write_bytes(b"my own rc\n")
        os.remove(self.prefix / ".pymolrc")
        self.symlink(str(target), str(self.prefix / ".pymolrc"))
        before = self.tree(self.prefix)
        result = self.stopped(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertIn(str(self.prefix / ".pymolrc"), result.stderr.decode())
        self.assertEqual(self.tree(self.prefix), before)
        self.assertEqual(target.read_bytes(), b"my own rc\n")

    def test_force_replaces_that_link_and_leaves_its_target(self):
        self.install_v1_then_publish_v2()
        target = self.root / "mine.pml"
        target.write_bytes(b"my own rc\n")
        os.remove(self.prefix / ".pymolrc")
        self.symlink(str(target), str(self.prefix / ".pymolrc"))
        result = self.install(self.lone(), self.prefix_flag, str(self.prefix), self.force_flag)
        self.assert_installed(self.prefix, self.v2)
        self.assertEqual(target.read_bytes(), b"my own rc\n")
        self.assertEqual(self.backups(self.prefix), [])
        self.assertIn("target", result.stdout.decode())

    # --- the agent skill ----------------------------------------------------

    def client_args(self, client="all"):
        return (self.client_flag, client, self.prefix_flag, str(self.prefix))

    def install_old_skill_then_publish_new(self):
        self.server.publish("testref", with_skill("v1"))
        self.install(self.lone(), *self.client_args())
        self.server.publish("testref", with_skill("v2"))
        self.server.requests.clear()

    def test_edit_of_any_selected_file_stops_everything(self):
        self.install_old_skill_then_publish_new()
        for name, body in with_skill("v1").items():
            with self.subTest(name=name):
                path = self.prefix / name
                path.write_bytes(body + b"mine\n")
                before = self.tree(self.prefix), self.tree(self.state_root)
                result = self.stopped(self.lone(), *self.client_args())
                self.assertEqual((self.tree(self.prefix), self.tree(self.state_root)), before)
                err = result.stderr.decode()
                edited = [line for line in err.splitlines() if line.startswith("  edited: ")]
                self.assertEqual(edited, [f"  edited: {path}"])
                hint = self.edit_hint(result)
                if hint is not None:
                    self.assertIn(str(self.record_path(self.prefix, name)), hint)
                # Each kind of file gets only the advice that works for it.
                self.assertEqual(".pymolrc.local.pml" in err, name in NAMES, err)
                self.assertEqual("configs/" in err, name in NAMES, err)
                self.assertEqual("skills/pymol-figures/ in" in err, name not in NAMES, err)
                self.assertIn(f"{self.client_flag} all", self.override_line(result))
                path.write_bytes(body)

    def test_message_for_every_file_edited_stays_short(self):
        self.install_old_skill_then_publish_new()
        for name in with_skill("v1"):
            (self.prefix / name).write_bytes(b"mine\n")
        err = self.stopped(self.lone(), *self.client_args()).stderr.decode("ascii")
        self.assertLessEqual(len(err.splitlines()), 20, err)
        for word in (*(str(self.prefix / name) for name in with_skill("v1")),
                     ".pymolrc.local.pml", "skills/pymol-figures/ in"):
            self.assertIn(word, err)

    def test_unrecorded_skill_that_differs_stops_without_a_legacy_download(self):
        # The rc files are a known pair; that says nothing about the skill.
        self.server.publish("testref", with_skill("v2"))
        self.seed(self.prefix, historical_pairs()["v0.1.1"])
        self.seed(self.prefix, {SKILLS["claude"][0]: b"my own skill\n"})
        before = self.tree(self.prefix)
        result = self.stopped(self.lone(), *self.client_args())
        self.assertIn(f"edited: {self.prefix / SKILLS['claude'][0]}", result.stderr.decode())
        self.assertIn(
            f"{self.server.base_url}/testref/skills/pymol-figures/SKILL.md", result.stderr.decode()
        )
        self.assertEqual(self.tree(self.prefix), before)
        self.assertFalse(self.state_root.exists(), "wrote a record")
        self.assertEqual(
            [p for p in self.server.requests if legacy_ref(self.script_name) in p and "skills" in p], []
        )

    def test_historical_pair_upgrades_together_with_the_skill(self):
        self.seed(self.prefix, historical_pairs()["v0.1.0"])
        files = with_skill("v2")
        self.install(self.checkout(files), *self.client_args())
        self.assert_holds(self.prefix, files)

    def test_unrecorded_current_skill_is_recorded_without_rewriting(self):
        files = with_skill("v1")
        self.seed(self.prefix, files)
        before = self.tree(self.prefix)
        self.install(self.checkout(files), *self.client_args())
        self.assertEqual(self.tree(self.prefix), before)
        self.assert_recorded(self.prefix, files)

    def check_force_replaces_an_edited_skill(self, script):
        for client, names in SKILLS.items():
            for name in names:
                with self.subTest(client=client, name=name):
                    shutil.rmtree(self.prefix, ignore_errors=True)
                    self.write_record(self.prefix, with_skill("v1"))
                    self.seed(self.prefix, {**with_skill("v1", client), name: b"mine\n"})
                    line = self.override_line(self.stopped(script, *self.client_args(client)))
                    self.run_override(line)
                    files = with_skill("v2", client)
                    self.assert_installed(self.prefix, files)
                    path = self.prefix / name
                    backups = list(path.parent.glob(f"{path.name}.local-*"))
                    self.assertEqual([p.read_bytes() for p in backups], [b"mine\n"])
                    self.assertRegex(backups[0].name, r"\.local-\d{14}$")
                    self.assertEqual(
                        self.files_in(self.prefix),
                        {*files, backups[0].relative_to(self.prefix).as_posix()},
                    )
                    self.assert_no_temp_left()

    def test_printed_override_replaces_an_edited_skill_after_download(self):
        self.server.publish("testref", with_skill("v2"))
        self.check_force_replaces_an_edited_skill(self.lone())

    def test_printed_override_replaces_an_edited_skill_from_a_checkout(self):
        self.check_force_replaces_an_edited_skill(self.checkout(with_skill("v2")))

    def test_linked_skill_file_is_replaced_and_its_target_left(self):
        self.install_old_skill_then_publish_new()
        path, target = self.prefix / SKILLS["claude"][0], self.root / "mine.md"
        target.write_bytes(b"mine\n")
        os.remove(path)
        self.symlink(str(target), str(path))
        self.stopped(self.lone(), *self.client_args())
        self.install(self.lone(), *self.client_args(), self.force_flag)
        self.assert_holds(self.prefix, with_skill("v2"))
        self.assertEqual(target.read_bytes(), b"mine\n")

    # --- write order and failures -----------------------------------------

    def test_unwritable_record_dir_is_an_error_before_any_rename(self):
        self.state_root.parent.mkdir(parents=True, exist_ok=True)
        self.state_root.write_bytes(b"not a directory\n")
        self.server.publish("testref", self.v1)
        result = self.run_installer(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertIn(str(self.state_root), result.stderr.decode())
        self.assertFalse(self.prefix.exists(), "wrote into DIR")
        self.assert_no_temp_left()

    def test_record_that_is_a_directory_is_an_error(self):
        self.server.publish("testref", self.v1)
        self.record_path(self.prefix, ".pymolrc.py").mkdir(parents=True)
        result = self.run_installer(self.lone(), self.prefix_flag, str(self.prefix))
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertFalse(self.prefix.exists(), "wrote into DIR")

    def locked(self, directory, mode):
        """Give `directory` a mode that keeps the installer from writing there."""
        os.chmod(directory, mode)
        self.addCleanup(os.chmod, directory, 0o700)

    @unittest.skipUnless(CAN_CHMOD, "needs POSIX permissions and a non-root user")
    def test_unwritable_records_replace_nothing(self):
        # A file replaced without its record would look edited to a later run.
        self.install_old_skill_then_publish_new()
        for name in (NAMES[0], SKILLS["claude"][0]):
            with self.subTest(name=name):
                record_dir = self.record_path(self.prefix, name).parent
                self.locked(record_dir, 0o500)
                result = self.run_installer(self.lone(), *self.client_args())
                os.chmod(record_dir, 0o700)
                self.assertEqual(result.returncode, 1, self.describe(result))
                self.assertIn(str(record_dir), result.stderr.decode())
                self.assert_holds(self.prefix, with_skill("v1"))
        self.install(self.lone(), *self.client_args())
        self.assert_holds(self.prefix, with_skill("v2"))

    @unittest.skipUnless(CAN_CHMOD, "needs POSIX permissions and a non-root user")
    def test_unwritable_skill_directory_replaces_nothing(self):
        for name in SKILLS["claude"] + SKILLS["codex"][1:]:
            for mode in (0o555, 0o444, 0):
                with self.subTest(name=name, mode=oct(mode)):
                    shutil.rmtree(self.prefix, ignore_errors=True)
                    shutil.rmtree(self.state_root, ignore_errors=True)
                    self.install_old_skill_then_publish_new()
                    skill = (self.prefix / name).parent
                    self.locked(skill, mode)
                    result = self.run_installer(self.lone(), *self.client_args())
                    os.chmod(skill, 0o700)
                    self.assertEqual(result.returncode, 1, self.describe(result))
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(str(skill), result.stderr.decode())
                    self.assert_holds(self.prefix, with_skill("v1"))
                    # Nothing looks edited to a later version, with or without
                    # the skill, whether or not the directory is writable yet.
                    os.chmod(skill, mode)
                    self.server.publish("testref", with_skill("v3"))
                    self.install(self.lone(), self.prefix_flag, str(self.prefix))
                    self.assert_installed(self.prefix, configs("v3"))
                    os.chmod(skill, 0o700)
                    self.install(self.lone(), *self.client_args())
                    self.assert_holds(self.prefix, with_skill("v3"))

    @unittest.skipUnless(CAN_CHMOD, "needs POSIX permissions and a non-root user")
    def test_unwritable_directory_stops_a_first_install_too(self):
        skill = (self.prefix / SKILLS["claude"][0]).parent
        skill.mkdir(parents=True)
        self.locked(skill, 0o555)
        self.server.publish("testref", with_skill("v1"))
        result = self.run_installer(self.lone(), *self.client_args())
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertEqual(self.files_in(self.prefix), set())
        self.assertEqual(self.files_in(self.state_root), set())
        self.server.publish("testref", with_skill("v2"))
        self.install(self.lone(), self.prefix_flag, str(self.prefix))
        self.assert_installed(self.prefix, configs("v2"))

    def assert_stopped_part_way(self, replaced, kept):
        """Every file in `replaced` is v2 and the rest v1, each with its own
        record, so that after `kept` is restored v3 finds no edit."""
        files = {**with_skill("v1"), **{name: with_skill("v2")[name] for name in replaced}}
        self.assert_recorded(self.prefix, files)
        self.assert_installed(self.prefix, {k: v for k, v in files.items() if k not in kept})
        self.seed(self.prefix, {name: files[name] for name in kept})
        result = self.install(self.checkout(with_skill("v3"), "v3"), *self.client_args())
        self.assertEqual(len(result.stdout.decode().splitlines()), len(files))
        self.assert_installed(self.prefix, with_skill("v3"))
        self.assert_recorded(self.prefix, with_skill("v3"))

    # --- separate mounts ------------------------------------------------------

    def check_volume(self, before, *options, backups=()):
        """Update from v1 to v2 with .claude on a volume of its own, where the
        skill file is what `before(path)` made it."""
        volume = self.root / "volume"
        path = volume / SKILLS["claude"][0].split("/", 1)[1]
        for top in (self.prefix, self.state_root, volume):
            shutil.rmtree(top, ignore_errors=True)
        path.parent.mkdir(parents=True)
        (self.prefix / ".claude").mkdir(parents=True)
        self.write_record(self.prefix, with_skill("v1"))
        self.seed(self.prefix, with_skill("v1", "codex"))
        before(path)
        result = self.run_with_volume(
            volume, self.prefix / ".claude", self.lone(), *self.client_args(), *options
        )
        self.assertEqual(result.returncode, 0, self.describe(result))
        files = with_skill("v2")
        self.assert_installed(self.prefix, with_skill("v2", "codex"))
        self.assert_recorded(self.prefix, files)
        self.assertFalse(path.is_symlink())
        self.assertEqual(path.read_bytes(), files[SKILLS["claude"][0]])
        self.assert_nothing_staged(self.prefix)
        self.assert_nothing_staged(volume)
        found = [p.read_bytes() for p in path.parent.glob("SKILL.md.local-*")]
        self.assertEqual(found, list(backups))
        return result

    def test_skill_on_a_separate_mount_is_replaced_by_rename(self):
        self.server.publish("testref", with_skill("v2"))
        old = with_skill("v1")[SKILLS["claude"][0]]
        mine = self.root / "mine.md"
        with self.subTest("missing"):
            self.check_volume(lambda path: None)
        with self.subTest("installed before"):
            self.check_volume(lambda path: path.write_bytes(old))
        with self.subTest("edited"):
            self.check_volume(
                lambda path: path.write_bytes(b"mine\n"), self.force_flag, backups=[b"mine\n"]
            )
        for body, options in ((old, ()), (b"my own skill\n", (self.force_flag,))):
            with self.subTest("link", body=body):
                mine.write_bytes(body)
                result = self.check_volume(lambda path: self.symlink(str(mine), str(path)), *options)
                self.assertIn("its target is untouched", result.stdout.decode())
                self.assertEqual(mine.read_bytes(), body, "wrote through the link")
        with self.subTest("dangling link"):
            mine.unlink()
            self.check_volume(lambda path: self.symlink(str(mine), str(path)))
            self.assertFalse(mine.exists(), "created the target of a dangling link")


@unittest.skipIf(ON_WINDOWS, "install.sh is the POSIX installer")
class ShLocalEditTests(ShRunner, LocalEditContract, unittest.TestCase):
    # What every install.sh before --force existed does with it.
    old_installer = (
        b"#!/bin/sh\n"
        b"for arg; do\n"
        b"    case $arg in --force) echo \"install.sh: unknown option: $arg\" >&2; exit 2 ;; esac\n"
        b"done\n"
    )

    def run_hint(self, line, env=None):
        return subprocess.run(
            ["/bin/sh", "-c", line], check=False, env=env or self.env, stdin=subprocess.DEVNULL,
            capture_output=True, timeout=180,
        )

    def wrapped_path(self, body, *tools):
        """A PATH on which each of `tools` first runs the sh code `body`, with
        $last its last argument, $real_ln the real ln and $done a file that
        does not exist yet, then the real tool, unless `body` exits."""
        bindir = self.root / "wrapped"
        bindir.mkdir()
        real_ln = shutil.which("ln", path=self.env["PATH"])
        for tool in tools:
            real = shutil.which(tool, path=self.env["PATH"])
            if real is None or real_ln is None:
                self.skipTest(f"{tool} or ln not found")
            script = bindir / tool
            script.write_text(
                "#!/bin/sh\n"
                f"real_ln='{real_ln}' done='{self.root}/wrapped.done'\n"
                'for last; do :; done\n'
                f"{body}\n"
                f"exec '{real}' \"$@\"\n"
            )
            script.chmod(0o755)
        return f"{bindir}{os.pathsep}{self.env['PATH']}"

    def test_partial_record_read_stops_before_updating_either_file(self):
        self.install_v1_then_publish_v2()
        partial = 'if [ "$last" = "$BAD_RECORD" ]; then echo " 70 72"; exit 1; fi'
        env = dict(
            self.env,
            PATH=self.wrapped_path(partial, "od"),
            BAD_RECORD=str(self.record_path(self.prefix, ".pymolrc.py")),
        )
        result = self.run_installer(self.lone(), "--prefix", str(self.prefix), env=env)
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assert_installed(self.prefix, self.v1)
        self.assert_recorded(self.prefix, self.v1)

    def run_while(self, body, tool, rc="v1"):
        """Update from v1 to v2, both from checkouts, with `tool` wrapped to
        run `body` first. The installer gets a process group of its own, so
        `body` can signal it and all it started with kill ... 0. `rc` is the
        version in DIR/.pymolrc, whose record says v1."""
        for leftover in ("v1", "next", "wrapped", "prefix", "state"):
            shutil.rmtree(self.root / leftover, ignore_errors=True)
        self.install(self.checkout(with_skill("v1"), "v1"), *self.client_args())
        self.seed(self.prefix, {".pymolrc": configs(rc)[".pymolrc"]})
        script = self.checkout(with_skill("v2"), "next")
        env = dict(self.env, PATH=self.wrapped_path(body, tool))

        def default_signals():  # a shell cannot trap what was ignored when it started
            for name in ("HUP", "INT", "QUIT", "TERM"):
                signal.signal(getattr(signal, f"SIG{name}"), signal.SIG_DFL)

        return self.run_installer(
            script, *self.client_args(), env=env,
            start_new_session=True, preexec_fn=default_signals,
        )

    def test_failure_part_way_leaves_records_that_match(self):
        claude = SKILLS["claude"][0]
        result = self.run_while(
            f"case $last in */.agents/*/openai.yaml) echo mine >'{self.prefix / claude}' ;; esac", "mv"
        )
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertIn("changed while installing", result.stderr.decode())
        self.assertEqual((self.prefix / claude).read_bytes(), b"mine\n")
        self.assert_nothing_staged(self.prefix)
        self.assert_stopped_part_way((*NAMES, *SKILLS["codex"]), [claude])

    def test_kill_part_way_leaves_records_that_match(self):
        # Killed before the third file is renamed: the first two have records.
        result = self.run_while(
            f"case $last in '{self.prefix}/.agents/'*) kill -9 0 ;; esac", "mv"
        )
        self.assertEqual(result.returncode, -9, self.describe(result))
        for top in (self.prefix, self.state_root):  # nothing could clean up
            for left in [*top.rglob(".pymolscripts-install*"), *top.rglob(".record.*")]:
                shutil.rmtree(left) if left.is_dir() else left.unlink()
        self.assert_stopped_part_way(NAMES, [])

    def test_signal_while_staging_replaces_nothing_and_leaves_nothing(self):
        for name in ("HUP", "INT", "QUIT", "TERM"):
            with self.subTest(signal=name):
                result = self.run_while(
                    f"case $last in */next/skills/*/openai.yaml) kill -s {name} 0 ;; esac", "cat"
                )
                self.assertEqual(result.returncode, 1, self.describe(result))
                self.assertEqual(result.stdout, b"")
                self.assert_holds(self.prefix, with_skill("v1"))

    def test_signal_while_replacing_does_not_separate_a_file_from_its_record(self):
        result = self.run_while(
            "[ -e \"$done\" ] || { : >\"$done\"; kill -s TERM 0; kill -s INT 0; kill -s QUIT 0; }", "mv"
        )
        self.assertEqual(result.returncode, 0, self.describe(result))
        self.assertTrue((self.root / "wrapped.done").exists())
        self.assert_holds(self.prefix, with_skill("v2"))

    def test_paths_in_exported_variables_are_never_cleaned_up(self):
        # The caller may export a name that the script uses for a temporary
        # path, and not every run gets to set all of them.
        kept = []
        env = dict(self.env)
        for slot in ("", "rc_", "py_", "cx_", "cy_", "cl_"):
            for variable in ("work", "partial", "stage"):
                directory = self.root / "theirs" / (slot + variable)
                kept.append(directory / "file")
                self.seed(directory, {"file": b"theirs\n"})
                env[slot + variable] = str(directory if variable != "partial" else kept[-1])
        self.server.publish("testref", configs("v1"))
        script = self.checkout(with_skill("v1"))
        for case, code, args in (
            ("install", 0, (script,)),
            ("current", 0, (script,)),
            ("codex", 0, (script, "--client", "codex")),
            ("claude", 0, (script, "--client", "claude")),
            ("failed download", 1, (self.lone(), "--client", "all")),
            ("edit", 3, (script,)),
        ):
            with self.subTest(case):
                if case == "edit":
                    self.seed(self.prefix, {".pymolrc": b"mine\n"})
                result = self.run_installer(*args, "--prefix", str(self.prefix), env=env)
                self.assertEqual(result.returncode, code, self.describe(result))
                self.assertEqual([path for path in kept if not path.exists()], [])

    def test_reader_that_stops_reading_does_not_stop_the_update(self):
        self.install(self.checkout(with_skill("v1"), "v1"), *self.client_args())
        script = self.checkout(with_skill("v2"), "next")
        read, write = os.pipe()
        os.close(read)
        try:
            result = subprocess.run(
                self.command(script, list(self.client_args())), env=self.env,
                stdin=subprocess.DEVNULL, stdout=write, stderr=subprocess.PIPE, timeout=180,
            )
        finally:
            os.close(write)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_holds(self.prefix, with_skill("v2"))

    def test_source_that_changes_after_it_was_read_is_not_recorded(self):
        # A git pull while the installer runs; mktemp is first called after
        # classify. A record newer than the file would make it look edited.
        rc = self.root / "next" / "configs" / ".pymolrc"
        pull = f"[ -e '{rc}.old' ] || {{ cp '{rc}' '{rc}.old'; echo newer >>'{rc}'; }}"
        for version in ("v1", "v2"):  # an update, and a current file to record
            with self.subTest(rc=version):
                result = self.run_while(pull, "mktemp", rc=version)
                self.assertEqual(result.returncode, 1, self.describe(result))
                self.assertIn(f"{rc} changed while installing", result.stderr.decode())
                self.assert_installed(
                    self.prefix, {**with_skill("v1"), ".pymolrc": configs(version)[".pymolrc"]}
                )
                self.assert_recorded(self.prefix, with_skill("v1"))
                self.assert_nothing_staged(self.prefix)

    def test_every_backup_is_made_before_the_first_replacement(self):
        claude = SKILLS["claude"][0]
        self.install_old_skill_then_publish_new()
        self.seed(self.prefix, {".pymolrc": b"mine\n", claude: b"mine\n"})
        refuse = "case $last in */.claude/*) echo 'ln: no hard links here' >&2; exit 1 ;; esac"
        env = dict(self.env, PATH=self.wrapped_path(refuse, "ln"))
        result = self.run_installer(self.lone(), *self.client_args(), "--force", env=env)
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertIn(f"hard links in {(self.prefix / claude).parent} ", result.stderr.decode())
        self.assert_installed(
            self.prefix, {**with_skill("v1"), ".pymolrc": b"mine\n", claude: b"mine\n"}
        )
        self.assert_recorded(self.prefix, with_skill("v1"))
        self.assert_nothing_staged(self.prefix)

    def test_client_directory_replaced_by_a_link_meanwhile_is_not_written_through(self):
        # od plays another user right after the preflight; mv does so between
        # the first rename and the skill's.
        victim = self.root / "victim"
        victim.mkdir()
        skill = self.prefix / ".claude" / "skills"
        plant = (
            f"[ -e \"$done\" ] || {{ : >\"$done\"; /bin/mv '{skill}' '{self.root}/moved';"
            f" \"$real_ln\" -s '{victim}' '{skill}'; }}"
        )
        for tool in ("od", "mv"):
            with self.subTest(tool=tool):
                for leftover in (self.prefix, self.state_root, self.root / "moved",
                                 self.root / "wrapped", self.root / "old"):
                    shutil.rmtree(leftover, ignore_errors=True)
                (self.root / "wrapped.done").unlink(missing_ok=True)
                self.install(self.checkout(with_skill("v1"), "old"), *self.client_args())
                (self.prefix / SKILLS["claude"][0]).unlink()
                script = self.checkout(with_skill("v2"), tool)
                env = dict(self.env, PATH=self.wrapped_path(plant, tool))
                result = self.run_installer(script, *self.client_args(), env=env)
                self.assertEqual(result.returncode, 1, self.describe(result))
                self.assertIn(str(self.prefix / ".claude" / "skills"), result.stderr.decode())
                self.assertEqual(list(victim.iterdir()), [])
                self.assertEqual(list(self.prefix.glob(".pymolscripts-install*")), [])
                self.assert_installed(self.prefix, configs("v1" if tool == "od" else "v2"))

    def force_while_a_link_is_planted(self, victim):
        """Run --force while another user who can write to DIR (--prefix in a
        group directory) plants a link to `victim` at the backup name between
        the check that it is free and the copy: cp and ln play that user and
        win, the first one asked to write a name directly in DIR finding the
        link there. Check the backup and return the run."""
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        plant = (
            f"case ${{last#'{self.prefix}'/}} in\n"
            '    "$last" | */*) ;;\n'
            f"    *) [ -e \"$done\" ] || {{ : >\"$done\"; \"$real_ln\" -s '{victim}' \"$last\"; }} ;;\n"
            "esac"
        )
        env = dict(self.env, PATH=self.wrapped_path(plant, "cp", "ln"))
        result = self.install(self.lone(), "--prefix", str(self.prefix), "--force", env=env)
        self.assertTrue((self.root / "wrapped.done").exists(), "nothing was planted")
        self.assert_installed(self.prefix, self.v2)
        planted = [p for p in self.backups(self.prefix) if p.is_symlink()]
        self.assertEqual([os.readlink(p) for p in planted], [str(victim)])
        backups = [p for p in self.backups(self.prefix) if not p.is_symlink()]
        self.assertEqual([p.read_bytes() for p in backups], [self.edited])
        self.assertTrue(backups[0].is_file())
        self.assertIn(f"kept the edited file as {backups[0]})", result.stdout.decode())
        return result

    def test_force_backup_never_writes_through_a_link_planted_meanwhile(self):
        victim = self.root / "victim"
        victim.write_bytes(b"the runner's own file\n")
        self.force_while_a_link_is_planted(victim)
        self.assertEqual(victim.read_bytes(), b"the runner's own file\n", "wrote through the planted link")

    def test_force_backup_skips_a_directory_link_planted_meanwhile(self):
        # ln given a directory, or a link to one, links into it instead.
        victim = self.root / "victim"
        victim.mkdir()
        (victim / ".pymolrc.local").write_bytes(b"the runner's own file\n")
        self.force_while_a_link_is_planted(victim)
        self.assertEqual(sorted(p.name for p in victim.iterdir()), [".pymolrc.local"])
        self.assertEqual((victim / ".pymolrc.local").read_bytes(), b"the runner's own file\n")

    def test_force_backup_takes_no_name_that_ln_linked_into(self):
        # When that directory has no entry of the copy's name, ln succeeds
        # without making the backup name a file of ours: the next name is used.
        victim = self.root / "victim"
        victim.mkdir()
        self.force_while_a_link_is_planted(victim)

    def test_force_without_hard_links_changes_nothing(self):
        # The backup is linked into DIR, which needs a file system with hard
        # links; without them --force stops before anything is replaced.
        # .pymolrc.py is edited and comes second, so .pymolrc, which is only
        # updated, would be replaced first if backups were made in turn.
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc.py").write_bytes(b"print('mine')\r\n")
        record_dir = self.record_path(self.prefix, NAMES[0]).parent
        self.age(*(self.prefix / name for name in NAMES))
        self.age(*record_dir.iterdir(), record_dir)

        def entries():  # a directory's mtime shows what was staged in it
            return [
                {k: v for k, v in self.tree(top).items() if not (top / k).is_dir()}
                for top in (self.prefix, self.state_root)
            ]

        before = entries()
        refuse = 'echo "ln: failed to create hard link \'$last\': Operation not permitted" >&2; exit 1'
        env = dict(self.env, PATH=self.wrapped_path(refuse, "ln"))
        result = self.run_installer(self.lone(), "--prefix", str(self.prefix), "--force", env=env)
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertIn("hard link", result.stderr.decode())
        self.assertEqual(entries(), before, "changed DIR or a record")
        self.assert_no_temp_left(self.prefix)

    def test_record_dir_defaults_to_home_local_state(self):
        env = {k: v for k, v in self.env.items() if k != "XDG_STATE_HOME"}
        self.server.publish("testref", self.v1)
        self.install(self.lone(), env=env)
        record = self.home / ".local" / "state" / "pymolscripts" / "installed"
        record = record.joinpath(*str(self.home).strip("/").split("/"), ".pymolrc")
        self.assertEqual(record.read_bytes(), self.v1[".pymolrc"])
        self.assertFalse(self.state_root.exists())

    def test_relative_xdg_state_home_is_ignored(self):
        env = dict(self.env, XDG_STATE_HOME="relative/state")
        self.server.publish("testref", self.v1)
        self.install(self.lone(), self.prefix_flag, str(self.prefix), env=env, cwd=self.root)
        self.assertFalse((self.root / "relative").exists())
        self.assertTrue((self.home / ".local" / "state" / "pymolscripts").is_dir())

    def test_unset_home_needs_xdg_state_home_for_the_record(self):
        env = {k: v for k, v in self.env.items() if k not in ("HOME", "XDG_STATE_HOME")}
        result = self.run_installer(self.checkout(self.v1), self.prefix_flag, str(self.prefix), env=env)
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertIn("XDG_STATE_HOME", result.stderr.decode())
        self.assertFalse(self.prefix.exists())
        env["XDG_STATE_HOME"] = str(self.xdg_state)
        self.install(self.checkout(self.v1, "again"), self.prefix_flag, str(self.prefix), env=env)
        self.assert_recorded(self.prefix, self.v1)

    @unittest.skipUnless(PWSH, "pwsh not found")
    def test_sh_and_pwsh_share_the_record(self):
        # Installed with sh, then run with pwsh: pwsh finds sh's record.
        self.install_v1_then_publish_v2()
        (self.prefix / ".pymolrc").write_bytes(self.edited)
        pwsh = PowerShellRunner()
        pwsh.exe = PWSH
        script = self.root / "pwsh" / "install.ps1"
        script.parent.mkdir()
        shutil.copy2(REPO / "install.ps1", script)

        def run_pwsh(*args):
            return subprocess.run(
                pwsh.command(script, ["-Prefix", str(self.prefix), *args]),
                check=False, env=self.env, stdin=subprocess.DEVNULL, capture_output=True, timeout=180,
            )

        result = run_pwsh()
        self.assertEqual(result.returncode, 3, self.describe(result))
        (self.prefix / ".pymolrc").write_bytes(self.v1[".pymolrc"])
        result = run_pwsh()
        self.assertEqual(result.returncode, 0, self.describe(result))
        self.assert_installed(self.prefix, self.v2)
        self.assert_recorded(self.prefix, self.v2)

        # Both keep the skill's records in the same place, too.
        files = with_skill("v2")
        self.install(self.checkout(files), *self.client_args())
        (self.prefix / SKILLS["codex"][1]).write_bytes(b"mine\n")
        self.server.publish("testref", files)
        result = run_pwsh("-Client", "all")
        self.assertEqual(result.returncode, 3, self.describe(result))
        self.assertIn(f"edited: {self.prefix / SKILLS['codex'][1]}", result.stderr.decode())


class PowerShellLocalEditContract(PowerShellRunner, LocalEditContract):
    # What every install.ps1 before -Force existed does with it.
    old_installer = (
        b"foreach ($a in $args) {\n"
        b"    if ($a -eq '-Force') { [Console]::Error.WriteLine(\"install.ps1: unknown option: $a\"); exit 2 }\n"
        b"}\n"
    )

    def run_hint(self, line, env=None):
        return subprocess.run(
            [self.exe, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", line],
            check=False, env=env or self.env, stdin=subprocess.DEVNULL, capture_output=True, timeout=180,
        )

    def run_probe(self, code, *args):
        """Run the PowerShell `code` with `args` as $args; return its stdout."""
        probe = self.root / "probe.ps1"
        probe.write_text(code, encoding="utf-8-sig")  # 5.1 reads BOM-less scripts as ANSI
        result = subprocess.run(
            [self.exe, "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
             "-File", str(probe), *map(str, args)],
            check=False, env=self.env, stdin=subprocess.DEVNULL, capture_output=True, timeout=180,
        )
        self.assertEqual(result.returncode, 0, self.describe(result))
        return result.stdout.decode().strip()

    def parse(self, line):
        """How PowerShell parses `line`: (errors, statements, commands)."""
        src = self.root / "line.txt"
        src.write_text(line, encoding="utf-8-sig")
        out = self.run_probe(
            "$tokens = $null; $errors = $null\n"
            "$ast = [Management.Automation.Language.Parser]::ParseInput(\n"
            "    [IO.File]::ReadAllText($args[0]), [ref]$tokens, [ref]$errors)\n"
            "$commands = $ast.FindAll({ $args[0] -is [Management.Automation.Language.CommandAst] }, $true)\n"
            "[Console]::Out.WriteLine(\"$(@($errors).Count) $($ast.EndBlock.Statements.Count) $(@($commands).Count)\")\n",
            src,
        )
        return tuple(int(n) for n in out.split())

    # A directory name that ends a PowerShell single-quoted string at U+2019
    # unless the quoting doubles it, and then injects a command.
    ODD = "John\u2019s PyMOL \u2019; Write-Output INJECTED; \u2019"

    @unittest.skipIf(ON_WINDOWS, "redirected Windows console output is not UTF-8")
    def test_printed_checkout_commands_quote_every_single_quote(self):
        # PowerShell ends a single-quoted string at U+2018, U+2019, U+201A
        # and U+201B as well as at U+0027.
        prefix = self.root / f"prefix {self.ODD}"
        self.install(self.checkout(self.v1, f"old {self.ODD}"), self.prefix_flag, str(prefix))
        (prefix / ".pymolrc").write_bytes(self.edited)
        script = self.checkout(self.v2, f"new {self.ODD}")
        result = self.stopped(script, self.prefix_flag, str(prefix))
        line = self.override_line(result)
        self.assertEqual(self.parse(line), (0, 1, 1), line)
        hints = [s.split("see the edit: ", 1)[1] for s in result.stderr.decode().splitlines() if "see the edit: " in s]
        self.assertEqual(len(hints), 1, self.describe(result))
        self.assertEqual(self.parse(hints[0])[:2], (0, 1), hints[0])
        run = self.run_override(line)
        self.assertNotIn("INJECTED", (run.stdout + run.stderr).decode().split(), "ran the injected command")
        self.assert_installed(prefix, self.v2)
        self.assertEqual([p.read_bytes() for p in self.backups(prefix)], [self.edited])

    @unittest.skipIf(ON_WINDOWS, "redirected Windows console output is not UTF-8")
    def test_printed_download_command_quotes_every_single_quote(self):
        prefix = self.root / f"prefix {self.ODD}"
        self.server.publish("testref", self.v1)
        self.install(self.lone(), self.prefix_flag, str(prefix))
        self.server.publish("testref", self.v2)
        (prefix / ".pymolrc").write_bytes(self.edited)
        line = self.override_line(self.stopped(self.lone(), self.prefix_flag, str(prefix)))
        # The download and cleanup must stay inside one script block.
        self.assertEqual(self.parse(line)[:2], (0, 1), line)
        run = self.run_override(line)
        self.assertNotIn("INJECTED", (run.stdout + run.stderr).decode().split(), "ran the injected command")
        self.assert_installed(prefix, self.v2)
        self.assertEqual([p.read_bytes() for p in self.backups(prefix)], [self.edited])

    def test_quoting_round_trips_every_single_quote_character(self):
        # The quoting function alone, so that every PowerShell checks it.
        text = (REPO / self.script_name).read_text(encoding="utf-8")
        found = re.findall(r"(?ms)^function ConvertTo-Quoted\b.*?^\}", text)
        self.assertEqual(len(found), 1, "ConvertTo-Quoted not found")
        function = self.root / "quote.ps1"
        function.write_text(found[0], encoding="utf-8-sig")
        words = ["plain", "it's", "John\u2019s PyMOL", self.ODD, "\u2018\u201a\u201b'\u2019 \"$HOME\" `t"]
        listing = self.root / "words.txt"
        listing.write_text("\n".join(words) + "\n", encoding="utf-8-sig")
        out = self.run_probe(
            "$ErrorActionPreference = 'Stop'\n"
            ". ([ScriptBlock]::Create([IO.File]::ReadAllText($args[0])))\n"
            "$words = [IO.File]::ReadAllLines($args[1])\n"
            "for ($i = 0; $i -lt $words.Count; $i++) {\n"
            "    $quoted = ConvertTo-Quoted $words[$i]\n"
            "    $tokens = $null; $errors = $null\n"
            "    $ast = [Management.Automation.Language.Parser]::ParseInput($quoted, [ref]$tokens, [ref]$errors)\n"
            "    $value = @(if (@($errors).Count -eq 0) { & $ast.GetScriptBlock() })\n"
            "    $same = $value.Count -eq 1 -and [string]$value[0] -ceq $words[$i]\n"
            "    [Console]::Out.WriteLine(\"$i $(@($errors).Count) $same\")\n"
            "}\n",
            function, listing,
        )
        self.assertEqual(out.splitlines(), [f"{i} 0 True" for i in range(len(words))])

    def update_while_the_legacy_ref_is_fetched(self, meanwhile, *options, edited=()):
        """Update from v1 to v2 where an unrecorded .pymolrc.py needs the
        legacy ref: `meanwhile` runs when it is fetched, after the installer
        has read every file and before it writes any."""
        self.write_record(self.prefix, {k: v for k, v in with_skill("v1").items() if k != ".pymolrc.py"})
        self.seed(self.prefix, {**with_skill("v1"), **dict.fromkeys(edited, b"mine\n")})
        self.server.publish("testref", with_skill("v2"))
        ref = legacy_ref(self.script_name)
        self.server.publish(ref, configs("v1"))
        self.server.hooks[f"/base/{ref}/configs/.pymolrc.py"] = meanwhile
        result = self.run_installer(self.lone(), *self.client_args(), *options)
        self.assertEqual(self.server.hooks, {}, "the legacy ref was not fetched")
        return result

    def test_failure_part_way_leaves_records_that_match(self):
        claude = SKILLS["claude"][0]
        result = self.update_while_the_legacy_ref_is_fetched(
            lambda: (self.prefix / claude).write_bytes(b"mine\n")
        )
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertIn("changed while installing", result.stderr.decode())
        self.assertEqual((self.prefix / claude).read_bytes(), b"mine\n")
        self.assert_nothing_staged(self.prefix)
        self.assert_stopped_part_way((*NAMES, *SKILLS["codex"]), [claude])

    @unittest.skipUnless(CAN_CHMOD, "needs POSIX permissions and a non-root user")
    def test_every_backup_is_made_before_the_first_replacement(self):
        # The second edited file can be read when it is compared but no longer
        # when it is to be backed up.
        edited = (".pymolrc", SKILLS["claude"][0])
        claude = self.prefix / edited[1]
        result = self.update_while_the_legacy_ref_is_fetched(
            lambda: claude.chmod(0), self.force_flag, edited=edited
        )
        claude.chmod(0o600)
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertIn(str(claude), result.stderr.decode())
        self.assertEqual(result.stdout, b"")
        self.assert_installed(
            self.prefix, {**with_skill("v1"), **dict.fromkeys(edited, b"mine\n")}
        )
        self.assert_nothing_staged(self.prefix)

    @unittest.skipIf(ON_WINDOWS, "id(1) plays the other user on Linux and macOS only")
    def test_client_directory_replaced_by_a_link_meanwhile_is_not_written_through(self):
        # The installer asks id who runs it, after the preflight.
        victim = self.root / "victim"
        victim.mkdir()
        files = with_skill("v1")
        script = self.checkout(files)
        self.install(script, *self.client_args())
        (self.prefix / SKILLS["claude"][0]).unlink()
        skills = self.prefix / ".claude" / "skills"
        bindir = self.root / "planting"
        bindir.mkdir()
        fake = bindir / "id"
        fake.write_text(
            f"#!/bin/sh\nmv '{skills}' '{self.root}/moved'\nln -s '{victim}' '{skills}'\n"
            f"echo {os.geteuid()}\n"
        )
        fake.chmod(0o755)
        env = dict(self.env, PATH=f"{bindir}{os.pathsep}{self.env['PATH']}")
        result = self.run_installer(script, *self.client_args(), env=env)
        self.assertTrue(skills.is_symlink(), "nothing was planted")
        self.assertEqual(result.returncode, 1, self.describe(result))
        self.assertIn(str(skills), result.stderr.decode())
        self.assertEqual(list(victim.iterdir()), [])
        self.assertEqual(list(self.prefix.glob(".pymolscripts-install*")), [])

    @unittest.skipUnless(ON_WINDOWS, "LOCALAPPDATA holds the record on Windows only")
    def test_record_dir_is_localappdata_on_windows(self):
        self.server.publish("testref", self.v1)
        self.install(self.lone())
        drive, rest = os.path.splitdrive(str(self.home))
        record = self.localappdata.joinpath(
            "pymolscripts", "installed", drive.rstrip(":"), *re.split(r"[\\/]+", rest.strip("\\/")),
            ".pymolrc",
        )
        self.assertEqual(record.read_bytes(), self.v1[".pymolrc"])
        self.assertFalse((self.xdg_state / "pymolscripts").exists())


@unittest.skipUnless(PWSH, "pwsh not found")
class PwshLocalEditTests(PowerShellLocalEditContract, unittest.TestCase):
    exe = PWSH or ""


@unittest.skipUnless(WINDOWS_POWERSHELL, "Windows PowerShell 5.1 not found")
class WindowsPowerShellLocalEditTests(PowerShellLocalEditContract, unittest.TestCase):
    exe = WINDOWS_POWERSHELL or ""


if __name__ == "__main__":
    unittest.main()
