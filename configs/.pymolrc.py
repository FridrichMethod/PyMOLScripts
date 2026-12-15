"""Optional PyMOL startup extras. Set PYMOLSCRIPTS_OFFLINE=1 for local data only."""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from http.client import HTTPException
from pathlib import Path

from pymol import cmd

CHECK_INTERVAL_SECONDS = 7 * 24 * 3600
_OFFLINE = os.environ.get("PYMOLSCRIPTS_OFFLINE") == "1"
_SCRIPT_REPO = "https://github.com/Pymol-Scripts/Pymol-script-repo.git"
_COLORBREWER = "https://gist.githubusercontent.com/frankrowe/9007567/raw/colorbrewer.js"


def _cache_path(name):
    base = Path(os.environ.get("XDG_CACHE_HOME", ""))
    return (base if base.is_absolute() else Path.home() / ".cache") / name


def _fresh(path):
    try:
        return path.is_file() and time.time() - path.stat().st_mtime < CHECK_INTERVAL_SECONDS
    except OSError:
        return False


def _save_cache(path, text):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        staged.write_text(text, encoding="utf-8")
        staged.replace(path)


def _git(*args, cwd):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="", GCM_INTERACTIVE="Never")
    # Strip Git's repository-local variables (git rev-parse --local-env-vars).
    for key in [
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_COMMON_DIR",
        "GIT_CONFIG",
        "GIT_CONFIG_COUNT",
        "GIT_CONFIG_PARAMETERS",
        "GIT_DIR",
        "GIT_GRAFT_FILE",
        "GIT_IMPLICIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_NAMESPACE",
        "GIT_NO_REPLACE_OBJECTS",
        "GIT_OBJECT_DIRECTORY",
        "GIT_PREFIX",
        "GIT_QUARANTINE_PATH",
        "GIT_REPLACE_REF_BASE",
        "GIT_SHALLOW_FILE",
        "GIT_WORK_TREE",
    ]:
        env.pop(key, None)
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        check=True,
        timeout=15,
    ).stdout.strip()


def _verify_checkout(repo):
    if not all(
        path.is_dir() and not path.is_symlink() for path in (repo, repo / ".git", repo / "modules")
    ):
        raise ValueError(f"leaving {repo} untouched, expected a checkout with modules")
    root = _git("rev-parse", "--show-toplevel", cwd=repo)
    if not repo.samefile(root) or _git("remote", "get-url", "origin", cwd=repo) != _SCRIPT_REPO:
        raise ValueError(f"unexpected checkout or origin for {repo}")


def _update_scripts(repo):
    if _git("branch", "--show-current", cwd=repo) != "master" or _git(
        "status", "--porcelain", "--untracked-files=normal", cwd=repo
    ):
        print("PyMOL script repository has local changes or a custom branch. Skipping update.")
        return False
    # A fast-forward can otherwise replace an ignored local file.
    _git("fetch", "--quiet", "--no-recurse-submodules", "origin", "master", cwd=repo)
    _git(
        "merge",
        "--quiet",
        "--ff-only",
        "--no-overwrite-ignore",
        "--no-autostash",
        "FETCH_HEAD",
        cwd=repo,
    )
    _verify_checkout(repo)
    return True


def _load_pymol_script_repo():
    repo = Path.home() / "Pymol-script-repo"
    marker = _cache_path(".pymol_script_repo_last_update")
    new = not repo.exists() and not repo.is_symlink()
    if new:
        if _OFFLINE:
            return
        # A timeout must not leave a partial checkout on the import path.
        with tempfile.TemporaryDirectory(dir=repo.parent) as tmp:
            staged = Path(tmp) / repo.name
            _git("clone", "--quiet", _SCRIPT_REPO, str(staged), cwd=tmp)
            _verify_checkout(staged)
            staged.rename(repo)
    else:
        # A recent marker cannot prove that this is still the same repository.
        _verify_checkout(repo)

    if not _OFFLINE and (new or not _fresh(marker)):
        try:
            if new or _update_scripts(repo):
                _save_cache(marker, "")
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"Warning: PyMOL script repository update skipped ({exc}).")

    modules = str(repo / "modules")
    for path in (str(repo), modules):
        if path not in sys.path:
            sys.path.append(path)
    os.environ["PYMOL_GIT_MOD"] = modules
    print("PyMOL script repository loaded.")


def _palette_colors(text):
    """Validate the whole palette before registering any colors or caching it."""
    palettes = json.loads(text)
    if not isinstance(palettes, dict) or not palettes:
        raise ValueError("missing palettes")
    colors = {}
    for pal, classes in palettes.items():
        if (
            not re.fullmatch("[A-Za-z][A-Za-z0-9]*", pal)
            or not isinstance(classes, dict)
            or not classes
        ):
            raise ValueError("invalid palette")
        for n, values in classes.items():
            if not isinstance(values, list) or not values or str(len(values)) != n:
                raise ValueError("invalid palette size")
            for i, value in enumerate(values, 1):
                if not isinstance(value, str) or not re.fullmatch("#[0-9a-fA-F]{6}", value):
                    raise ValueError("invalid RGB color")
                colors[f"{pal}_{n}_{i}"] = [int(value[j : j + 2], 16) for j in (1, 3, 5)]
    return colors


def _load_colorbrewer():
    cache = _cache_path("pymolscripts/colorbrewer.json")
    colors = {}
    if cache.is_file():
        try:
            colors = _palette_colors(cache.read_text(encoding="utf-8"))
        except (ValueError, OSError, RecursionError) as exc:
            print(f"Warning: ignoring invalid ColorBrewer cache ({exc}).")

    if not _OFFLINE and (not colors or not _fresh(cache)):
        try:
            with urllib.request.urlopen(_COLORBREWER, timeout=5) as response:
                script = response.read(256 * 1024).decode("utf-8")
            # Extract the data object without executing JavaScript.
            match = re.search(r"var\s+colorbrewer\s*=\s*(\{.*\});", script, re.DOTALL)
            if not match:
                raise ValueError("missing ColorBrewer data")
            text = re.sub(r"(\b[a-zA-Z0-9_]+)\s*:", r'"\1":', match.group(1)).replace("'", '"')
            colors = _palette_colors(text)
            _save_cache(cache, text)
        except (HTTPException, OSError, ValueError, RecursionError) as exc:
            print(f"Warning: unable to refresh ColorBrewer palettes ({exc}).")

    if not colors:
        return
    for name, rgb in colors.items():
        cmd.set_color(name, rgb)

    def _combined_color_sc():
        return cmd.Shortcut([name for name, _ in cmd.get_color_indices()] + list(colors))

    cmd.auto_arg[0]["color"] = [_combined_color_sc, "color name", ", "]
    cmd.auto_arg[0]["set_color"] = [_combined_color_sc, "new color name", ""]
    print("ColorBrewer palettes loaded.")


# Either optional add-on can fail without blocking .pymolrc or user scripts.
for _label, _load in (
    ("PyMOL script repository", _load_pymol_script_repo),
    ("ColorBrewer", _load_colorbrewer),
):
    try:
        _load()
    except Exception as _exc:  # noqa: BLE001 - keep PyMOL usable on any add-on failure
        print(f"Warning: skipping {_label} ({_exc}).")
