"""Run the release workflow's shell against local GitHub API responses."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/release.yml"
TAG = "v12.3.0"
SHA = "c" * 40
ZIP = f"pymol-gallery-{TAG}.zip"
TOOLS = ("bash", "jq", "unzip", "sort", "diff", "sha256sum", "grep")


@unittest.skipUnless(
    sys.platform == "linux" and all(map(shutil.which, TOOLS)), "needs the Linux release tools"
)
class ReleaseWorkflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        # The workflow cannot reach the real gh executable or its credentials.
        for tool in TOOLS:
            (self.root / tool).symlink_to(shutil.which(tool))
        gh = self.root / "gh"
        gh.write_text(
            """#!/bin/bash
set -eu
if [[ $1 == release && $2 == create ]]; then
    printf '%s\\n' "$@" > published
    exit 0
fi
[[ $1 == api && $2 == repos/example/project/* ]]
file=$(jq -er --arg path "$2" '.[$path]' routes)
/bin/cat "$file"
"""
        )
        gh.chmod(0o700)
        self.routes = {}
        self.api("releases?per_page=100", [])
        self.api(f"commits/refs/tags/{TAG}", {"sha": SHA})
        self.api(f"git/trees/{SHA}?recursive=1", {"tree": []})
        self.api(
            f"contents/scripts/gallery/index.json?ref={SHA}",
            [{"slug": "sample", "scripts": {"view": ["fold"]}}],
        )
        self.package()

    def api(self, path, data):
        file = self.root / path.replace("/", "-")
        file.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())
        self.routes[f"repos/example/project/{path}"] = file.name

    def package(self, *, run_id=123, sha=SHA, digest=None, extras=()):
        path = self.root / "artifact.zip"
        with zipfile.ZipFile(path, "w") as archive:
            for name in ("sample/fold.png", "sample/cover.png", "sample/view.pse", *extras):
                archive.writestr(name, b"rendered")
        self.digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.api("actions/artifacts/456/zip", path.read_bytes())
        self.api(
            "actions/artifacts/456",
            {
                "name": "pymol-gallery",
                "workflow_run": {"id": run_id, "head_sha": sha},
                "digest": f"sha256:{digest or self.digest}",
            },
        )

    def run_step(self, job, tag=TAG):
        workflow = WORKFLOW.read_text(encoding="ascii")
        # Exercise each job's literal run block without requiring a YAML dependency.
        section = workflow.split(f"\n  {job}:\n", 1)[1]
        body = re.search(r"(?m)^ +run: \|\n((?:          .*\n|\n)+)", section).group(1)
        (self.root / "routes").write_text(json.dumps(self.routes))
        return subprocess.run(
            ["bash", "-eo", "pipefail", "-c", textwrap.dedent(body)],
            cwd=self.root,
            check=False,
            env={
                "PATH": str(self.root),
                "GITHUB_REPOSITORY": "example/project",
                "GITHUB_SHA": SHA,
                "GITHUB_REF_NAME": tag,
                "GITHUB_RUN_ID": "123",
                "ARTIFACT_ID": "456",
            },
            capture_output=True,
            text=True,
        )

    def test_only_stable_tags(self):
        self.assertEqual(self.run_step("version").returncode, 0)
        for tag in ["v0.1", "v1.2.3-rc1", "v1.02.3", "v1.2.3.4", "v1a2b3"]:
            self.assertNotEqual(self.run_step("version", tag).returncode, 0, tag)

    def test_attach_the_gallery_checksum_and_optional_notes(self):
        notes = f".github/releases/{TAG}.md"
        self.api(f"git/trees/{SHA}?recursive=1", {"tree": [{"path": notes}]})
        self.api(f"contents/{notes}?ref={SHA}", b"Read the migration guide.")
        result = self.run_step("publish")
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.root / "published").read_text().splitlines()
        for arg in (TAG, "--verify-tag", "--generate-notes", ZIP, ZIP + ".sha256"):
            self.assertIn(arg, args)
        self.assertEqual((self.root / ZIP).read_bytes(), (self.root / "artifact.zip").read_bytes())
        checksum = (self.root / (ZIP + ".sha256")).read_text()
        self.assertEqual(checksum, f"{self.digest}  {ZIP}\n")
        note = self.root / args[args.index("--notes-file") + 1]
        self.assertEqual(note.read_text(), "Read the migration guide.")

    def test_generated_notes_without_a_supplement(self):
        result = self.run_step("publish")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--generate-notes", (self.root / "published").read_text().splitlines())

    def test_unrelated_or_corrupt_artifact_cannot_be_published(self):
        for change in ({"run_id": 1}, {"sha": "wrong"}, {"digest": "bad"}, {"extras": ["other"]}):
            with self.subTest(change=change):
                self.package(**change)
                self.assertNotEqual(self.run_step("publish").returncode, 0)
                self.assertFalse((self.root / "published").exists())

    def test_moved_tag_cannot_be_published(self):
        self.api(f"commits/refs/tags/{TAG}", {"sha": "d" * 40})
        self.assertNotEqual(self.run_step("publish").returncode, 0)
        self.assertFalse((self.root / "published").exists())

    def test_absent_tag_and_api_failure_do_not_create_a_release(self):
        for path in [f"commits/refs/tags/{TAG}", "releases?per_page=100"]:
            with self.subTest(path=path):
                route = f"repos/example/project/{path}"
                value = self.routes.pop(route)
                self.assertNotEqual(self.run_step("publish").returncode, 0)
                self.assertFalse((self.root / "published").exists())
                self.routes[route] = value

    def test_rerun_only_reports_success_for_complete_releases(self):
        assets = [{"name": name, "state": "uploaded"} for name in (ZIP, ZIP + ".sha256")]
        for draft, files, ok in (
            (False, assets, True),
            (True, assets, False),
            (False, assets[:1], False),
            (False, assets[1:], False),
            (False, [assets[0], {**assets[1], "state": "starter"}], False),
        ):
            with self.subTest(draft=draft, files=files):
                self.api(
                    "releases?per_page=100", [{"tag_name": TAG, "draft": draft, "assets": files}]
                )
                result = self.run_step("publish")
                self.assertEqual(result.returncode == 0, ok, result.stderr)
                self.assertFalse((self.root / "published").exists())
